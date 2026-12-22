"""
Stage 4: watch the running pilot, then gate the main run (user decision 2026-12-22).

Phase 1, while the pilot runs (light: one file check a minute, no computation):
  copy the pilot's A2 state at steps 21,000 and 23,000 into pilot/snapshots/, for the
  amendment below. Ends when the pilot driver exits.

Phase 2, after the pilot (machine idle):
  The main run (A2 + A3, seeds 0-6) starts only if ALL of these hold; otherwise stop
  and write the reason:
  1. eta was chosen by the preregistered rule (battery within 2 points of the trunk);
  2. "enough sessions" is met, including by the amendment: if it is the ONLY failed
     condition, the same gain is computed over an equal-length window ending before the
     learning-rate drop (steps 21,400 -> 23,000, 2,048 validation sessions per task);
     below 2 points counts as met; if the checkpoints are missing, stop. Step 21,400 is
     rebuilt from the 21,000 snapshot by deterministic replay (resume is bit-identical);
  3. post-trunk and end-of-training activity and sign checks (b, c) pass: trunk, A2 and
     the chosen A3;
  4. A3 (chosen eta) beats A2 on reversal by at least 2 points (>= 0.02), on the same
     512 validation sessions (futility check, not evidence; margin added by the user's
     amendment of 2026-12-22, committed when no branch result existed: the pilot had
     stopped at its post-trunk check and never ran a branch);
  5. the time estimate for A2 + A3 is <= 5 days, from a benchmark of the real workload
     under main-run contention (7 processes, 1 thread each).
  Also reported: each A3 branch's battery against A2's (same learning-rate drop).

    python -m brain_sim.scripts.stage4_after_pilot --pilot DIR --main DIR --stop-file F [--no-launch]
"""
import argparse
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import time

PY = sys.executable
PILOT_PATTERN = "stage4_pilot.sh (run|resume)"
POLL = 60
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def log(path, msg):
    line = f"[{time.strftime('%F %T')}] {msg}"
    print(line, flush=True)
    with open(path, "a") as fh:
        fh.write(line + "\n")


def pilot_running() -> bool:
    r = subprocess.run(["pgrep", "-f", PILOT_PATTERN], capture_output=True, text=True)
    return bool(r.stdout.strip())


def amendment_steps():
    """(snapshot, window start, window end): the window has the length of the 80 % -> 100 %
    window (0.2 x branch) and ends where the learning-rate anneal starts (23,000)."""
    from brain_sim import stage4 as S
    se = 2 if S.DRY else 500                   # the pilot's state_every
    final = 2 if S.DRY else S.RECIPE["hold"]["final"]
    end = S.TOTAL_STEPS - final
    start = end - int(0.2 * S.BRANCH_STEPS)
    return start - start % se, start, end


def watch(pilot: str, glog: str, poll: float = None):
    import torch
    snap_lo, _, end = amendment_steps()
    steps = (snap_lo, end)
    snap = os.path.join(pilot, "snapshots")
    os.makedirs(snap, exist_ok=True)
    src = os.path.join(pilot, "A2.state.pt")
    last = None
    while pilot_running():
        try:
            m = os.path.getmtime(src)
        except FileNotFoundError:
            m = None
        if m is not None and m != last:
            last = m
            try:
                st = torch.load(src, map_location="cpu", weights_only=False)
                if st["step"] in steps:
                    dst = os.path.join(snap, f"A2_step{st['step']}.pt")
                    if not os.path.exists(dst):
                        torch.save(st, dst)
                        log(glog, f"snapshot A2 step {st['step']} -> {dst}")
            except Exception as e:             # a save in progress; try next time
                log(glog, f"snapshot read skipped: {e!r}")
        time.sleep(poll or POLL)
    log(glog, "pilot driver has exited")


def run(cmd, threads, logf):
    env = dict(os.environ, OMP_NUM_THREADS=str(threads))
    return subprocess.run(cmd, env=env, stdout=open(logf, "a"), stderr=subprocess.STDOUT).returncode


def valid_reversal(state, n, outf, logf, threads=6, eta=0.0):
    if not os.path.exists(outf):
        rc = run([PY, "-m", "brain_sim.stage4", "valid", "--state", state, "--out", outf, "--n", str(n),
                  "--eta", repr(eta)], threads, logf)
        if rc:
            raise RuntimeError(f"valid failed rc={rc}")
    return json.load(open(outf))


FUTILITY_MARGIN = 0.02        # user amendment 2026-12-22: A3 must beat A2 on reversal by >= 2 points


