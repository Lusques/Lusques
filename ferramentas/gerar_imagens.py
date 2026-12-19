"""Gera todas as imagens do README do perfil (pasta imagens/).

Uso:  python ferramentas/gerar_imagens.py            (gera tudo)
      python ferramentas/gerar_imagens.py agora       (só as que têm "agora" no nome)

Para mudar um texto, edite os dados abaixo e rode de novo.
Para avançar na trilha, NÃO precisa rodar nada: troque o número em
imagens/agora/semana-NN.png no README.md.
"""
import html, pathlib, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent
IMG = RAIZ / "imagens"
E = html.escape

# ---------------------------------------------------------------- dados
NOME = "Lucas Silva"
CARGO = "Desenvolvedor front-end pleno · reforçando a base rumo ao full stack"
FRASE = "Transformo ideias em interfaces que encantam. Agora também nas APIs, bancos e servidores por trás delas."

SOBRE = [
    "Sou desenvolvedor front-end pleno, com <b>5 anos</b> construindo interfaces em <b>Angular</b>, <b>Vue.js</b>, "
    "<b>TypeScript</b> e <b>WordPress</b>. Atualmente trabalho principalmente com <b>PHP</b> e o framework <b>Yii</b>. "
    "Cuido de performance, acessibilidade e de uma experiência que funciona bem em qualquer tela.",
    "Hoje estou num processo de evolução: comecei uma trilha de estudos para <b>revisar os fundamentos</b> "
    "(como a web funciona, HTTP, redes), <b>fechar as lacunas</b> que a prática deixou e avançar para "
    "<b>back-end</b>, <b>bancos de dados</b>, <b>arquitetura</b> e <b>nuvem</b>. Registro cada passo em público.",
]
NUMEROS = [("5", "anos de front-end"), ("3", "frameworks principais: Angular, Vue e Yii"), ("39", "semanas de estudo para fechar lacunas e evoluir")]

# (nome, cor da bolinha)
STACK_HOJE = [("Angular", "#dd0031"), ("Vue.js", "#42b883"), ("PHP", "#777bb4"), ("Yii", "#40b3d8"),
              ("TypeScript", "#3178c6"), ("JavaScript", "#f7df1e"), ("Nuxt", "#00dc82"), ("HTML", "#e34f26"),
              ("CSS / SCSS", "#cc6699"), ("Bootstrap", "#7952b3"), ("WordPress", "#21759b"), ("Git", "#f05032"), ("Figma", "#a259ff")]
STACK_ESTUDO = [("Node.js", "#5fa04e"), ("Express", "#bbbbbb"), ("PostgreSQL", "#4169e1"), ("Prisma / ORM", "#5a67d8"),
                ("Testes", "#c21325"), ("Docker", "#2496ed"), ("CI/CD", "#2088ff"), ("AWS", "#ff9900"),
                ("Redis", "#ff4438"), ("Mensageria", "#ff6600"), ("ClickHouse", "#faff69")]

# Projetos em destaque: um card por projeto (imagens/projetos/<arquivo>.png)
PROJETOS = [
    dict(arquivo="trilha-full-stack", nome="Trilha Full Stack", status="Em andamento",
         url="https://github.com/Lusques/trilha-full-stack", stack=["Fundamentos", "Node.js", "PostgreSQL", "AWS"],
         texto="Estudo em público: revisito os fundamentos da web para fechar lacunas e evoluo até "
               "back-end, banco de dados e nuvem. 39 semanas de aulas, anotações e projetos."),
    dict(arquivo="igaming-dashboard", nome="iGaming Dashboard", status="Teste técnico",
         url="https://github.com/Lusques/reals-bet-frontend", stack=["Angular 15", "TypeScript", "SCSS"],
         texto="Dashboard de uma plataforma de iGaming reproduzido com fidelidade visual, "
               "com dados mockados simulando o consumo de uma API."),
]

# Trilha (mesmas fases do repositório trilha-full-stack): (título, nº de semanas)
FASES = [("Como a web e o computador funcionam", 4), ("JavaScript fora do navegador", 3), ("Banco de dados", 5),
         ("Back-end com Node", 5), ("Testes e segurança", 4), ("Arquitetura", 5),
         ("Infraestrutura, DevOps e nuvem", 6), ("Sistemas distribuídos e resiliência", 3), ("Juntar tudo", 4)]
