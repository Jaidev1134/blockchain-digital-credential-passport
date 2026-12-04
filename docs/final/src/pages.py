import json, subprocess, sys, re
pdf, meta, out = sys.argv[1:4]
m = json.load(open(meta))
n = int(re.search(r'Pages:\s+(\d+)', subprocess.check_output(['pdfinfo', pdf], text=True)).group(1))
texts = []
for i in range(1, n+1):
    t = subprocess.check_output(['pdftotext', '-f', str(i), '-l', str(i), '-layout', pdf, '-'], text=True)
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    lab = lines[-1] if lines else ''
    mm = re.search(r'Page \| (\d+)', lab)
    lab = mm.group(1) if mm else lab.split()[-1] if lab else ''
    texts.append((lab, lines))
P = {}
def find(key, pred, start=1):
    for lab, lines in texts[start:]:
        if any(pred(l) for l in lines):
            P[key] = lab; return
    print('MISSING', key)
norm = lambda s: re.sub(r'\s+', ' ', s)
find("ACKNOWLEDGEMENTS", lambda l: l == "ACKNOWLEDGEMENTS")
find("ABSTRACT", lambda l: l == "ABSTRACT")
find("LIST OF FIGURES", lambda l: l == "LIST OF FIGURES")
find("LIST OF TABLES", lambda l: l == "LIST OF TABLES")
body_start = next(i for i, (lab, _) in enumerate(texts) if lab == '1')
for ch, subs in m["struct"]:
    find(ch, lambda l, ch=ch: norm(l).startswith(ch), body_start)
    for s in subs: find(s, lambda l, s=s: norm(l).startswith(s), body_start)
find("REFERENCES", lambda l: l == "REFERENCES", body_start)
for k, c in m["figs"]: find(f"Fig. {k}", lambda l, k=k: norm(l).startswith(f"Fig. {k} "), body_start)
for k, c in m["tabs"]: find(f"Table {k}", lambda l, k=k: norm(l).startswith(f"Table {k} "), body_start)
json.dump(P, open(out, 'w'), indent=1); print(P)
