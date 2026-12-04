#!/usr/bin/env python3
"""Recalcula RA_SEG (nota por segmento do cliente) no index.html.

Entrada: arquivo com as linhas que tools/ra_segmentos_ws.sh imprime no workspace
do Firecrawl (uma linha por empresa × segmento × aba), por ex.:
  Supergasbras res all n=48 r=43 e=15 ns=15 sc=111 so=13 d=9 | cobr=23 exec=30 ...
  Supergasbras res evaluated n=54 r=54 e=54 ns=54 sc=426 so=47 d=39 | cobr=21 ...
Abas "all" (100 recentes) dão o peso do segmento; abas "evaluated" (100 avaliadas)
dão avaliação, solução e "voltaria". A nota oficial e o % respondidas vêm do array RA.
Uso: python3 tools/ra_segmentos.py entrada.txt [index.html] [dd/mm/aaaa]
"""
import re, sys, json, collections, datetime
src = sys.argv[1]; path = sys.argv[2] if len(sys.argv) > 2 else "index.html"
data = sys.argv[3] if len(sys.argv) > 3 else datetime.date.today().strftime("%d/%m/%Y")
h = open(path, encoding="utf-8").read()
NOME = {"Supergasbras": "Supergasbras", "Ultragaz": "Ultragaz", "Consigaz": "Consigaz", "Copa": "Copa Energia",
        "Nacional": "Nacional Gás", "Compagas": "Compagas (PR)", "Naturgy": "Naturgy (RJ)", "CEG": "Naturgy (RJ)",
        "Comgás": "Comgás (SP)", "Comgas": "Comgás (SP)"}
off = {}
for m in re.finditer(r'\{n:"([^"]+)",s:"[^"]+".*?nota:([\d.]+),rec:\d+,resp:([\d.]+)', h):
    off[m.group(1)] = (float(m.group(2)), float(m.group(3)))
D = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
for l in open(src, encoding="utf-8"):
    p = l.split()
    if len(p) < 4 or p[0] not in NOME: continue
    t = "ev" if p[2].startswith("ev") else "all"
    for k, v in re.findall(r"(\w+)=(\d+)", l): D[NOME[p[0]]][p[1]][t + "_" + k] += int(v)
def nota(ir, x):
    e = x["ev_e"]; return (ir * 2 + x["ev_sc"] / e * 30 + 100 * x["ev_so"] / e * 3 + 100 * x["ev_d"] / e * 2) / 100
seg = {}
for c, S in D.items():
    if c not in off: print("sem nota oficial:", c); continue
    of, ir = off[c]; T = collections.Counter()
    for x in S.values(): T += x
    if not T["ev_e"]: continue
    ce = nota(ir, T); row = {}
    for s in ["res", "p13", "com", "ind", "agro", "ni"]:
        x = S.get(s, collections.Counter())
        if not (x["all_n"] + x["ev_n"]): continue
        e = x["ev_e"]
        th = {k: x["all_" + k] + x["ev_" + k] for k in "cobr exec abast seg contr med".split()}
        row[s] = [round(min(10, max(0, of + nota(ir, x) - ce)), 1) if e >= 3 else None, e,
                  round(100 * x["all_n"] / T["all_n"]) if T["all_n"] else 0,
                  [k for k, v in sorted(th.items(), key=lambda z: -z[1]) if v][:3],
                  round(100 * x["ev_so"] / e) if e else None, round(100 * x["ev_d"] / e) if e else None]
    seg[c] = row
old = re.search(r"const RA_SEG=(\{.*?\});\n", h)
cur = json.loads(old.group(1)); cur.update(seg)  # empresas sem dado novo mantêm o anterior
h = h[:old.start()] + "const RA_SEG=" + json.dumps(cur, ensure_ascii=False) + ";\n" + h[old.end():]
h = re.sub(r"// \[nota estimada, avaliações, % das queixas recentes, temas, % resolvidas, % voltariam\] · amostra de [\d/]+",
           "// [nota estimada, avaliações, % das queixas recentes, temas, % resolvidas, % voltariam] · amostra de " + data, h)
h = re.sub(r"(class=\"ra-sgnote\">.*?)Amostra de [\d/]+\.", lambda m: m.group(1) + "Amostra de " + data + ".", h, flags=re.S)
open(path, "w", encoding="utf-8").write(h)
for c, r in seg.items(): print(c, {s: v[:3] for s, v in r.items()})
