#!/usr/bin/env python3
"""Gera o Boletim diário do Radar do Mercado em HTML para e-mail.

Uso: python3 tools/newsletter_diaria.py [index.html] [saida.html] [AAAA-MM-DD] [--semanal] [--curto]
Lê os dados do index.html (NEWS, PRICE, RA, LIC_UF, Boletim DSI, Condomínios, Preço Condomínio,
Redes sociais, Inovação, Utilities e PDD) e escreve um HTML com
estilos inline e bgcolor em cada bloco colorido (compatível com Outlook e Mail do iPhone).
Mesmo visual da edição Condomínios aprovada pelo Thiago. Nunca falar de telemetria.
"""
import json, re, subprocess, sys, html, datetime as dt

SEMANAL = "--semanal" in sys.argv  # versão semanal por e-mail (Boletim DSI semanal)
CURTO = "--curto" in sys.argv  # e-mail curto: destaques + link para a edição completa no site (economiza tokens no envio)
sys.argv = [a for a in sys.argv if a not in ("--semanal", "--curto")]

SRC = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/newsletter_diaria.html"
HOJE = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else (dt.datetime.utcnow() - dt.timedelta(hours=3)).date()
RADAR = "https://thbarbosas.github.io/RadarDoMercado/"
ASSINAR = "https://tally.so/r/o9GgpO"
E = lambda s: html.escape(str(s or ""), quote=True)
MES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
DIA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]

