"""
Stage 4 main run: A2 + A3, seeds 0-6 (user pre-approval 2026-12-22, gated by
stage4_after_pilot.py). A job queue with ``--slots`` parallel processes, 1 thread
each. Per seed:

    trunk (16,000 battery steps) -> post-trunk check
        -> A3 branch (chosen eta) and A2 branch (8,000 steps, 30 % sessions)
        -> end-of-training check of each -> tests of each (2,048 sessions per task)

Stops (preregistered; user decision 3): if any post-trunk or end-of-training check
finds a Stage 4 region silent (check b) or fails the dopamine sign test (check c),
it touches the STOP file (running trainings save and exit), terminates its test
jobs and exits. The chain check (a) is reported, not a stop. Resumable: rerun with
the same arguments; finished outputs are skipped and trainings resume from state.

    python -m brain_sim.scripts.stage4_main --eta ETA --out DIR [--slots 7] [--seeds 0 1 ...]
"""
import argparse
import json
import os
import subprocess
import sys
import time

PY = sys.executable


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--eta", type=float, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--stop-file", required=True)
    p.add_argument("--slots", type=int, default=7)
    p.add_argument("--seeds", type=int, nargs="+", default=list(range(7)))
    p.add_argument("--map", action="store_true", help="also run the descriptive lesion map after the tests")
    p.add_argument("--dry", action="store_true", help="pipeline test (requires STAGE4_DRY)")
    p.add_argument("--dry-ignore-checks", action="store_true", help="pipeline test only (needs --dry)")
    a = p.parse_args()
    if bool(os.environ.get("STAGE4_DRY")) != a.dry:
        p.error("STAGE4_DRY and --dry must go together (a leftover STAGE4_DRY would make a tiny run)")
    if a.dry_ignore_checks and not a.dry:
        p.error("--dry-ignore-checks is only for --dry pipeline tests")
    os.makedirs(a.out, exist_ok=True)
    log_path = os.path.join(a.out, "main.log")

    def log(msg):
        line = f"[{time.strftime('%F %T')}] {msg}"
        print(line, flush=True)
        with open(log_path, "a") as fh:
            fh.write(line + "\n")

    if os.path.exists(a.stop_file):
        log(f"refusing to start: {a.stop_file} exists")
        return 1
    eta_tag = f"A3_eta{a.eta:.3g}"
    jobs = {}       # name -> dict(cmd, out, deps, check)

    def add(name, cmd, out, deps=(), check=False, kind="train"):
        jobs[name] = {"cmd": cmd, "out": out, "deps": list(deps), "check": check,
                      "kind": "check" if check else kind}

    for s in a.seeds:
        d = os.path.join(a.out, f"s{s}")
        base = [PY, "-m", "brain_sim.stage4"]
        add(f"trunk{s}", base + ["train", "--seed", str(s), "--out", d, "--arm", "trunk",
                                 "--stop-file", a.stop_file], os.path.join(d, "trunk.final.pt"))
        add(f"ctrunk{s}", base + ["check", "--state", os.path.join(d, "trunk.final.pt"),
                                  "--out", os.path.join(d, "check_trunk.json"), "--battery"],
            os.path.join(d, "check_trunk.json"), [f"trunk{s}"], check=True)
        for arm, eta, tag in (("A3", a.eta, eta_tag), ("A2", 0.0, "A2")):
            add(f"{arm}{s}", base + ["train", "--seed", str(s), "--out", d, "--arm", arm, "--eta", repr(eta),
                                     "--start-from", os.path.join(d, "trunk.final.pt"),
                                     "--stop-file", a.stop_file], os.path.join(d, f"{tag}.final.pt"),
                [f"ctrunk{s}"])
            add(f"c{arm}{s}", base + ["check", "--state", os.path.join(d, f"{tag}.final.pt"),
                                      "--out", os.path.join(d, f"check_{arm}.json"), "--battery"],
                os.path.join(d, f"check_{arm}.json"), [f"{arm}{s}"], check=True)
            add(f"t{arm}{s}", base + ["test", "--state", os.path.join(d, f"{tag}.final.pt"),
                                      "--out", os.path.join(d, f"test_{arm}.json"), "--eta", repr(eta)],
                os.path.join(d, f"test_{arm}.done"), [f"c{arm}{s}"], kind="test")
            if a.map:
                add(f"m{arm}{s}", base + ["test", "--state", os.path.join(d, f"{tag}.final.pt"),
                                          "--out", os.path.join(d, f"test_{arm}.json"), "--eta", repr(eta),
                                          "--map"],
                    os.path.join(d, f"test_{arm}.map.done"), [f"t{arm}{s}"] + [f"t{x}{y}" for x in ("A3", "A2")
                                                                               for y in a.seeds], kind="test")
    # priority: all trunks, all post-trunk checks, all A3 branches, all A2 branches, then the rest;
    # at 7 slots each slot then runs trunk -> A3 -> A2 -> tests, so the gate's per-seed sum is exact
    rank = lambda n: next(i for i, pre in enumerate(("trunk", "ctrunk", "A3", "A2", "cA3", "cA2", "tA3", "tA2", "m"))
                          if n.startswith(pre))
    order = sorted(jobs, key=rank)
    running = {}
    env = dict(os.environ, OMP_NUM_THREADS="1")
    log(f"start: eta={a.eta} seeds={a.seeds} slots={a.slots} jobs={len(jobs)} "
        f"commit={subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}")

    def check_ok(n):
        try:
            c = json.load(open(jobs[n]["out"]))
        except (OSError, ValueError):
            return None                     # missing or half-written: not done
        return bool(c["b"] and c["c"]) or a.dry_ignore_checks

    def done(n):
        if jobs[n]["check"]:
            return check_ok(n) is True
        return os.path.exists(jobs[n]["out"])

    # a restart must not walk past a check that failed before
    for n in jobs:
        if jobs[n]["check"] and os.path.exists(jobs[n]["out"]):
            if check_ok(n) is None:
                os.remove(jobs[n]["out"])   # half-written: redo
            elif not check_ok(n):
                log(f"refusing to continue: {n} failed earlier ({jobs[n]['out']})")
                return 3

    def stop_all(reason):
        log(f"STOP: {reason}")
        open(a.stop_file, "w").write(reason + "\n")
        for n, pr in running.items():
            if jobs[n]["kind"] != "train":
                pr.terminate()
        for pr in running.values():
            pr.wait()
        return 3

    while True:
        if os.path.exists(a.stop_file) and running:
            log("STOP file seen: waiting for trainings to save state")
            for n, pr in running.items():
                if jobs[n]["kind"] != "train":
                    pr.terminate()
            for pr in running.values():
                pr.wait()
            return 75
        for n, pr in list(running.items()):
            rc = pr.poll()
            if rc is None:
                continue
            del running[n]
            if rc == 75:
                log(f"{n}: clean stop")
                return 75
            if rc != 0:
                return stop_all(f"{n} failed rc={rc}")
            if jobs[n]["kind"] == "test":
                open(jobs[n]["out"], "w").write("ok\n")
            log(f"{n}: done")
            if jobs[n]["check"]:
                c = json.load(open(jobs[n]["out"]))
                log(f"{n}: a={c['a']} b={c['b']} c={c['c']} silent_needed={c['silent_needed']} "
                    f"striatum rest={c['striatum_rest']:.3f} response={c['striatum_response_plus05']:.4f} "
                    f"battery={c.get('battery_mean')}")
                if not (c["b"] and c["c"]) and not a.dry_ignore_checks:
                    return stop_all(f"{n}: Stage 4 region silent or sign test failed "
                                    f"(silent_needed={c['silent_needed']}, sign={c['c']})")
        if all(done(n) for n in jobs):
            log("all jobs done")
            subprocess.run([PY, "-m", "brain_sim.stage4", "main-summary", "--dir", a.out, "--seeds",
                            *map(str, a.seeds)], stdout=open(os.path.join(a.out, "main_summary.json"), "w"))
            log("summary written: main_summary.json")
            return 0
        for n in order:
            if len(running) >= a.slots:
                break
            if n in running or done(n) or not all(done(x) for x in jobs[n]["deps"]):
                continue
            lf = open(os.path.join(a.out, f"{n}.log"), "a")
            running[n] = subprocess.Popen(jobs[n]["cmd"], stdout=lf, stderr=subprocess.STDOUT, env=env)
            log(f"{n}: started")
        time.sleep(30 if not os.environ.get("STAGE4_DRY") else 1)


if __name__ == "__main__":
    sys.exit(main())