def gate(pilot: str, glog: str, bench_procs: int = 7) -> dict:
    import torch
    from brain_sim import stage4 as S
    g = {"conditions": {}, "notes": []}
    summ_path = os.path.join(pilot, "pilot_summary.json")
    if not os.path.exists(summ_path):
        g["stop"] = "the pilot did not reach its summary (see pilot.log)"
        g["launch"] = False
        return g
    summ = json.load(open(summ_path))
    g["pilot_summary"] = summ
    eta = summ["chosen_eta"]
    g["conditions"]["eta_chosen_battery_within_2"] = eta is not None
    # 3. checks b and c on trunk, A2 and the chosen A3
    chk = {"trunk": json.load(open(os.path.join(pilot, "check_trunk.json"))),
           "A2": json.load(open(os.path.join(pilot, "check_A2.json")))}
    if eta is not None:
        chk["A3"] = json.load(open(os.path.join(pilot, f"check_A3_eta{eta:.3g}.json")))
    g["checks"] = {k: {"a": c["a"], "b": c["b"], "c": c["c"], "silent_needed": c["silent_needed"],
                       "striatum_rest": c["striatum_rest"], "striatum_response": c["striatum_response_plus05"]}
                   for k, c in chk.items()}
    g["conditions"]["checks_b_c"] = all(c["b"] and c["c"] for c in chk.values())
    # A3 battery vs A2 (descriptive)
    g["battery_A3_minus_A2"] = {k: v["battery"] - summ["arms"]["A2"]["battery"]
                                for k, v in summ["arms"].items() if k.startswith("A3")}
    # 2. enough sessions, with the amendment
    es = dict(summ["enough_sessions"])
    others_ok = g["conditions"]["eta_chosen_battery_within_2"] and g["conditions"]["checks_b_c"] \
        and summ["trunk_checks_pass"]
    if es["pass"]:
        g["conditions"]["enough_sessions"] = True
    elif not others_ok:
        g["conditions"]["enough_sessions"] = False
        es["amendment"] = "not computed: enough sessions is not the only failed condition"
    else:
        snap_lo, w_start, w_end = amendment_steps()
        s21, s23 = (os.path.join(pilot, "snapshots", f"A2_step{k}.pt") for k in (snap_lo, w_end))
        if not (os.path.exists(s21) and os.path.exists(s23)):
            g["conditions"]["enough_sessions"] = False
            es["amendment"] = "checkpoints missing: stop"
        else:
            amend = os.path.join(pilot, "amend")
            os.makedirs(amend, exist_ok=True)
            st21400 = os.path.join(amend, "A2.final.pt")
            if not os.path.exists(st21400):
                rc = run([PY, "-m", "brain_sim.stage4", "train", "--seed", "7", "--out", amend, "--arm", "A2",
                          "--start-from", s21, "--stop-at", str(w_start)], 2, os.path.join(amend, "replay.log"))
                if rc:
                    raise RuntimeError("replay failed")
            # the 23,000 snapshot is a state file; give it the final-checkpoint layout for `valid`
            st23 = os.path.join(amend, f"A2_step{w_end}.final.pt")
            if not os.path.exists(st23):
                shutil.copy(s23, st23)
            nv = 4 if S.DRY else 2048
            v1 = valid_reversal(st21400, nv, os.path.join(amend, f"valid_{w_start}.json"), os.path.join(amend, "v.log"))
            v2 = valid_reversal(st23, nv, os.path.join(amend, f"valid_{w_end}.json"), os.path.join(amend, "v.log"))
            gain = v2["reversal"] - v1["reversal"]
            es["amendment"] = {"window": [w_start, w_end], "reversal_start": v1["reversal"],
                               "reversal_end": v2["reversal"],
                               "gain": gain, "pass": gain < 0.02 and es["A2_reversal_100"] >= 0.63}
            g["conditions"]["enough_sessions"] = es["amendment"]["pass"]
            g["notes"].append("amendment: the >= 0.63 part of the criterion still uses step 24,000")
    g["enough_sessions"] = es
    # 4. futility: same 512 validation sessions
    if eta is not None:
        n512 = 4 if S.DRY else 512
        a2_512 = valid_reversal(os.path.join(pilot, "A2.final.pt"), n512, os.path.join(pilot, "valid512_A2.json"),
                                os.path.join(pilot, "gate_eval.log"))
        a3 = valid_reversal(os.path.join(pilot, f"A3_eta{eta:.3g}.final.pt"), n512,
                            os.path.join(pilot, "valid512_A3.json"), os.path.join(pilot, "gate_eval.log"), eta=eta)
        g["futility"] = {"A3_reversal_same_512": a3["reversal"], "A2_reversal_same_512": a2_512["reversal"],
                         "A3_reversal_in_training_eval": summ["arms"][f"A3_eta{eta:.3g}"]["valid_100"]["reversal"],
                         "A2_reversal_2048": summ["arms"]["A2"]["valid_100"]["reversal"],
                         "A3_bandit_same_512": a3["bandit"], "A2_bandit_same_512": a2_512["bandit"]}
        g["futility"]["margin_required"] = FUTILITY_MARGIN
        g["futility"]["A3_minus_A2"] = a3["reversal"] - a2_512["reversal"]
        g["conditions"]["A3_beats_A2_reversal_by_2"] = a3["reversal"] - a2_512["reversal"] >= FUTILITY_MARGIN - 1e-12
    else:
        g["conditions"]["A3_beats_A2_reversal_by_2"] = False
    # 5. time estimate from a benchmark under main-run contention
    if eta is not None:
        bdir = os.path.join(pilot, "bench")
        os.makedirs(bdir, exist_ok=True)
        st = os.path.join(pilot, f"A3_eta{eta:.3g}.final.pt")
        procs = [subprocess.Popen([PY, "-m", "brain_sim.stage4", "bench", "--state", st, "--eta", repr(eta),
                                   "--out", os.path.join(bdir, f"b{i}.json")],
                                  env=dict(os.environ, OMP_NUM_THREADS="1"),
                                  stdout=open(os.path.join(bdir, f"b{i}.log"), "w"), stderr=subprocess.STDOUT)
                 for i in range(bench_procs)]
        for pr in procs:
            pr.wait()
        rows = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(bdir, "b*.json")))]
        med = {k: sorted(r[k] for r in rows)[len(rows) // 2] for k in rows[0]}
        rss = max(r["max_rss_gb"] for r in rows)
        slots = max(1, min(7, int(13.0 // max(rss, 1e-3))))
        rounds = math.ceil(7 / slots)
        b, s_on, s_off = med["battery_step"], med["session_on"], med["session_off"]
        e_on, e_off = med["eval_on_per_session"], med["eval_off_per_session"]
        n = 2 * S.N_TEST
        sec = rounds * (S.TRUNK_STEPS * b
                        + (S.BRANCH_STEPS - 2400) * b + 2400 * s_on
                        + (S.BRANCH_STEPS - 2400) * b + 2400 * s_off
                        + (5 * n * e_on + n * e_off)          # A3 tests: on, shuffle, scramble, 2 lesions; off
                        + (4 * n * e_off))                    # A2 tests: on, scramble, 2 lesions
        sec *= 1.05
        g["time"] = {"bench_median": med, "max_rss_gb": rss, "slots": slots, "days": sec / 86400,
                     "note": "phases summed (the job queue overlaps them, so this is an upper bound); "
                             "excludes the descriptive lesion map"}
        g["slots"] = slots
        g["conditions"]["time_le_5_days"] = sec / 86400 <= 5.0
    else:
        g["conditions"]["time_le_5_days"] = False
    g["launch"] = all(g["conditions"].values())
    if not g["launch"]:
        g["stop"] = [k for k, v in g["conditions"].items() if not v]
    return g


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pilot", required=True)
    p.add_argument("--main", required=True)
    p.add_argument("--stop-file", required=True)
    p.add_argument("--no-launch", action="store_true")
    p.add_argument("--dry", action="store_true", help="pipeline test (requires STAGE4_DRY)")
    a = p.parse_args()
    if bool(os.environ.get("STAGE4_DRY")) != a.dry:
        p.error("STAGE4_DRY and --dry must go together (a leftover STAGE4_DRY would make a tiny run)")
    glog = os.path.join(a.pilot, "gate.log")
    log(glog, f"watcher start, code at {HERE} commit "
              f"{subprocess.run(['git', '-C', HERE, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}")
    watch(a.pilot, glog)
    if os.path.exists(a.stop_file):
        log(glog, "STOP file present after the pilot: no gate, no launch")
        return 75
    try:
        g = gate(a.pilot, glog)
    except Exception as e:                      # fail safe, but leave a report
        import traceback
        g = {"launch": False, "stop": f"gate error: {e!r}", "traceback": traceback.format_exc(), "conditions": {}}
    json.dump(g, open(os.path.join(a.pilot, "gate.json"), "w"), indent=1, default=float)
    log(glog, f"gate: launch={g.get('launch', False)} conditions={g.get('conditions')} stop={g.get('stop')}")
    g.setdefault("launch", False)
    if not g["launch"] or a.no_launch:
        return 0 if g["launch"] else 3
    eta = g["pilot_summary"]["chosen_eta"]
    log(glog, f"launching the main run: eta={eta}, slots={g['slots']}")
    os.execvp("caffeinate", ["caffeinate", "-i", PY, "-m", "brain_sim.scripts.stage4_main", "--eta", repr(eta),
                             "--out", a.main, "--stop-file", a.stop_file, "--slots", str(g["slots"])]
              + (["--dry"] if a.dry else []))


if __name__ == "__main__":
    sys.exit(main())