TOTAL = sum(n for _, n in FASES)

CONTATOS = [  # (arquivo, rótulo, detalhe, ícone, cor)
    ("whatsapp", "WhatsApp", "mande uma mensagem", "mdi_whatsapp", "#25d366"),
    ("email", "E-mail", "lucascarlosjobs@gmail.com", "mdi_email", "#ffd23f"),
    ("linkedin", "LinkedIn", "/in/lucascarlosdev", "mdi_linkedin", "#4d8dff"),
]

# ---------------------------------------------------------------- visual
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap');
:root{--bg:#0b1020;--pn:#111933;--pn2:#18224a;--cob:#1640d6;--azul:#4d7cff;--yel:#ffd23f;--txt:#e8ecf8;--mut:#8f99bd;--lin:#26315c}
*{box-sizing:border-box}
html,body{margin:0;background:transparent}
body{font-family:Poppins,system-ui,sans-serif;color:var(--txt);padding:0}
.mono{font-family:'JetBrains Mono',monospace}
.card{background:var(--bg);border:2px solid var(--lin);border-radius:22px;padding:34px 40px;position:relative;overflow:hidden}
.grade{position:absolute;inset:0;background-image:linear-gradient(rgba(77,124,255,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(77,124,255,.07) 1px,transparent 1px);background-size:32px 32px;pointer-events:none}
.sec{display:flex;align-items:center;gap:14px;margin:0 0 20px}
.sec .n{font:700 15px 'JetBrains Mono';color:var(--yel);border:2px solid var(--yel);border-radius:8px;padding:2px 9px}
.sec h2{margin:0;font-size:30px;font-weight:700;letter-spacing:-.5px}
.chip{display:inline-flex;align-items:center;gap:9px;background:var(--pn);border:1.5px solid var(--lin);border-radius:999px;padding:8px 16px 8px 13px;font-size:16px;font-weight:500;margin:0 8px 10px 0}
.chip i{width:11px;height:11px;border-radius:50%;display:inline-block}
.chip.estudo{border-style:dashed;border-color:#4a5585}
"""


def pagina(corpo, largura):
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head>"
            f"<body><div style='width:{largura}px'>{corpo}</div></body></html>")


def img_topo():
    term = [("$", "whoami"), ("", "lucas · 5 anos de front-end"), ("$", "stack --hoje"),
            ("", "angular  vue  php  yii"), ("$", "estudando --agora"), ("", "fundamentos  node  postgres  aws"), ("$", "")]
    linhas = "".join(
        f"<div><span style='color:var(--yel)'>{p}</span> <span style='color:{'#fff' if p else '#9fb4ff'}'>{E(t)}</span>"
        + ("<span style='display:inline-block;width:10px;height:18px;background:var(--yel);vertical-align:-3px'></span>" if p and not t else "")
        + "</div>" for p, t in term)
    return pagina(f"""
<div class="card" style="padding:0;height:330px;background:radial-gradient(120% 140% at 0% 0%,#1a3bc7 0%,#12205e 45%,#0b1020 100%);border-color:#2a3a7a">
 <div class="grade"></div>
 <div style="position:absolute;left:46px;top:46px;width:560px">
  <div class="mono" style="color:var(--yel);font-size:15px;font-weight:600;letter-spacing:.5px">// front-end pleno → full stack</div>
  <div style="font-size:72px;font-weight:800;line-height:1.02;margin:14px 0 12px;letter-spacing:-2px">{E(NOME)}</div>
  <div style="font-size:18px;font-weight:600;color:#c9d3ff">{E(CARGO)}</div>
  <div style="font-size:16px;color:#aab5dc;margin-top:12px;line-height:1.5">{E(FRASE)}</div>
 </div>
 <div class="mono" style="position:absolute;right:42px;top:44px;width:430px;background:rgba(5,8,20,.82);border:1.5px solid #34459a;border-radius:14px;box-shadow:8px 8px 0 var(--cob)">
  <div style="padding:10px 14px;border-bottom:1.5px solid #26315c;display:flex;gap:7px">
   <i style="width:11px;height:11px;border-radius:50%;background:#ff5f57"></i><i style="width:11px;height:11px;border-radius:50%;background:#febc2e"></i><i style="width:11px;height:11px;border-radius:50%;background:#28c840"></i></div>
  <div style="padding:14px 18px 16px;font-size:15px;line-height:1.75">{linhas}</div>
 </div>
</div>""", 1200), 400


def img_sobre():
    par = "".join(f"<p style='margin:0 0 12px;font-size:17px;line-height:1.65;color:#cfd6ee'>{p}</p>" for p in SOBRE)
    nums = "".join(f"""<div style="flex:1;background:var(--pn);border:1.5px solid var(--lin);border-radius:16px;padding:18px 20px">
   <div style="font-size:46px;font-weight:800;color:var(--yel);line-height:1">{n}</div>
   <div style="font-size:14px;color:var(--mut);margin-top:8px;line-height:1.35">{E(t)}</div></div>""" for n, t in NUMEROS)
    return pagina(f"""<div class="card"><div class="sec"><span class="n">01</span><h2>Sobre mim</h2></div>
 <style>b{{color:#fff;font-weight:600}}</style>{par}
 <div style="display:flex;gap:16px;margin-top:22px">{nums}</div></div>""", 1200), 600


def img_stack():
    hoje = "".join(f"<span class='chip'><i style='background:{c}'></i>{E(n)}</span>" for n, c in STACK_HOJE)
    est = "".join(f"<span class='chip estudo'><i style='background:{c}'></i>{E(n)}</span>" for n, c in STACK_ESTUDO)
    rot = "font:600 13px 'JetBrains Mono';letter-spacing:1px;text-transform:uppercase;margin:0 0 14px"
    return pagina(f"""<div class="card"><div class="sec"><span class="n">02</span><h2>Ferramentas</h2></div>
 <div style="display:flex;gap:30px">
  <div style="flex:1.15"><div style="{rot};color:var(--azul)">● No dia a dia</div>{hoje}</div>
  <div style="width:2px;background:var(--lin)"></div>
  <div style="flex:1"><div style="{rot};color:var(--yel)">◌ Estudando agora</div>{est}</div>
 </div></div>""", 1200), 600


def fase_atual(n):
    """Fase da semana que está sendo feita (n = semanas entregues)."""
    acum = 0
    for i, (_, q) in enumerate(FASES):
        if n < acum + q:
            return i
        acum += q
    return len(FASES) - 1


def img_agora(n):
    """Linha do tempo vertical: a linha desce pintando até a fase atual; cada fase com os bloquinhos das semanas."""
    pct = round(n * 100 / TOTAL)
    fa = fase_atual(n)
    fim = n >= TOTAL
    acum = sum(q for _, q in FASES[:fa])
    frac = 1 if fim else (n - acum) / FASES[fa][1]

    def semana(s):  # s começa em 1
        if s <= n:
            return "background:var(--yel);border-color:var(--yel)"
        if s == n + 1:
            return "border-color:var(--yel);box-shadow:0 0 0 3px rgba(255,210,63,.22)"
        return "background:var(--pn);border-color:var(--lin)"

    linhas, s = "", 0
    for i, (t, q) in enumerate(FASES):
        feita, atual = (i < fa or fim), (i == fa and not fim)
        if feita:
            st, rot = "background:var(--yel);border-color:var(--yel);color:#0b1020", "✓"
            stat, cor = "<span style='color:#3ddc97'>concluída</span>", "#fff"
        elif atual:
            st, rot = "background:var(--bg);border-color:var(--yel);color:var(--yel);box-shadow:0 0 0 5px rgba(255,210,63,.18)", str(i)
            stat, cor = "<span style='color:var(--yel)'>estudando</span>", "var(--yel)"
        else:
            st, rot = "background:var(--pn);border-color:var(--lin);color:var(--mut)", str(i)
            stat, cor = "<span style='color:#4a5585'>na fila</span>", "var(--mut)"
        cheio = 100 if feita else (frac * 100 if atual else 0)
        trecho = "" if i == len(FASES) - 1 else f"""<div style="position:absolute;left:17px;top:36px;bottom:-10px;width:4px;background:var(--lin);border-radius:2px">
      <div style="height:{cheio}%;background:linear-gradient(180deg,#ffd23f,#ffe27a);border-radius:2px"></div></div>"""
        blocos = ""
        for _ in range(q):
            s += 1
            blocos += f"<i style='display:block;width:16px;height:16px;border-radius:4px;border:2px solid;{semana(s)}'></i>"
        linhas += f"""<div style="display:flex;align-items:center;gap:16px;position:relative;padding:5px 0">
   <div style="width:38px;flex:none;position:relative;align-self:stretch;display:flex;align-items:center">{trecho}
    <div style="width:38px;height:38px;border-radius:50%;border:2.5px solid;display:flex;align-items:center;justify-content:center;font:700 14px 'JetBrains Mono';position:relative;z-index:1;{st}">{rot}</div></div>
   <div style="flex:1"><div style="font-size:16px;color:{cor};font-weight:{700 if atual else 500}">{E(t)}</div>
    <div class="mono" style="font-size:11.5px;color:var(--mut);margin-top:2px">fase {i} · {q} semanas</div></div>
   <div style="width:170px;display:flex;gap:4px">{blocos}</div><span class="mono" style="width:90px;text-align:right;font-size:12.5px">{stat}</span></div>"""
    if fim:
        resumo = "<b style='color:var(--yel)'>Trilha concluída!</b> Base reforçada: agora sou full stack."
    else:
        resumo = f"{n} de {TOTAL} semanas entregues · agora na fase {fa}: <b style='color:#fff'>{E(FASES[fa][0])}</b>"
    return pagina(f"""<div class="card"><div class="sec"><span class="n">03</span><h2>Agora</h2>
  <span class="mono" style="margin-left:auto;color:var(--mut);font-size:14px">github.com/Lusques/trilha-full-stack →</span></div>
 <div style="display:flex;align-items:center;gap:22px;margin-bottom:22px">
  <div style="font-size:64px;font-weight:800;color:var(--yel);letter-spacing:-2px;line-height:1">{pct}%</div>
  <div><div style="font-size:20px;font-weight:700">Reforçando a base, rumo ao full stack</div>
  <div style="font-size:15px;color:#cfd6ee;margin-top:3px">{resumo}</div></div></div>
 <div>{linhas}</div></div>""", 1200), 1000


def img_titulo_projetos():
    return pagina("""<div class="card" style="padding:24px 40px"><div class="sec" style="margin:0"><span class="n">04</span><h2>Projetos em destaque</h2>
 <span class="mono" style="margin-left:auto;color:var(--mut);font-size:14px">clique no card para abrir</span></div></div>""", 1200), 300


COR_STATUS = {"Em andamento": ("#1640d6", "#fff"), "Concluído": ("#1f9d55", "#fff"),
              "Teste técnico": ("#ffd23f", "#15161c"), "Estudo": ("#2a3566", "#dfe5ff")}


def img_projeto(p):
    fundo, cor = COR_STATUS.get(p["status"], ("#2a3566", "#fff"))
    chips = "".join(f"<span class='chip' style='font-size:13.5px;padding:5px 12px;margin:0 6px 6px 0'>{E(s)}</span>" for s in p["stack"])
    return pagina(f"""<div class="card" style="height:330px;padding:28px 30px">
 <div style="display:flex;align-items:center;justify-content:space-between">
  <span style="background:{fundo};color:{cor};font-size:14px;font-weight:600;border-radius:999px;padding:5px 14px">{E(p['status'])}</span>
  <span class="mono" style="font-size:13px;color:var(--azul)">ver projeto →</span></div>
 <div style="font-size:28px;font-weight:700;margin:18px 0 10px;letter-spacing:-.5px">{E(p['nome'])}</div>
 <div style="font-size:15.5px;line-height:1.6;color:#c3cbe6">{E(p['texto'])}</div>
 <div style="position:absolute;left:30px;right:30px;bottom:20px">{chips}</div>
</div>""", 580), 400


def img_titulo_github():
    return pagina("""<div class="card" style="padding:24px 40px"><div class="sec" style="margin:0"><span class="n">05</span><h2>No GitHub</h2>
 <span class="mono" style="margin-left:auto;color:var(--mut);font-size:14px">atualiza sozinho todo dia</span></div></div>""", 1200), 300


def img_contato():
    return pagina("""<div class="card" style="text-align:center;padding:40px;background:radial-gradient(100% 160% at 50% 0%,#18307f 0%,#0b1020 70%)">
 <div class="grade"></div>
 <div class="mono" style="color:var(--yel);font-size:15px;font-weight:600;position:relative">// sempre aberto a uma boa conversa</div>
 <div style="font-size:52px;font-weight:800;letter-spacing:-1.5px;margin-top:8px;position:relative">Vamos conversar?</div>
 <div style="font-size:17px;color:#b9c3e6;margin-top:6px;position:relative">Projetos, oportunidades ou só trocar uma ideia sobre front-end e back-end.</div>
</div>""", 1200), 400


def img_botao(rotulo, detalhe, icone, cor):
    svg = (RAIZ / "imagens" / "icones" / f"{icone}.svg").read_text(encoding="utf-8")
    svg = re.sub(r'fill="[^"]*"', 'fill="#0b1020"', svg)
    svg = re.sub(r'<svg ', '<svg style="width:30px;height:30px" ', svg, count=1)
    return pagina(f"""<div class="card" style="display:flex;align-items:center;gap:16px;padding:16px 20px;border-radius:18px">
 <div style="width:54px;height:54px;border-radius:14px;background:{cor};display:flex;align-items:center;justify-content:center;flex:none">{svg}</div>
 <div style="flex:1;min-width:0"><div style="font-size:20px;font-weight:700">{E(rotulo)}</div>
  <div class="mono" style="font-size:13px;color:var(--mut);white-space:nowrap">{E(detalhe)}</div></div>
 <div style="font-size:22px;color:{cor};font-weight:700">→</div>
</div>""", 380), 200


# ---------------------------------------------------------------- render
def chrome():
    for c in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", "google-chrome", "chromium"]:
        if pathlib.Path(c).exists() or shutil.which(c):
            return c
    sys.exit("Chrome não encontrado.")


def render(rel, doc, altura, ch):
    destino = IMG / rel
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        h = pathlib.Path(tmp) / "p.html"
        h.write_text(doc, encoding="utf-8")
        subprocess.run([ch, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        *(["--no-sandbox"] if sys.platform.startswith("linux") else []),
                        f"--user-data-dir={tmp}", "--force-device-scale-factor=2", "--virtual-time-budget=6000",
                        f"--window-size=1240,{altura}", f"--screenshot={destino}", h.as_uri()], check=True, capture_output=True)
    im = Image.open(destino).convert("RGBA")
    caixa = im.getchannel("A").getbbox()
    if caixa:
        im = im.crop(caixa)  # corta a sobra transparente nos quatro lados
    im.quantize(colors=128, method=Image.Quantize.FASTOCTREE).save(destino, optimize=True)
    return rel


def todas():
    lista = [("topo.png", *img_topo()), ("sobre.png", *img_sobre()), ("ferramentas.png", *img_stack()),
             ("projetos.png", *img_titulo_projetos()), ("github.png", *img_titulo_github()), ("contato.png", *img_contato())]
    lista += [(f"agora/semana-{n:02d}.png", *img_agora(n)) for n in range(TOTAL + 1)]
    lista += [(f"projetos/{p['arquivo']}.png", *img_projeto(p)) for p in PROJETOS]
    lista += [(f"contato/{a}.png", *img_botao(r, d, i, c)) for a, r, d, i, c in CONTATOS]
    return lista


if __name__ == "__main__":
    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    ch = chrome()
    lista = [x for x in todas() if filtro in x[0]]
    with ThreadPoolExecutor(6) as ex:
        for rel in ex.map(lambda x: render(x[0], x[1], x[2], ch), lista):
            print("ok", rel)
    print(len(lista), "imagens")
