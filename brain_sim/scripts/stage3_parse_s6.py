import sys, re, json, collections
from pypdf import PdfReader
pdf, out = sys.argv[1], sys.argv[2]
r = PdfReader(pdf)
row = re.compile(r'^(\d+)\s+(\S+?)(LH|RH|)\s+(\S+)\s+(\S+)\s+([0-9.]+e[-+]\d+)\s+([0-9.,]+)\s+(Known|NFP)\b(.*)$')
rows, unparsed = [], []
for i in range(16, 61):
    for line in (r.pages[i].extract_text() or "").splitlines():
        line = line.strip()
        m = row.match(line)
        if m:
            c, mk, hemi, src, tgt, fln, n, st, bib = m.groups()
            rows.append(dict(case=int(c), monkey=mk + hemi, source=src, target=tgt, flne=float(fln),
                             neurons=float(n.replace(",", ".")), status=st, page=i + 1))
        elif re.match(r"^\d+\s+\S+\s+\S+\s+\S+\s+[0-9.]+e", line):
            unparsed.append((i + 1, line))
json.dump(dict(rows=rows, unparsed=unparsed), open(out, "w"))
print("rows", len(rows), "unparsed candidate rows", len(unparsed))
for u in unparsed[:10]: print("UNPARSED", u)
