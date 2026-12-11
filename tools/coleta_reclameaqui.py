#!/usr/bin/env python3
"""Coleta dados públicos do Reclame Aqui para o Radar do Mercado (substitui o Firecrawl).

Roda no GitHub Actions (.github/workflows/coleta-reclameaqui.yml), que tem internet aberta.
Grava em dados/reclameaqui/:
  empresas.json   indicadores de cada perfil (nota, reputação, % respondidas, % resolvidas,
                  % voltariam, nota do consumidor, tempo de resposta), como o site devolve
  segmentos.txt   linhas agregadas empresa × segmento × aba, no formato que
                  tools/ra_segmentos.py lê (mesmas regras do tools/ra_segmentos_ws.sh)
  recentes.json   reclamações recentes por empresa: título, cidade/UF, data, status e link
                  (sem nome de consumidor e sem o texto da reclamação)
  status.json     data da coleta, método usado e erros
O texto completo das reclamações só é usado em memória/arquivo temporário para classificar
o segmento; ele não é gravado no repositório (o repositório é público).

Primeiro tenta HTTP simples; se o Reclame Aqui recusar, abre um Chromium headless
(Playwright) na página da empresa e faz as mesmas chamadas de dentro do navegador.
"""
import json, os, unicodedata, subprocess, sys, tempfile, time, datetime, urllib.request, urllib.error

PERFIS = [  # shortname, rótulo (a 1ª palavra precisa existir no NOME do tools/ra_segmentos.py)
    ("supergasbras", "Supergasbras"),
    ("ultragaz", "Ultragaz"),
    ("consigaz-distribuidora-de-gas", "Consigaz"),
    ("copa-energia", "Copa Energia"),
    ("nacional-gas-butano-distribuidora", "Nacional Gás"),
    ("comgas", "Comgás"),
    ("ceg-gas-natural-fenosa", "Naturgy RJ"),
    ("compagas-companhia-paranaense-de-gas", "Compagas"),
]
SITE = "https://www.reclameaqui.com.br"
API_CO = "https://iosite.reclameaqui.com.br/raichu-io-site-v1/company/shortname/{sn}"
API_Q = ("https://iosearch.reclameaqui.com.br/raichu-io-site-search-v1/query/companyComplains/"
         "{size}/{off}?company={cid}{st}")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
PAGINAS = 10  # 10 reclamações por página do site
OUT = sys.argv[1] if len(sys.argv) > 1 else "dados/reclameaqui"
AQUI = os.path.dirname(os.path.abspath(__file__))
erros, metodo = [], "http"


class Bloqueado(Exception):
    pass


def http_json(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "application/json, text/plain, */*",
        "Origin": SITE, "Referer": SITE + "/"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 503):
            raise Bloqueado(f"HTTP {e.code} em {url}")
        raise
    except json.JSONDecodeError:
        raise Bloqueado(f"resposta não-JSON em {url}")


_pw = None


def _abrir():
    global _pw
    if _pw is None:
        from playwright.sync_api import sync_playwright
        p = sync_playwright().start()
        b = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = b.new_context(user_agent=UA, locale="pt-BR")
        pg = ctx.new_page()
        pg.goto(SITE + "/empresa/supergasbras/", wait_until="domcontentloaded", timeout=90000)
        for _ in range(15):
            pg.wait_for_timeout(2000)
            if "momento" not in pg.title().lower():
                break
        _pw = (p, b, pg, ctx)
    return _pw


def browser_json(url):
    """Faz a chamada de dentro da página do Reclame Aqui (como o próprio site faz)."""
    pg = _abrir()[2]
    r = pg.evaluate("""async (u) => { try { const r = await fetch(u);
                       return [r.status, await r.text()]; } catch (e) { return [0, String(e)]; } }""", url)
    if r[0] != 200:
        raise Bloqueado(f"navegador: HTTP {r[0]} em {url} {r[1][:80] if not r[0] else ''}")
    return json.loads(r[1])


