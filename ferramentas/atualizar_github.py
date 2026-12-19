"""Gera os cards automáticos da seção "No GitHub" (roda todo dia pela GitHub Action).

  imagens/github/estatisticas.png   repositórios, estrelas, PRs, contribuições, desde quando
  imagens/github/ultimo-avanco.png  commit mais recente do repositório da trilha
  imagens/github/por-mes.png        contribuições por mês (últimos 12 meses)
  imagens/github/linguagens.png     linguagens dos repositórios públicos
  imagens/github/sequencia.png      total de contribuições, sequência atual e maior sequência

Precisa de um token do GitHub na variável GITHUB_TOKEN (a Action já fornece).
No computador, se não houver, usa o token do gh (gh auth token).
"""
import collections, datetime as dt, json, os, subprocess, urllib.request

import gerar_imagens as G

USUARIO = "Lusques"
REPO_TRILHA = "Lusques/trilha-full-stack"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
E = G.E
_TOKEN = None


def token():
    global _TOKEN
    if not _TOKEN:
        _TOKEN = os.environ.get("GITHUB_TOKEN") or subprocess.run(
            ["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    return _TOKEN


def api(url, corpo=None):
    req = urllib.request.Request(url, data=json.dumps(corpo).encode() if corpo else None,
                                 headers={"Authorization": f"Bearer {token()}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "readme-perfil"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def gql(q, **v):
    r = api("https://api.github.com/graphql", {"query": q, "variables": v})
    if "errors" in r:
        raise SystemExit(r["errors"])
    return r["data"]


def dados():
    u = gql("""query($u:String!){user(login:$u){createdAt pullRequests{totalCount}
      repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){totalCount
        nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""",
            u=USUARIO)["user"]
    # todos os dias desde que a conta existe (um pedido por ano)
    dias, total = {}, 0
    inicio = int(u["createdAt"][:4])
    hoje = dt.date.today()
    for ano in range(inicio, hoje.year + 1):
        c = gql("""query($u:String!,$de:DateTime!,$ate:DateTime!){user(login:$u){contributionsCollection(from:$de,to:$ate){
          contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""",
                u=USUARIO, de=f"{ano}-01-01T00:00:00Z", ate=f"{ano}-12-31T23:59:59Z")
        cal = c["user"]["contributionsCollection"]["contributionCalendar"]
        total += cal["totalContributions"]
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                dias[d["date"]] = d["contributionCount"]
    ultimo_ano = u["contributionsCollection"]["contributionCalendar"]
    mes = collections.Counter()
    for w in ultimo_ano["weeks"]:
        for d in w["contributionDays"]:
            mes[d["date"][:7]] += d["contributionCount"]
    ling = collections.Counter()
    cores = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            ling[e["node"]["name"]] += e["size"]
            cores[e["node"]["name"]] = e["node"]["color"] or "#8f99bd"
    c = api(f"https://api.github.com/repos/{REPO_TRILHA}/commits?per_page=1")[0]
    return dict(
        repos=u["repositories"]["totalCount"], estrelas=sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        prs=u["pullRequests"]["totalCount"], ano=ultimo_ano["totalContributions"], desde=inicio,
        dias=dias, total=total, mes=mes, ling=ling, cores=cores,
        msg=c["commit"]["message"].split("\n")[0],
        quando=dt.datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00")))


def sequencias(dias):
    hoje = dt.date.today()
    datas = sorted(dt.date.fromisoformat(d) for d in dias if dt.date.fromisoformat(d) <= hoje)
    ativo = {d for d in datas if dias[d.isoformat()] > 0}
    # atual: termina hoje (ou ontem, se hoje ainda não teve contribuição)
    d = hoje if hoje in ativo else hoje - dt.timedelta(days=1)
    atual, fim_atual = 0, d
    while d in ativo:
        atual += 1
        d -= dt.timedelta(days=1)
    maior, ini_m, fim_m, run, ini = 0, None, None, 0, None
    for d in datas:
        if d in ativo:
            run, ini = (run + 1, ini or d)
            if run > maior:
                maior, ini_m, fim_m = run, ini, d
        else:
            run, ini = 0, None
    return atual, fim_atual, maior, ini_m, fim_m


def titulo(t, dir_=""):
    extra = f"<span style='margin-left:auto;color:var(--mut);font-size:16px'>{dir_}</span>" if dir_ else ""
    return f"<div style='display:flex;align-items:center;margin-bottom:14px'><span style='font-size:20px;font-weight:700;color:var(--yel)'>{t}</span>{extra}</div>"


def img_estatisticas(d):
    linhas = [("Repositórios públicos", d["repos"]), ("Estrelas recebidas", d["estrelas"]), ("Pull requests", d["prs"]),
              ("Contribuições em 12 meses", d["ano"]), ("No GitHub desde", d["desde"])]
    corpo = "".join(f"""<div style="display:flex;align-items:center;gap:10px;padding:6px 0;border-bottom:1px solid #18214a">
   <i style="width:9px;height:9px;border-radius:50%;background:var(--azul);flex:none"></i><span style="flex:1;font-size:16px;color:#d3d9f0">{t}</span>
   <b style="font-size:18px">{v}</b></div>""" for t, v in linhas)
    return G.pagina(f"<div class='card' style='height:300px;padding:22px'>{titulo('Estatísticas')}{corpo}</div>", G.MEIA), 500


def img_ultimo(d):
    return G.pagina(f"""<div class="card" style="height:300px;padding:22px;display:flex;flex-direction:column">
 {titulo('Último avanço na trilha')}
 <div style="display:flex;gap:12px;flex:1">
  <div style="width:14px;flex:none;display:flex;flex-direction:column;align-items:center"><i style="width:14px;height:14px;border-radius:50%;background:var(--yel);display:block;margin-top:4px"></i><i style="flex:1;width:2px;background:var(--lin);display:block;margin-top:4px"></i></div>
  <div><div style="font-size:17px;font-weight:600;line-height:1.45">{E(d['msg'])}</div>
   <div style="font-size:16px;color:var(--mut);margin-top:8px">{d['quando']:%d/%m/%Y} · trilha-full-stack</div></div></div>
 <div style="font-size:16px;color:var(--azul);font-weight:500">ver o diário de estudos →</div></div>""", G.MEIA), 500


def img_por_mes(d):
    hoje = dt.date.today().replace(day=1)
    chaves = []
    for k in range(11, -1, -1):
        a, m = divmod(hoje.year * 12 + hoje.month - 1 - k, 12)
        chaves.append(f"{a}-{m + 1:02d}")
    v = [d["mes"][c] for c in chaves]
    mx = max(v) or 1
    top = v.index(max(v))
    cols = ""
    for i, (c, x) in enumerate(zip(chaves, v)):
        h = max(4, round(x / mx * 130)) if x else 3
        cor = "var(--yel)" if i == top and x else ("var(--azul)" if x else "var(--lin)")
        cols += f"""<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:6px">
   <div style="width:100%;height:{h}px;border-radius:4px 4px 2px 2px;background:{cor}"></div>
   <span style="font-size:16px;color:{'var(--yel)' if i == top and x else 'var(--mut)'}">{MESES[int(c[5:]) - 1][0].upper()}</span></div>"""
    return G.pagina(f"""<div class="card" style="height:300px;padding:22px;display:flex;flex-direction:column">
 {titulo('Contribuições por mês', f"{sum(v)}")}
 <div style="display:flex;gap:5px;align-items:flex-end;flex:1">{cols}</div></div>""", G.MEIA), 500


def img_linguagens(d):
    tot = sum(d["ling"].values()) or 1
    top = d["ling"].most_common(6)
    barra = "".join(f"<i style='display:block;height:100%;width:{s * 100 / tot}%;background:{d['cores'][n]}'></i>" for n, s in top)
    itens = "".join(f"""<div style="display:flex;align-items:center;gap:8px;font-size:16px;padding:4px 0">
   <i style="width:10px;height:10px;border-radius:50%;background:{d['cores'][n]};flex:none"></i><span style="flex:1">{E(n)}</span>
   <span style="color:var(--mut)">{s * 100 / tot:.0f}%</span></div>""" for n, s in top)
    return G.pagina(f"""<div class="card" style="height:300px;padding:22px">{titulo('Linguagens', 'repositórios públicos')}
 <div style="display:flex;height:12px;border-radius:6px;overflow:hidden;background:var(--lin);margin-bottom:14px">{barra}</div>
 <div style="display:grid;grid-template-columns:1fr 1fr;column-gap:22px">{itens}</div></div>""", G.MEIA), 500


def img_sequencia(d):
    atual, fim_atual, maior, ini_m, fim_m = sequencias(d["dias"])
    fmt = lambda x: f"{x:%d/%m/%Y}" if x else "-"
    col = lambda num, rot, sub, cor="#fff": f"""<div style="flex:1;text-align:center;padding:6px 10px">
   <div style="font-size:44px;font-weight:800;color:{cor};line-height:1.05">{num}</div>
   <div style="font-size:17px;font-weight:600;margin-top:6px">{rot}</div><div style="font-size:16px;color:var(--mut);margin-top:2px">{sub}</div></div>"""
    sep = "<div style='width:2px;background:var(--lin);align-self:stretch'></div>"
    return G.pagina(f"""<div class="card" style="padding:22px 18px;display:flex;align-items:center">
 {col(d['total'], 'Contribuições', f"desde {d['desde']}")}{sep}
 {col(atual, 'Sequência atual', 'dias seguidos' if atual != 1 else 'dia', 'var(--yel)')}{sep}
 {col(maior, 'Maior sequência', f"{fmt(ini_m)} a {fmt(fim_m)}")}</div>""", G.LARG), 400


if __name__ == "__main__":
    d = dados()
    ch = G.chrome()
    for rel, (doc, alt) in [("github/estatisticas.png", img_estatisticas(d)), ("github/ultimo-avanco.png", img_ultimo(d)),
                            ("github/por-mes.png", img_por_mes(d)), ("github/linguagens.png", img_linguagens(d)),
                            ("github/sequencia.png", img_sequencia(d))]:
        print("ok", G.render(rel, doc, alt, ch))
