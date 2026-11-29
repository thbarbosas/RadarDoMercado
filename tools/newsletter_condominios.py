#!/usr/bin/env python3
"""Boletim diário do Radar do Mercado · foco em CONDOMÍNIOS (HTML para e-mail).

Uso: python3 tools/newsletter_condominios.py [index.html] [saida.html] [AAAA-MM-DD]
Lê do index.html: NEWS (filtrado para condomínios), CD_NEWS, CD_PRICE, CQ, RA e os
assuntos e prints da seção Redes sociais (T, PR). Visual aprovado pelo Thiago: estilos
inline e bgcolor em cada bloco colorido (Outlook e Mail do iPhone). Nunca falar de telemetria.
"""
import json, re, subprocess, sys, html, datetime as dt

SRC = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/newsletter_condominios.html"
HOJE = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else (dt.datetime.utcnow() - dt.timedelta(hours=3)).date()
RADAR = "https://thbarbosas.github.io/RadarDoMercado/"
ASSINAR = "https://tally.so/r/o9GgpO"
E = lambda s: html.escape(str(s or ""), quote=True)
MES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
DIA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
PROIBIDO = re.compile(r"telemetr", re.I)

def extrair(nomes):
    js = r"""
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');const out={};
for(const n of JSON.parse(process.argv[2])){
  const m=s.match(new RegExp('(?:const|let|var)\\s+'+n+'\\s*=\\s*'));if(!m){out[n]=null;continue}
  let i=m.index+m[0].length,open=s[i],close=open==='['?']':'}',d=0,j=i,q=null;
  for(;j<s.length;j++){const c=s[j];if(q){if(c==='\\'){j++;continue}if(c===q)q=null;continue}
    if(c==='"'||c==="'"||c==='`'){q=c;continue}if(c===open)d++;else if(c===close){d--;if(d===0)break}}
  const RA_URL="https://www.reclameaqui.com.br/empresa/";
  try{out[n]=eval('('+s.slice(i,j+1)+')')}catch(e){out[n]=null}
}
console.log(JSON.stringify(out));"""
    r = subprocess.run(["node", "-e", js, SRC, json.dumps(nomes)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

def iso(d):  # aceita AAAA-MM-DD, DD/MM/AAAA, MM/AAAA, "nov/2026"
    d = str(d or "")
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", d)
    if m: return m.group(0)
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", d)
    if m: return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.search(r"(\d{2})/(\d{4})", d)
    if m: return f"{m.group(2)}-{m.group(1)}-01"
    ab = ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]
    m = re.search(r"(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)\w*/(\d{4})", d.lower())
    if m: return f"{m.group(2)}-{ab.index(m.group(1))+1:02d}-01"
    return "0000-00-00"

D = extrair(["NEWS", "CD_NEWS", "CD_PRICE", "CQ", "RA", "T", "PR"])
limpo = lambda lst: [x for x in (lst or []) if not PROIBIDO.search(json.dumps(x, ensure_ascii=False))]
KW = re.compile(r"condom|prédio|predio|síndic|sindic|apartament|residencial|morador|medição individual|individualiza|granel|tarifa|reajuste|icms|gás encanado|gas encanado|ligações residenciais|clientes", re.I)
news = [n for n in limpo(D["NEWS"]) if KW.search(n.get("t", "") + " " + n.get("s", "")) or "residencial" in (n.get("cli") or [])]
for n in limpo(D["CD_NEWS"]):
    news.append({"d": iso(n.get("d")), "dl": n.get("d"), "t": n.get("t"), "s": "", "src": n.get("s"), "u": n.get("u"), "seg": "", "uf": ""})
seen, NEWS = set(), []
for n in sorted(news, key=lambda n: n.get("d", ""), reverse=True):
    k = re.sub(r"\W+", "", n.get("t", "").lower())[:60]
    if k not in seen: seen.add(k); NEWS.append(n)
PRICE = sorted(limpo(D["CD_PRICE"]), key=lambda p: iso(p.get("d")), reverse=True)
CQ = sorted(limpo(D["CQ"]), key=lambda q: iso(q.get("dt")), reverse=True)
RA = [r for r in (D["RA"] or []) if r.get("nota") is not None]
T = limpo(D["T"]); PR = limpo(D["PR"])

lim = (HOJE - dt.timedelta(days=2)).isoformat()
quentes = [n for n in NEWS if n.get("d", "") >= lim]
manchete = (quentes or NEWS or [None])[0]
outras = [n for n in NEWS if n is not manchete][:5]

def lab(t, c="#FF5A1F"): return f'<div style="font-size:11px;font-weight:800;letter-spacing:2.5px;text-transform:uppercase;color:{c}">{E(t)}</div>'
def ttl(t): return f'<div style="font-size:24px;line-height:1.15;font-weight:800;color:#141414;letter-spacing:-.4px;padding-top:6px">{t}</div>'
def chip(t, bg, fg="#ffffff"): return f'<table role="presentation" cellpadding="0" cellspacing="0" style="display:inline-table;border-collapse:collapse"><tr><td bgcolor="{bg}" style="background-color:{bg};color:{fg};font-size:10px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;border-radius:20px;padding:4px 10px">{E(t)}</td></tr></table>'
def num(i): return f'<table role="presentation" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr><td width="32" height="32" bgcolor="#141414" align="center" valign="middle" style="background-color:#141414;border-radius:16px;color:#ffffff;font-size:15px;font-weight:800;width:32px;height:32px;line-height:32px">{i}</td></tr></table>'
def curto(s, n=190):
    s = re.sub(r"<[^>]+>", "", re.sub(r"\s+", " ", s or "")).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"
def nodate(s): return re.sub(r"(\d)/(\d)", r"\1/&#8203;\2", s)
row = lambda inner, pad="34px 36px 8px": f'<tr><td style="padding:{pad}">{inner}</td></tr>'
data_txt = f"{DIA[HOJE.weekday()]}, {HOJE.day} de {MES[HOJE.month-1]} de {HOJE.year}"
parts = []

# HERO
parts.append(f'<tr><td bgcolor="#141414" style="background-color:#141414;padding:30px 36px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr><td style="font-size:15px;font-weight:800;color:#ffffff">Radar do <span style="color:#FF5A1F">Mercado</span></td><td align="right">{chip("Condomínios · diário", "#FF5A1F")}</td></tr></table>'
             f'<div style="font-size:12px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#9a9a9a;padding-top:22px">{E(data_txt)}</div>'
             f'<div style="font-size:30px;line-height:1.12;font-weight:800;color:#ffffff;letter-spacing:-.8px;padding:10px 0 12px">{E(manchete["t"]) if manchete else "Nada novo para condomínios desde ontem."}</div>'
             + (f'<div style="font-size:15px;line-height:1.5;color:#C9C9C9;padding-bottom:6px">{nodate(E(curto(manchete.get("s"), 220)))}</div>' if manchete and manchete.get("s") else "")
             + (f'<div style="padding-bottom:26px"><a href="{E(manchete.get("u") or RADAR)}" style="font-size:13px;font-weight:700;color:#FFB800;text-decoration:none">{E(manchete.get("src") or "Fonte")} →</a></div>' if manchete else '<div style="padding-bottom:26px"></div>')
             + '</td></tr>')

# PREÇO E TARIFA (cartão laranja com a mudança mais recente)
if PRICE:
    p = PRICE[0]
    parts.append(f'<tr><td bgcolor="#141414" style="background-color:#141414;padding:0 36px 32px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#FF5A1F" style="border-collapse:collapse;background-color:#FF5A1F;border-radius:18px"><tr><td style="padding:20px 24px">'
                 f'<div style="font-size:11px;font-weight:800;letter-spacing:2.5px;text-transform:uppercase;color:#FFE3D6">Preço e tarifa · última mudança</div>'
                 f'<div style="font-size:24px;line-height:1.15;font-weight:900;color:#ffffff;padding-top:8px">{E(p.get("e"))}</div>'
                 f'<div style="font-size:14px;line-height:1.5;color:#ffffff;padding-top:6px">{nodate(E(curto(p.get("m"), 230)))}</div>'
                 f'<div style="font-size:13px;font-weight:700;color:#141414;padding-top:10px">{nodate(E(p.get("c") or ""))}</div></td></tr></table></td></tr>')

# NOTÍCIAS DE CONDOMÍNIO
if outras:
    itens = ""
    for i, n in enumerate(outras, 1):
        borda = "border-bottom:1px solid #EEE9E2;" if i < len(outras) else ""
        meta = " · ".join(x for x in [n.get("uf"), n.get("co"), n.get("dl")] if x)
        itens += (f'<tr><td width="44" valign="top" style="padding:12px 0">{num(i)}</td><td style="padding:12px 0;{borda}font-size:15px;line-height:1.5;color:#3d3d40">'
                  f'<b style="color:#141414">{E(n["t"])}</b><br><span style="font-size:12px;color:#8a8a8a">{nodate(E(meta))} · </span>'
                  f'<a href="{E(n.get("u") or RADAR + "#condominios")}" style="font-size:12px;font-weight:700;color:#FF5A1F;text-decoration:none">{E(n.get("src") or "fonte")} →</a></td></tr>')
    parts.append(row(lab("Condomínios no noticiário") + ttl("O que saiu sobre gás nos prédios")))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{itens}</table>', "6px 36px 0"))

# TARIFAS
if len(PRICE) > 1:
    linhas = ""
    for p in PRICE[1:6]:
        linhas += (f'<tr><td style="padding:12px 0;border-top:1px solid #EEE9E2;font-size:14px;line-height:1.45;color:#3d3d40">'
                   f'{chip(p.get("s") == "GN" and "Gás natural" or "GLP", p.get("s") == "GN" and "#2F5FA7" or "#FF5A1F")} <b style="color:#141414">&nbsp;{E(p.get("e"))}</b><br>'
                   f'{nodate(E(curto(p.get("m"), 170)))}<br><span style="font-size:12.5px;color:#8a8a8a">{nodate(E(p.get("d") or ""))}</span> · <a href="{E(p.get("u") or RADAR + "#condominios")}" style="font-size:12.5px;font-weight:700;color:#FF5A1F;text-decoration:none">Fonte →</a></td></tr>')
    parts.append(row(lab("Preço e tarifa") + ttl("Reajustes que chegam à conta do prédio"), "36px 36px 8px"))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{linhas}</table>', "6px 36px 0"))

# VOZ DO CONDOMÍNIO (Redes sociais)
neg = [t for t in T if t.get("tom") == "neg"][:2]
pos = [t for t in T if t.get("tom") == "pos"][:1]
if neg:
    cards = ""
    for k, t in enumerate(neg):
        src = (t.get("src") or [["Fonte", RADAR + "#redes"]])[0]
        pad = "0 6px 12px 0" if k == 0 else "0 0 12px 6px"
        cards += (f'<td class="col" width="50%" valign="top" style="padding:{pad}"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#141414" style="border-collapse:collapse;background-color:#141414;border-radius:16px"><tr><td style="padding:20px">'
                  f'<div style="font-family:Georgia,serif;font-size:44px;line-height:.6;color:#FF5A1F">“</div>'
                  f'<div style="font-size:16px;line-height:1.35;font-weight:700;color:#ffffff;padding-top:6px">{E(t.get("voz") or t.get("t"))}</div>'
                  f'<div style="font-size:13px;color:#bdbdbd;padding-top:8px">{E(t.get("t"))}</div>'
                  f'<a href="{E(src[1])}" style="display:inline-block;margin-top:10px;font-size:12px;font-weight:700;color:#FFB800;text-decoration:none">{E(src[0])} →</a></td></tr></table></td>')
    parts.append(row(lab("Voz do condomínio") + ttl("O que o morador está postando"), "36px 36px 8px"))
    bloco = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr>{cards}</tr></table>'
    if pos:
        t = pos[0]; src = (t.get("src") or [["Fonte", RADAR + "#redes"]])[0]
        bloco += (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#EAF5EE" style="border-collapse:collapse;background-color:#EAF5EE;border-radius:16px"><tr><td style="padding:18px 20px">{chip("Boa notícia", "#2E7D5B")}'
                  f'<div style="font-size:16px;line-height:1.4;font-weight:700;color:#141414;padding-top:8px">{E(t.get("t"))}</div>'
                  f'<div style="font-size:13.5px;color:#3d3d40;padding-top:4px">{E(curto(t.get("txt"), 200))} <a href="{E(src[1])}" style="color:#2E7D5B;font-weight:700;text-decoration:none">{E(src[0])} →</a></div></td></tr></table>')
    parts.append(row(bloco, "10px 36px 0"))

# RECLAMAÇÕES DE CONDOMÍNIO
if CQ:
    linhas = ""
    for q in CQ[:3]:
        linhas += (f'<tr><td width="6" bgcolor="#C62828" style="background-color:#C62828;border-radius:3px">&nbsp;</td><td style="padding:4px 0 14px 16px">'
                   f'<div style="font-size:15px;font-weight:800;color:#141414">{E(q.get("co"))} · {E(q.get("t"))}</div>'
                   f'<div style="font-size:14px;line-height:1.5;color:#3d3d40;padding-top:3px">{E(curto(q.get("d"), 170))}</div>'
                   f'<div style="font-size:12.5px;color:#8a8a8a;padding-top:3px">{nodate(E(q.get("dt")))} · {E(q.get("st"))} · <a href="{E(q.get("u") or RADAR)}" style="color:#FF5A1F;font-weight:700;text-decoration:none">Reclame Aqui →</a></div></td></tr>')
    parts.append(row(lab("Reclamações") + ttl("Queixas recentes de condomínio"), "36px 36px 8px"))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{linhas}</table>', "10px 36px 0"))

# REPUTAÇÃO
if RA:
    linhas = ""
    for r in sorted(RA, key=lambda r: -r["nota"])[:6]:
        me = r.get("me"); bg = "#FFF1EA" if me else "#ffffff"
        seg = "Gás natural" if r.get("s") == "GN" else "GLP"
        linhas += (f'<tr><td bgcolor="{bg}" style="background-color:{bg};padding:10px 12px;border-top:1px solid #EEE9E2;font-size:14px;font-weight:{800 if me else 600};color:#141414">{E(r["n"])} <span style="font-size:11px;font-weight:600;color:#8a8a8a">{seg}</span></td>'
                   f'<td bgcolor="{bg}" align="right" style="background-color:{bg};padding:10px 12px;border-top:1px solid #EEE9E2;font-size:16px;font-weight:900;color:{"#D33100" if me else "#141414"}">{("%.1f" % r["nota"]).replace(".", ",")}</td>'
                   f'<td bgcolor="{bg}" align="right" style="background-color:{bg};padding:10px 12px;border-top:1px solid #EEE9E2;font-size:12.5px;color:#6b6b6b;white-space:nowrap">{E(r.get("tempo", ""))}</td></tr>')
    parts.append(row(lab("Reputação") + ttl("Quem o síndico vê bem no Reclame Aqui"), "36px 36px 8px"))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border:1px solid #EEE9E2"><tr><td style="padding:8px 12px;font-size:10.5px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:#8a8a8a">Empresa</td><td align="right" style="padding:8px 12px;font-size:10.5px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:#8a8a8a">Nota</td><td align="right" style="padding:8px 12px;font-size:10.5px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:#8a8a8a">Resposta</td></tr>{linhas}</table>', "6px 36px 0"))

parts.append(f'<tr><td align="center" style="padding:38px 36px 10px"><table role="presentation" cellpadding="0" cellspacing="0" align="center"><tr><td bgcolor="#141414" align="center" style="background-color:#141414;border-radius:40px;padding:16px 32px"><a href="{RADAR}#condominios" style="color:#ffffff;font-size:16px;font-weight:800;text-decoration:none">Abrir Condomínios no Radar &nbsp;→</a></td></tr></table>'
             f'<div style="font-size:13px;color:#6b6b6b;padding-top:12px">Preço por condomínio, inovação da concorrência e redes sociais, com todas as fontes.</div></td></tr>')
parts.append(f'<tr><td style="padding:24px 36px 30px"><div style="border-top:1px solid #EEE9E2;padding-top:18px;font-size:11.5px;line-height:1.6;color:#8a8a8a"><b style="color:#141414">Radar do Mercado · Condomínios · diário</b> · {E(HOJE.strftime("%d/%m/%Y"))}<br>Dados públicos de agências reguladoras, Confaz, Abegás, Reclame Aqui, portais de síndico, redes sociais e imprensa, com a fonte de cada item. Uso interno Supergasbras. <a href="{ASSINAR}" style="color:#D33100;font-weight:700;text-decoration:none">Indique a newsletter a um colega →</a></div></td></tr>')

pre = E(manchete["t"] if manchete else "Condomínios: o que mudou hoje no gás dos prédios")
doc = f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><meta name="format-detection" content="telephone=no,date=no,address=no,email=no"><title>Radar do Mercado · Condomínios</title>
<style>@media (max-width:620px){{.w{{width:100%!important}}.col{{display:block!important;width:100%!important;box-sizing:border-box;padding:0 0 12px!important}}}}</style></head>
<body bgcolor="#ECE7DF" style="margin:0;padding:0;background-color:#ECE7DF">
<div style="display:none;max-height:0;overflow:hidden">{pre}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#ECE7DF" style="border-collapse:collapse;background-color:#ECE7DF"><tr><td align="center" style="padding:20px 10px 40px">
<table role="presentation" class="w" width="600" cellpadding="0" cellspacing="0" bgcolor="#ffffff" style="border-collapse:collapse;width:600px;max-width:600px;background-color:#ffffff;border-radius:22px;overflow:hidden;font-family:-apple-system,Helvetica,Arial,sans-serif">
{"".join(parts)}
</table></td></tr></table></body></html>'''
assert not PROIBIDO.search(doc), "o boletim não pode falar de telemetria"
open(OUT, "w").write(doc)
print(OUT, len(doc), "notícias:", len(outras) + (1 if manchete else 0), "tarifas:", len(PRICE), "queixas:", min(3, len(CQ)))
print("ASSUNTO:", f'Condomínios · {HOJE.strftime("%d/%m")} · ' + (manchete["t"] if manchete else "o que mudou no gás dos prédios"))