def _listas(o, saida):
    """Acha, em qualquer nível, listas de reclamações (dicts com title e status)."""
    if isinstance(o, list):
        if o and isinstance(o[0], dict) and "title" in o[0] and ("status" in o[0] or "solved" in o[0]):
            saida.append(o)
        else:
            for v in o:
                _listas(v, saida)
    elif isinstance(o, dict):
        for v in o.values():
            _listas(v, saida)


def chamadas_do_site(sn, extra=""):
    """Abre a lista de reclamações da empresa e lê as reclamações embutidas na página (__NEXT_DATA__)."""
    ctx = _abrir()[3]
    pg, vistas = ctx.new_page(), []
    try:
        for pagina in range(1, PAGINAS + 1):
            sep = "&" if extra else "?"
            url = f"{SITE}/empresa/{sn}/lista-reclamacoes/{extra}" + (f"{sep}pagina={pagina}" if pagina > 1 else "")
            r = pg.goto(url, wait_until="domcontentloaded", timeout=90000)
            st = r.status if r else 0
            for _ in range(15):  # espera a verificação "Um momento…" terminar
                pg.wait_for_timeout(2000)
                if "momento" not in pg.title().lower() and "moment" not in pg.title().lower():
                    break
            try:
                pg.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa
                pass
            nd = pg.evaluate("() => { const e = document.getElementById('__NEXT_DATA__'); return e ? e.textContent : null; }")
            achadas = []
            if nd:
                _listas(json.loads(nd), achadas)
            n = sum(len(x) for x in achadas)
            vistas.append((f"{url} -> HTTP {st}, título '{pg.title()[:40]}', "
                           f"next_data={'sim' if nd else 'não'}, reclamações={n}", achadas))
            if not n:
                break
    finally:
        pg.close()
    return vistas


def get(url):
    global metodo
    if metodo == "http":
        try:
            return http_json(url)
        except Bloqueado as e:
            erros.append(str(e) + " (passando para o navegador)")
            metodo = "navegador"
    for i in range(3):
        try:
            return browser_json(url)
        except Exception as e:  # noqa
            if i == 2:
                raise
            time.sleep(4)


def achar(o, *nomes):
    """Primeiro valor de uma das chaves, procurando em qualquer nível."""
    if isinstance(o, dict):
        for n in nomes:
            if n in o and o[n] not in (None, ""):
                return o[n]
        for v in o.values():
            r = achar(v, *nomes)
            if r is not None:
                return r
    elif isinstance(o, list):
        for v in o:
            r = achar(v, *nomes)
            if r is not None:
                return r
    return None


def indices(x):
    """'{finalScore=7.8, totalComplains=588, ...}' -> dict com números."""
    if isinstance(x, dict):
        return x
    d = {}
    for par in str(x or "").strip("{}").split(", "):
        if "=" in par:
            k, v = par.split("=", 1)
            try:
                v = float(v) if "." in v else int(v)
            except ValueError:
                pass
            d[k] = v
    if isinstance(d.get("averageAnswerTime"), (int, float)):
        t = int(d["averageAnswerTime"]); d["tempo_resposta"] = f"{t // 86400}d {t % 86400 // 3600}h"
    return d


def lista_reclamacoes(j):
    for caminho in (("complainResult", "complains", "data"), ("complains", "data"), ("data",)):
        x = j
        for k in caminho:
            x = x.get(k) if isinstance(x, dict) else None
        if isinstance(x, list):
            return x
    return []


