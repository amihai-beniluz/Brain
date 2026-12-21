"""
Stage 3: validate the parsed Markov 2014 Table S6 (s6_rows.json) before scoring.

Checks (user decision 2026-12-22; stop if any fails):
1. 29 target areas (Table S2), 39 injections;
2. every area name is in the locked table (brain/area_map.py) after the
   name-only aliases;
3. 1,615 distinct pathways (Markov et al. 2014, abstract);
4. FLNe sums to 1 per injection (|sum - 1| < 0.01) and each FLNe equals the
   area's neuron count / injection total (|diff| < 1e-3), the paper's definition;
5. loose missed-row check: every text line on pp. 17-61 that starts with a known
   case number followed by a monkey label is either parsed or listed here.
Usage: PYTHONPATH=. python brain_sim/scripts/stage3_validate_s6.py <supplement.pdf> <s6_rows.json>
(needs pypdf for check 5; checks 1-4 need only the JSON).
"""
import collections, json, re, sys

from brain import area_map as am

ALIAS = {"8l": "8L", "ENTO": "ENTORHINAL", "PERI": "PERIRHINAL", "PIRI": "PIRIFORM",
         "POLE": "TEMPORAL_POLE", "SUB": "SUBICULUM"}


def main(pdf, js):
    rows = json.load(open(js))["rows"]
    ok = True
    cases = collections.defaultdict(list)
    for r in rows:
        cases[r["case"]].append(r)
    targets = {}
    for c, v in cases.items():
        t = {x["target"] for x in v}
        assert len(t) == 1, (c, t)
        targets.setdefault(t.pop(), []).append(c)
    c1 = len(targets) == 29 and len(cases) == 39
    print(f"1. targets {len(targets)} (want 29), injections {len(cases)} (want 39): {'PASS' if c1 else 'FAIL'}")
    names = {ALIAS.get(x, x) for r in rows for x in (r["source"], r["target"])}
    unknown = sorted(names - set(am.MARKOV_AREAS))
    c2 = not unknown and len(names) == 91
    print(f"2. names {len(names)} (want 91), unknown {unknown}: {'PASS' if c2 else 'FAIL'}")
    npw = len({(r["source"], r["target"]) for r in rows})
    c3 = npw == 1615
    print(f"3. distinct pathways {npw} (want 1615): {'PASS' if c3 else 'FAIL'}")
    sums, devs = [], []
    for c, v in sorted(cases.items()):
        s = sum(x["flne"] for x in v); n = sum(x["neurons"] for x in v)
        sums.append(s); devs.append(max(abs(x["flne"] - x["neurons"] / n) for x in v))
    c4 = all(abs(s - 1) < 0.01 for s in sums) and all(d < 1e-3 for d in devs)
    print(f"4. FLNe sum range {min(sums):.4f}-{max(sums):.4f}, max |FLNe - n/N| {max(devs):.1e}: {'PASS' if c4 else 'FAIL'}")
    from pypdf import PdfReader
    reader = PdfReader(pdf)
    known = {str(c) for c in cases}
    parsed = collections.Counter((r["page"], r["case"], r["source"]) for r in rows)
    missed = []
    for i in range(16, 61):
        for line in (reader.pages[i].extract_text() or "").splitlines():
            toks = line.strip().split()
            if len(toks) >= 3 and toks[0] in known and re.match(r"^[A-Z]", toks[1]):
                if (i + 1, int(toks[0]), toks[2]) not in parsed:
                    missed.append((i + 1, line.strip()))
    c5 = not missed
    print(f"5. loose missed-row check: {len(missed)} unparsed candidate lines: {'PASS' if c5 else 'FAIL'}")
    for m in missed[:20]:
        print("   ", m)
    ok = c1 and c2 and c3 and c4 and c5
    print("ALL PASS" if ok else "VALIDATION FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