def extrair(nomes, src=None):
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
    r = subprocess.run(["node", "-e", js, src or SRC, json.dumps(nomes)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

D = extrair(["NEWS", "PRICE", "RA", "LIC_UF"])
NEWS = sorted(D["NEWS"] or [], key=lambda n: n.get("d", ""), reverse=True)
PRICE = D["PRICE"] or []
RA = D["RA"] or []
LIC = D["LIC_UF"] or []


# ---- seções novas: cada bloco é lido só dentro dos seus marcadores ----
import base64, tempfile, os
FULL = open(SRC, encoding="utf-8").read()
def bloco(k):
    a, b = FULL.find(f"<!--{k}:INICIO-->"), FULL.find(f"<!--{k}:FIM-->")
    return FULL[a:b] if a >= 0 and b > a else ""
def ler(txt, nomes):
    if not txt:
        return {n: None for n in nomes}
    f = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8"); f.write(txt); f.close()
    try:
        return extrair(nomes, f.name)
    except Exception:
        return {n: None for n in nomes}
    finally:
        os.unlink(f.name)
semtel = lambda t: "telemetr" not in json.dumps(t, ensure_ascii=False).lower()
limpa = lambda h: re.sub(r"<(?!/?b>)[^>]+>", "", h or "")
BOL = ler(bloco("BOLETIM"), ["B"])["B"] or {}
CDX = extrair(["CD_PRICE", "CD_NEWS"])
CDP = [c for c in (CDX["CD_PRICE"] or []) if semtel(c)][:3]
RED = ler(bloco("REDES"), ["T"])["T"] or []
CGD = ler(bloco("CONGENERES"), ["D"])["D"] or {}
UTN = ler(bloco("UTILITIES"), ["N"])["N"] or []
PDT = ler(bloco("PDD"), ["T"])["T"] or []
PRC = {}
m = re.search(r'id="precoSrc">\s*([A-Za-z0-9+/=\s]+?)\s*</script>', bloco("PRECO"))
if m:
    try:
        doc_preco = base64.b64decode(re.sub(r"\s", "", m.group(1))).decode("utf-8")
        PRC = ler("<script>" + doc_preco + "</script>", ["pracas", "MED"])
    except Exception:
        PRC = {}

ontem = (HOJE - dt.timedelta(days=2)).isoformat()
novas = [n for n in NEWS if n.get("d", "") >= ontem] or NEWS[:6]
# Supergasbras primeiro, depois GLP, depois o resto
def peso(n):
    t = (n.get("co", "") + n.get("t", "")).lower()
    return (0 if "supergasbras" in t else 1 if n.get("seg") == "GLP" else 2, n.get("d", "") and -int(n["d"].replace("-", "")))
novas = sorted(novas, key=peso)
manchete = novas[0] if novas else None
top, resto = novas[1:4], novas[4:10]
p13 = PRICE[-1] if PRICE else None
lic = sorted([l for l in LIC if HOJE.isoformat() <= l.get("d", "") <= (HOJE + dt.timedelta(days=10)).isoformat()], key=lambda l: l["d"])[:6]
ra = sorted([r for r in RA if r.get("s") == "GLP" and r.get("nota") is not None], key=lambda r: -r["nota"])

# ---- edição personalizada para inscritos (opcional; sem variáveis, gera a edição completa de sempre) ----
# RADAR_TEMAS: temas marcados no formulário de inscrição, separados por "|"; RADAR_NOME: primeiro nome do inscrito.
import os
_T = os.environ.get("RADAR_TEMAS", "").strip()
TEMAS = [t.strip() for t in _T.split("|") if t.strip()] or None
NOME = os.environ.get("RADAR_NOME", "").strip()
def quer(*nomes):
    return TEMAS is None or any(n in TEMAS for n in nomes)
lim30 = (HOJE - dt.timedelta(days=30)).isoformat()
agbio = []
if TEMAS and quer("Agronegócio", "BioGL e biometano"):
    usados = {id(n) for n in novas[:10]}
    def _ok(n):
        cl = n.get("cli") or []
        return (("agro" in cl and "Agronegócio" in TEMAS) or (("biogl" in cl or n.get("tema") == "sustentabilidade") and "BioGL e biometano" in TEMAS))
    agbio = [n for n in NEWS if n.get("d", "") >= lim30 and id(n) not in usados and _ok(n)][:4]

def lab(t, c="#FF5A1F"):
    return f'<div style="font-size:11px;font-weight:800;letter-spacing:2.5px;text-transform:uppercase;color:{c}">{E(t)}</div>'
def ttl(t):
    return f'<div style="font-size:24px;line-height:1.15;font-weight:800;color:#141414;letter-spacing:-.4px;padding-top:6px">{t}</div>'
def chip(t, bg, fg="#ffffff"):
    return f'<table role="presentation" cellpadding="0" cellspacing="0" style="display:inline-table;border-collapse:collapse"><tr><td bgcolor="{bg}" style="background-color:{bg};color:{fg};font-size:10px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;border-radius:20px;padding:4px 10px">{E(t)}</td></tr></table>'
def num(i):
    return f'<table role="presentation" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr><td width="32" height="32" bgcolor="#141414" align="center" valign="middle" style="background-color:#141414;border-radius:16px;color:#ffffff;font-size:15px;font-weight:800;width:32px;height:32px;line-height:32px">{i}</td></tr></table>'
def curto(s, n=190):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"
def nodate(s):  # evita que o celular transforme datas em link
    return re.sub(r"(\d)/(\d)", r"\1/&#8203;\2", s)
SEG = {"GLP": ("GLP", "#FF5A1F"), "GN": ("Gás natural", "#2F5FA7"), "BioGL": ("BioGL", "#2E7D5B")}


def secao(rotulo, titulo, inner, link, txt_link, pad="36px 36px 8px"):
    parts.append(row(lab(rotulo) + ttl(titulo), pad))
    parts.append(row(inner + f'<div style="padding-top:10px"><a href="{RADAR}{link}" style="font-size:13px;font-weight:800;color:#FF5A1F;text-decoration:none">{txt_link} →</a></div>', "6px 36px 0"))
def lista(itens):
    return '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">' + "".join(itens) + "</table>"
def li(titulo, texto, meta="", destaque=None):
    d = f'<td align="right" valign="top" style="padding:12px 0 12px 10px;border-top:1px solid #EEE9E2;font-size:15px;font-weight:900;color:#141414;white-space:nowrap">{destaque}</td>' if destaque else ""
    mt = f'<br><span style="font-size:12px;color:#8a8a8a">{meta}</span>' if meta else ""
    return (f'<tr><td valign="top" style="padding:12px 0;border-top:1px solid #EEE9E2;font-size:14px;line-height:1.5;color:#3d3d40">'
            f'<b style="color:#141414">{titulo}</b><br>{texto}{mt}</td>{d}</tr>')

data_txt = f"{DIA[HOJE.weekday()]}, {HOJE.day} de {MES[HOJE.month-1]} de {HOJE.year}"
row = lambda inner, pad="34px 36px 8px": f'<tr><td style="padding:{pad}">{inner}</td></tr>'

parts = []
parts.append(f'<tr><td bgcolor="#141414" style="background-color:#141414;padding:30px 36px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr><td style="font-size:15px;font-weight:800;color:#ffffff">Radar do <span style="color:#FF5A1F">Mercado</span></td><td align="right">{chip("Boletim diário", "#FF5A1F")}</td></tr></table>'
             f'<div style="font-size:12px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#9a9a9a;padding-top:22px">{E(data_txt)}</div>'
             f'<div style="font-size:30px;line-height:1.12;font-weight:800;color:#ffffff;letter-spacing:-.8px;padding:10px 0 12px">{E(manchete["t"]) if manchete else "Sem novidades relevantes desde ontem."}</div>'
             f'<div style="font-size:15px;line-height:1.5;color:#C9C9C9;padding-bottom:26px">{E(curto(manchete.get("s"), 220)) if manchete else ""}</div></td></tr>')
if p13 and quer("Preços e reajustes", "Market share e vendas"):
    parts.append(f'<tr><td bgcolor="#141414" style="background-color:#141414;padding:0 36px 32px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#FF5A1F" style="border-collapse:collapse;background-color:#FF5A1F;border-radius:18px"><tr><td style="padding:20px 24px">'
                 f'<div style="font-size:11px;font-weight:800;letter-spacing:2.5px;text-transform:uppercase;color:#FFE3D6">Botijão P13 · última pesquisa da ANP</div>'
                 f'<div style="font-size:52px;line-height:1;font-weight:900;color:#ffffff;letter-spacing:-1.5px;padding-top:6px">R$ ' + f'{p13["v"]:.2f}'.replace(".", ",") +
                 f'</div><div style="font-size:13px;color:#ffffff;padding-top:8px">{nodate(E(p13.get("l", "")))}</div></td></tr></table></td></tr>')

if NOME or TEMAS:
    ola = f"Olá, {E(NOME)}! " if NOME else ""
    tm = f'Esta edição traz os temas que você escolheu: <b style="color:#141414">{E(", ".join(TEMAS))}</b>.' if TEMAS else ""
    parts.append(row(f'<div style="font-size:14.5px;line-height:1.55;color:#3d3d40">{ola}{tm}</div>', "26px 36px 0"))
if agbio:
    itens = [li(E(n["t"]), E(curto(n.get("s"), 200)), f'{E(n.get("uf", ""))} · {nodate(E(n.get("dl", "")))} · <a href="{E(n.get("u", RADAR))}" style="color:#FF5A1F;font-weight:700;text-decoration:none">{E(n.get("src", "fonte"))}</a>') for n in agbio]
    rot = " e ".join([t for t, k in (("Agronegócio", "Agronegócio"), ("BioGL", "BioGL e biometano")) if k in TEMAS])
    secao(rot, "No campo e na energia renovável", lista(itens), "#agro", "Ver Agronegócio")

tres = [limpa(t) for t in (BOL.get("tres") or []) if semtel(t)][:3]
if tres:
    itens = "".join(f'<tr><td width="44" valign="top" style="padding:12px 0">{num(i)}</td><td style="padding:12px 0;font-size:15px;line-height:1.5;color:#3d3d40;{"border-bottom:1px solid #EEE9E2;" if i < len(tres) else ""}">{nodate(t)}</td></tr>' for i, t in enumerate(tres, 1))
    ed = E(re.sub(r"^Edição de ", "", BOL.get("ed", "")))
    secao("Boletim DSI · " + (re.sub(r"^.*?semana", "semana", BOL.get("ed", "")) or "a semana"), "A semana em 3 pontos", lista([itens]), "#boletim", "Ler o boletim completo", "34px 36px 8px")


if top:
    itens = ""
    for i, n in enumerate(top, 1):
        sg = SEG.get(n.get("seg"), ("", "#7A7A7A"))
        borda = "border-bottom:1px solid #EEE9E2;" if i < len(top) else ""
        itens += (f'<tr><td width="44" valign="top" style="padding:12px 0">{num(i)}</td><td style="padding:12px 0;{borda}font-size:15px;line-height:1.5;color:#3d3d40">'
                  f'<b style="color:#141414">{E(n["t"])}</b><br><span style="font-size:12px;color:#8a8a8a">{E(sg[0])} · {E(n.get("uf", ""))} · {E(n.get("co", ""))} · </span>'
                  f'<a href="{E(n.get("u", RADAR + "#noticias"))}" style="font-size:12px;font-weight:700;color:#FF5A1F;text-decoration:none">{E(n.get("src", "fonte"))} →</a></td></tr>')
    parts.append(row(lab("Em 30 segundos") + ttl("O que mudou hoje")))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{itens}</table>', "6px 36px 0"))

if resto:
    cards = ""
    for n in resto:
        sg = SEG.get(n.get("seg"), ("Mercado", "#7A7A7A"))
        cards += (f'<tr><td style="padding:0 0 10px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#F6F4F1" style="border-collapse:collapse;background-color:#F6F4F1;border-radius:14px"><tr><td style="padding:14px 16px">'
                  f'{chip(sg[0], sg[1])} <span style="font-size:11.5px;color:#8a8a8a">&nbsp;{E(n.get("uf", ""))} · {nodate(E(n.get("dl", "")))}</span>'
                  f'<div style="font-size:15px;line-height:1.35;font-weight:700;color:#141414;padding-top:8px">{E(n["t"])}</div>'
                  f'<div style="font-size:13.5px;line-height:1.5;color:#3d3d40;padding-top:4px">{E(curto(n.get("s")))} <a href="{E(n.get("u", RADAR))}" style="color:#FF5A1F;font-weight:700;text-decoration:none">Ler →</a></div></td></tr></table></td></tr>')
    parts.append(row(lab("Notícias") + ttl("Também no radar"), "34px 36px 8px"))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{cards}</table>', "6px 36px 0"))

if CDP and quer("Condomínios", "Preços e reajustes"):
    itens = [li(E(c.get("e", "")), E(curto(c.get("m", ""), 200)), nodate(E((c.get("t", "") + " · " + c.get("v", "")).strip(" ·")))) for c in CDP]
    secao("Condomínios", "Reajustes que chegam aos prédios", lista(itens), "#condominios", "Ver Condomínios")

pr = [x for x in (PRC.get("pracas") or []) if isinstance(x, dict) and x.get("m3")]
if pr and quer("Condomínios", "Preços e reajustes"):
    pr = sorted(pr, key=lambda x: -x["m3"])[:5]
    itens = [li(E(x["p"]), E(x.get("c", "")), "", "R$ " + f'{x["m3"] * 1.25:.2f}'.replace(".", ",") + "/kg") for x in pr]
    med = PRC.get("MED")
    intro = f'<div style="font-size:14px;line-height:1.5;color:#3d3d40;padding-bottom:6px">Até quanto o GLP a granel pode custar para empatar com a conta de gás natural em cada praça. Mediana do granel nos condomínios: <b style="color:#141414">R$ {str(med).replace(".", ",")}/kg</b>.</div>' if med else ""
    secao("Preço Condomínio", "GLP a granel × gás natural", intro + lista(itens), "#precocond", "Ver o estudo de preço")

red = [t for t in RED if semtel(t)][:3]
if red and quer("Redes sociais"):
    TOM = {"neg": ("Negativo", "#D33100"), "pos": ("Positivo", "#2E7D5B"), "mix": ("Dividido", "#8a5d00")}
    itens = [li(E(t.get("t", "")), E(curto(t.get("txt", ""), 200)), chip(*TOM.get(t.get("tom"), ("", "#7A7A7A"))) + f' &nbsp;{E(" · ".join(t.get("onde") or []))}') for t in red]
    secao("Redes sociais · Residencial", "O que síndicos e moradores estão falando", lista(itens), "#redes", "Ver Redes sociais")

inov = []
for co in (CGD.get("CO") or []):
    for it in (co.get("inov") or [])[:1]:
        if semtel(it) and len(inov) < 4:
            fonte = (it.get("src") or [["fonte", RADAR + "#congeneres"]])[0]
            inov.append(li(E(co.get("n", "")), E(curto(it.get("t", ""), 190)), f'<a href="{E(fonte[1])}" style="color:#FF5A1F;font-weight:700;text-decoration:none">{E(fonte[0])}</a>'))
if inov and quer("Concorrentes e inovação"):
    secao("Inovação", "O que os concorrentes estão inovando", lista(inov), "#congeneres", "Ver Inovação")

utn = [n for n in UTN if isinstance(n, list) and len(n) >= 8 and semtel(n)][:3]
if utn and quer("Concorrentes e inovação"):
    itens = [li(E(n[3]), E(curto(n[5], 200)), f'{E(n[2])} · {nodate(E(n[0]))} · <a href="{E(n[7])}" style="color:#FF5A1F;font-weight:700;text-decoration:none">{E(n[6])}</a>') for n in utn]
    secao("Utilities", "Inovação e NPS nas concessionárias", lista(itens), "#utilities", "Ver Utilities")

pdt = [t for t in PDT if isinstance(t, list) and len(t) >= 9 and t[4] in ("up", "dn") and semtel(t)][:4]
if pdt and quer("Concorrentes e inovação", "Market share e vendas"):
    SETA = {"up": ("▲ Sobe", "#D33100"), "dn": ("▼ Cai", "#2E7D5B")}
    itens = [li(E(t[0]), limpa(t[3]), E(t[2]), f'<span style="color:{SETA[t[4]][1]};font-size:13px">{SETA[t[4]][0]}</span>') for t in pdt]
    secao("PDD", "Inadimplência nas utilities de energia e gás", lista(itens), "#pdd", "Ver PDD")


if lic and quer("Licitações e editais"):
    linhas = ""
    for l in lic:
        d = dt.date.fromisoformat(l["d"])
        linhas += (f'<tr><td valign="top" width="58" style="padding:10px 0;border-top:1px solid #EEE9E2"><table role="presentation" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr><td bgcolor="#FFF6E0" align="center" style="background-color:#FFF6E0;border:1px solid #FFB800;border-radius:10px;padding:6px 8px;font-size:15px;font-weight:900;color:#141414;line-height:1.1">{d.day:02d}<br><span style="font-size:9.5px;font-weight:800;color:#8a5d00;text-transform:uppercase">{MES[d.month-1][:3]}</span></td></tr></table></td>'
                   f'<td style="padding:10px 0 10px 12px;border-top:1px solid #EEE9E2;font-size:14px;line-height:1.45;color:#3d3d40"><b style="color:#141414">{E(l.get("uf"))} · {E(l.get("org"))}</b><br>{E(l.get("t"))}<br>'
                   f'<span style="font-size:12.5px;color:#8a8a8a">{E(l.get("val") or "valor não informado")}</span> · <a href="{E(l.get("u", RADAR + "#licitacoes"))}" style="font-size:12.5px;font-weight:700;color:#FF5A1F;text-decoration:none">Ver edital →</a></td></tr>')
    parts.append(row(lab("Licitações") + ttl("Editais de GLP abrindo nos próximos dias"), "36px 36px 8px"))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{linhas}</table>', "6px 36px 0"))

if ra and quer("Reputação (Reclame Aqui)"):
    linhas = ""
    for r in ra[:5]:
        me = r.get("me")
        bg = "#FFF1EA" if me else "#ffffff"
        linhas += (f'<tr><td bgcolor="{bg}" style="background-color:{bg};padding:10px 12px;border-top:1px solid #EEE9E2;font-size:14px;font-weight:{800 if me else 600};color:#141414">{E(r["n"])}</td>'
                   f'<td bgcolor="{bg}" align="right" style="background-color:{bg};padding:10px 12px;border-top:1px solid #EEE9E2;font-size:16px;font-weight:900;color:{"#D33100" if me else "#141414"}">{("%.1f" % r["nota"]).replace(".", ",")}</td>'
                   f'<td bgcolor="{bg}" align="right" style="background-color:{bg};padding:10px 12px;border-top:1px solid #EEE9E2;font-size:12.5px;color:#6b6b6b;white-space:nowrap">{E(r.get("tempo", ""))}</td></tr>')
    parts.append(row(lab("Reputação") + ttl("Reclame Aqui · GLP"), "36px 36px 8px"))
    parts.append(row(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border:1px solid #EEE9E2"><tr><td style="padding:8px 12px;font-size:10.5px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:#8a8a8a">Empresa</td><td align="right" style="padding:8px 12px;font-size:10.5px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:#8a8a8a">Nota</td><td align="right" style="padding:8px 12px;font-size:10.5px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:#8a8a8a">Resposta</td></tr>{linhas}</table>', "6px 36px 0"))

parts.append(f'<tr><td align="center" style="padding:38px 36px 10px"><table role="presentation" cellpadding="0" cellspacing="0" align="center"><tr><td bgcolor="#141414" align="center" style="background-color:#141414;border-radius:40px;padding:16px 32px"><a href="{RADAR}" style="color:#ffffff;font-size:16px;font-weight:800;text-decoration:none">Abrir o Radar completo &nbsp;→</a></td></tr></table>'
             f'<div style="font-size:13px;color:#6b6b6b;padding-top:12px">Preços, market share, notícias por estado, licitações, reputação, condomínios, preço condomínio, redes sociais, inovação, utilities e PDD.</div></td></tr>')
parts.append(f'<tr><td style="padding:24px 36px 30px"><div style="border-top:1px solid #EEE9E2;padding-top:18px;font-size:11.5px;line-height:1.6;color:#8a8a8a"><b style="color:#141414">Radar do Mercado · Boletim diário</b> · {E(HOJE.strftime("%d/%m/%Y"))}<br>Dados públicos de ANP, Sindigás, Abegás, agências reguladoras, Reclame Aqui, portais de licitação e imprensa, com a fonte de cada item. Uso interno Supergasbras. {"Você recebe esta edição porque se inscreveu no Boletim do Radar. Para sair, responda este e-mail com a palavra cancelar. " if (NOME or TEMAS) else ""}<a href="{ASSINAR}" style="color:#D33100;font-weight:700;text-decoration:none">Indique a newsletter a um colega →</a></div></td></tr>')

preheader = E(manchete["t"] if manchete else "Boletim diário do Radar do Mercado")
doc = f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><meta name="format-detection" content="telephone=no,date=no,address=no,email=no"><title>Radar do Mercado · Boletim diário</title>
<style>@media (max-width:620px){{.w{{width:100%!important}}}}</style></head>
<body bgcolor="#ECE7DF" style="margin:0;padding:0;background-color:#ECE7DF">
<div style="display:none;max-height:0;overflow:hidden">{preheader}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#ECE7DF" style="border-collapse:collapse;background-color:#ECE7DF"><tr><td align="center" style="padding:20px 10px 40px">
<table role="presentation" class="w" width="600" cellpadding="0" cellspacing="0" bgcolor="#ffffff" style="border-collapse:collapse;width:600px;max-width:600px;background-color:#ffffff;border-radius:22px;overflow:hidden;font-family:-apple-system,Helvetica,Arial,sans-serif">
{"".join(parts)}
</table></td></tr></table></body></html>'''
assert "telemetr" not in doc.lower()
if SEMANAL:
    doc = doc.replace("Boletim diário", "Boletim semanal")
if CURTO:
    url_ed = RADAR + "newsletter/" + HOJE.isoformat() + ".html"
    ini = HOJE - dt.timedelta(days=6)
    per = f"semana de {ini.strftime('%d/%m')} a {HOJE.strftime('%d/%m')}"
    li_ = "".join(f'<tr><td valign="top" style="padding:8px 10px 8px 0;font:700 15px Arial,sans-serif;color:#D33100">{i+1}</td><td style="padding:8px 0;font:15px/1.5 Arial,sans-serif;color:#3d3d40">{t}</td></tr>' for i, t in enumerate(tres))
    man = f'<p style="margin:18px 0 0;font:14px/1.5 Arial,sans-serif;color:#3d3d40"><b>Manchete:</b> {E(manchete["t"])}</p>' if manchete else ""
    btn = lambda u, t, bg, fg: f'<a href="{u}" style="display:inline-block;margin:6px 8px 0 0;padding:12px 20px;border-radius:8px;background:{bg};color:{fg};font:700 14px Arial,sans-serif;text-decoration:none">{t}</a>'
    doc = f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0;background:#F4F1EC"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#F4F1EC"><tr><td align="center" style="padding:24px 12px"><table role="presentation" width="600" cellpadding="0" cellspacing="0" bgcolor="#FFFFFF" style="max-width:600px;width:100%;border-radius:12px"><tr><td bgcolor="#141414" style="background:#141414;padding:24px 30px;border-radius:12px 12px 0 0"><div style="font:700 12px Arial,sans-serif;letter-spacing:.08em;color:#F2B800;text-transform:uppercase">Radar do Mercado · Boletim DSI semanal</div><div style="font:700 22px Arial,sans-serif;color:#fff;margin-top:6px">{E(per)}</div></td></tr><tr><td style="padding:26px 30px"><p style="margin:0 0 14px;font:15px Arial,sans-serif;color:#141414">{("Olá, " + E(NOME) + "!") if NOME else "Olá!"}</p><p style="margin:0 0 12px;font:700 13px Arial,sans-serif;color:#8a8a8a;text-transform:uppercase">A semana em 3 pontos</p><table role="presentation" cellpadding="0" cellspacing="0">{li_}</table>{man}<div style="margin-top:22px">{btn(url_ed, "Ler o boletim completo", "#D33100", "#fff")}{btn(RADAR, "Abrir o Radar", "#141414", "#fff")}</div></td></tr><tr><td style="padding:0 30px 24px;font:11.5px/1.6 Arial,sans-serif;color:#8a8a8a">Você recebe este boletim às segundas porque se inscreveu no Radar do Mercado. Para sair, responda este e-mail pedindo o cancelamento.</td></tr></table></td></tr></table></body></html>'''
open(OUT, "w").write(doc)
print(OUT, len(doc), "manchete:", manchete["t"] if manchete else "-")
if SEMANAL:
    ini = HOJE - dt.timedelta(days=6)
    print("ASSUNTO:", f'Boletim DSI semanal · semana de {ini.strftime("%d/%m")} a {HOJE.strftime("%d/%m")} · ' + (manchete["t"] if manchete else "Radar do Mercado"))
else:
    print("ASSUNTO:", f'Radar do Mercado · {HOJE.strftime("%d/%m")} · ' + (manchete["t"] if manchete else "Boletim diário"))