def main():
    os.makedirs(OUT, exist_ok=True)
    empresas, recentes = {}, {}
    rows = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
    exemplo_chaves, diag, modo_lista = None, [], "site"
    for sn, rot in PERFIS:
        try:
            co = get(API_CO.format(sn=sn))
        except Exception as e:  # noqa
            erros.append(f"{sn}: empresa: {e}")
            continue
        cid = co.get("id") or achar(co, "companyId")
        empresas[sn] = {"rotulo": rot, "id": cid, "nome_no_site": co.get("companyName"),
                        "url": f"{SITE}/empresa/{sn}/", "seis_meses": indices(co.get("companyIndex6Months")),
                        "outros_periodos": [indices(x) for x in (co.get("companyIndexes") or [])]}
        recentes[sn] = []
        for tab, st in (("all", ""), ("evaluated", "&status=EVALUATED")):
            for off in (0, 50):
                itens = None
                if modo_lista == "api":
                    try:
                        itens = lista_reclamacoes(get(API_Q.format(size=50, off=off, cid=cid, st=st)))
                    except Exception as e:  # noqa
                        erros.append(f"{sn}: reclamações {tab} {off} pela API: {str(e)[:160]}")
                if itens is None:
                    if off:
                        break
                    itens = []
                    vistos = set()
                    for u, listas in chamadas_do_site(sn, "?status=EVALUATED" if st else ""):
                        diag.append(u)
                        for lst in listas:
                            for c in lst:
                                if c.get("id") not in vistos:
                                    vistos.add(c.get("id")); itens.append(c)
                if itens and exemplo_chaves is None:
                    exemplo_chaves = sorted(itens[0].keys())
                for c in itens:
                    texto = ((c.get("title") or "") + " " + (c.get("description") or "")).lower()
                    # sem acentos: as regras do awk usam "." no lugar das letras acentuadas
                    texto = "".join(ch for ch in unicodedata.normalize("NFKD", texto)
                                    if not unicodedata.combining(ch))
                    sc = c.get("score")
                    rows.write(json.dumps({
                        "tab": tab, "c": rot, "t": texto, "s": c.get("status"),
                        "so": bool(c.get("solved")), "e": bool(c.get("evaluated")),
                        "sc": sc if isinstance(sc, (int, float)) else None,
                        "d": bool(c.get("dealAgain")), "dt": str(c.get("created") or "")[:10],
                    }, ensure_ascii=False, separators=(",", ":")) + "\n")
                    if tab == "all" and off == 0 and len(recentes[sn]) < 15:
                        slug, rid = c.get("url"), c.get("id")
                        recentes[sn].append({
                            "titulo": c.get("title"), "data": str(c.get("created") or "")[:10],
                            "cidade": c.get("userCity"), "uf": c.get("userState"),
                            "status": c.get("status"), "resolvida": c.get("solved"),
                            "nota": sc if isinstance(sc, (int, float)) else None,
                            "link": f"{SITE}/{sn}/{slug}_{rid}/" if slug and rid else None})
                if len(itens) < 50:
                    break
                time.sleep(1.5)
        time.sleep(2)
    rows.close()

    # Agregação com as mesmas regras do tools/ra_segmentos_ws.sh (só a parte do awk).
    awk = open(os.path.join(AQUI, "ra_segmentos_ws.sh"), encoding="utf-8").read().split("\n", 1)[1]
    d = tempfile.mkdtemp()
    os.replace(rows.name, os.path.join(d, "rows.jsonl"))
    seg = subprocess.run(["bash", "-c", awk], cwd=d, capture_output=True, text=True)
    if seg.returncode:
        erros.append("agregação: " + seg.stderr[-500:])

    def grava(nome, conteudo):
        with open(os.path.join(OUT, nome), "w", encoding="utf-8") as f:
            f.write(conteudo)

    try:
        antigas = json.load(open(os.path.join(OUT, "empresas.json"), encoding="utf-8"))
        for k, v in antigas.items():
            if k not in empresas and "seis_meses" in v:
                v["obs"] = "dado da coleta anterior"; empresas[k] = v
    except Exception:  # noqa
        pass
    if empresas:
        grava("empresas.json", json.dumps(empresas, ensure_ascii=False, indent=1))
        grava("recentes.json", json.dumps(recentes, ensure_ascii=False, indent=1))
    if seg.stdout.strip():
        grava("segmentos.txt", seg.stdout)
    agora = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    grava("status.json", json.dumps({
        "coletado_em": agora.strftime("%Y-%m-%d %H:%M (Brasília)"), "metodo": metodo,
        "empresas_ok": len(empresas), "linhas_segmento": len(seg.stdout.splitlines()),
        "erros": erros, "chaves_reclamacao": exemplo_chaves,
        "paginas_lidas": diag[:200]}, ensure_ascii=False, indent=1))
    print(open(os.path.join(OUT, "status.json"), encoding="utf-8").read())
    if _pw:
        _pw[1].close(); _pw[0].stop()
    return 0 if empresas else 1


if __name__ == "__main__":
    sys.exit(main())
