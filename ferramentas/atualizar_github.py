"""Gera os cards automáticos da seção "No GitHub" (roda todo dia pela GitHub Action).

  imagens/github/ultimo-avanco.png  -> commit mais recente do repositório da trilha
  imagens/github/por-mes.png        -> contribuições por mês (últimos 12 meses)

Precisa de um token do GitHub na variável GITHUB_TOKEN (a Action já fornece).
No computador, se não houver, usa o token do gh (gh auth token).
"""
import collections, datetime as dt, json, os, subprocess, urllib.request

import gerar_imagens as G

USUARIO = "Lusques"
REPO_TRILHA = "Lusques/trilha-full-stack"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
E = G.E


def token():
    t = os.environ.get("GITHUB_TOKEN")
    if not t:
        t = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    return t


def api(url, corpo=None):
    req = urllib.request.Request(url, data=json.dumps(corpo).encode() if corpo else None,
                                 headers={"Authorization": f"Bearer {token()}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "readme-perfil"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def dados():
    c = api(f"https://api.github.com/repos/{REPO_TRILHA}/commits?per_page=1")[0]
    msg = c["commit"]["message"].split("\n")[0]
    quando = dt.datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00"))
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions
           weeks{contributionDays{date contributionCount}}}}}}"""
    cal = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USUARIO}})
    cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    mes = collections.Counter()
    for w in cal["weeks"]:
        for d in w["contributionDays"]:
            mes[d["date"][:7]] += d["contributionCount"]
    return msg, quando, mes, cal["totalContributions"]


def img_ultimo(msg, quando):
    return G.pagina(f"""<div class="card" style="height:246px;padding:24px 28px;display:flex;flex-direction:column">
 <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:20px;font-weight:700;color:var(--yel)">Último avanço na trilha</span>
  <span class="mono" style="font-size:12px;color:var(--mut)">{REPO_TRILHA}</span></div>
 <div style="display:flex;gap:14px;margin-top:18px;flex:1">
  <div style="width:16px;flex:none;display:flex;flex-direction:column;align-items:center"><i style="width:14px;height:14px;border-radius:50%;background:var(--yel);display:block"></i><i style="flex:1;width:2px;background:var(--lin);display:block;margin-top:4px"></i></div>
  <div><div style="font-size:18px;font-weight:600;line-height:1.4">{E(msg)}</div>
   <div class="mono" style="font-size:12.5px;color:var(--mut);margin-top:8px">{quando:%d/%m/%Y} · branch main · commit mais recente</div></div></div>
 <div class="mono" style="font-size:12.5px;color:var(--azul)">ver o diário de estudos →</div></div>""", 589), 400


def img_por_mes(mes, total):
    hoje = dt.date.today().replace(day=1)
    chaves = []
    for k in range(11, -1, -1):
        a, m = divmod(hoje.year * 12 + hoje.month - 1 - k, 12)
        chaves.append(f"{a}-{m + 1:02d}")
    v = [mes[c] for c in chaves]
    mx = max(v) or 1
    top = v.index(max(v))
    cols = ""
    for i, (c, x) in enumerate(zip(chaves, v)):
        h = max(4, round(x / mx * 92)) if x else 3
        cor = "var(--yel)" if i == top and x else ("var(--azul)" if x else "var(--lin)")
        cols += f"""<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:6px">
   <div style="width:100%;height:{h}px;border-radius:4px 4px 2px 2px;background:{cor}"></div>
   <span class="mono" style="font-size:9.5px;color:{'var(--yel)' if i == top and x else 'var(--mut)'}">{MESES[int(c[5:]) - 1][0].upper()}</span></div>"""
    return G.pagina(f"""<div class="card" style="width:350px;height:247px;padding:20px 22px;display:flex;flex-direction:column">
 <div class="mono" style="font-size:12px;color:var(--azul);letter-spacing:1px;margin-bottom:8px">◆ RITMO</div>
 <div style="font-size:16px;font-weight:600">Contribuições por mês</div>
 <div class="mono" style="font-size:11.5px;color:var(--mut)">{total} nos últimos 12 meses</div>
 <div style="display:flex;gap:5px;align-items:flex-end;height:116px;margin-top:auto">{cols}</div></div>""", 350), 400


if __name__ == "__main__":
    msg, quando, mes, total = dados()
    ch = G.chrome()
    for rel, (doc, alt) in [("github/ultimo-avanco.png", img_ultimo(msg, quando)), ("github/por-mes.png", img_por_mes(mes, total))]:
        print("ok", G.render(rel, doc, alt, ch))
