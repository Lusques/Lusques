"""Gera todas as imagens do README do perfil (pasta imagens/).

Uso:  python ferramentas/gerar_imagens.py            (gera tudo)
      python ferramentas/gerar_imagens.py projetos    (só as que têm "projetos" no nome)

Para mudar um texto, edite os dados abaixo e rode de novo.
O progresso da trilha fica no repositório trilha-full-stack, não aqui.
"""
import html, pathlib, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent
IMG = RAIZ / "imagens"
E = html.escape

# ---------------------------------------------------------------- dados
NOME = "Lucas Silva"
CARGO = "Desenvolvedor full stack · base forte no front-end, aprofundando o back-end"
FRASE = "Transformo ideias em interfaces que encantam, e cuido também das APIs, bancos e servidores por trás delas."

SOBRE = [
    "Sou desenvolvedor full stack com base forte no front-end: <b>5 anos</b> construindo interfaces em <b>Angular</b>, "
    "<b>Vue.js</b>, <b>TypeScript</b> e <b>WordPress</b>. Hoje trabalho também no back-end, principalmente com <b>PHP</b> "
    "e o framework <b>Yii</b>. Cuido de performance, acessibilidade e de uma experiência que funciona bem em qualquer tela.",
    "Agora estou aprofundando o back-end: <b>Node.js</b>, <b>bancos de dados</b>, <b>arquitetura</b> e <b>nuvem</b>, "
    "revisando os fundamentos pelo caminho. Os estudos ficam registrados em público no repositório da trilha.",
]
NUMEROS = [("5", "anos de experiência com desenvolvimento"), ("3", "frameworks principais: Angular, Vue e Yii"), ("2", "lados do código: front-end e back-end")]

# (nome, cor da bolinha)
STACK_HOJE = [("Angular", "#dd0031"), ("Vue.js", "#42b883"), ("PHP", "#777bb4"), ("Yii", "#40b3d8"),
              ("TypeScript", "#3178c6"), ("JavaScript", "#f7df1e"), ("Nuxt", "#00dc82"), ("HTML", "#e34f26"),
              ("CSS / SCSS", "#cc6699"), ("Bootstrap", "#7952b3"), ("WordPress", "#21759b"), ("Git", "#f05032"), ("Figma", "#a259ff")]
STACK_ESTUDO = [("Node.js", "#5fa04e"), ("Express", "#bbbbbb"), ("PostgreSQL", "#4169e1"), ("Prisma / ORM", "#5a67d8"),
                ("Testes", "#c21325"), ("Docker", "#2496ed"), ("CI/CD", "#2088ff"), ("AWS", "#ff9900"),
                ("Redis", "#ff4438"), ("Mensageria", "#ff6600"), ("ClickHouse", "#faff69")]

# Projetos em destaque: um card por projeto (imagens/projetos/<arquivo>.png)
PROJETOS = [
    dict(arquivo="trilha-diaria", nome="Trilha diária", status="Em uso",
         url="https://github.com/Lusques/trilha-diaria-app", stack=["JavaScript", "Capacitor", "Supabase", "Android"],
         texto="App pessoal que me cobra a estudar todo dia: missões, ofensiva, cards de revisão e alertas "
               "no celular. Feito para Android, com login e dados na nuvem."),
    dict(arquivo="trilha-full-stack", nome="Trilha Full Stack", status="Em andamento",
         url="https://github.com/Lusques/trilha-full-stack", stack=["Fundamentos", "Node.js", "PostgreSQL", "AWS"],
         texto="Estudo em público: revisito os fundamentos da web para fechar lacunas e evoluo até "
               "back-end, banco de dados e nuvem. 39 semanas de aulas, anotações e projetos."),
    dict(arquivo="igaming-dashboard", nome="iGaming Dashboard", status="Teste técnico",
         url="https://github.com/Lusques/reals-bet-frontend", stack=["Angular 15", "TypeScript", "SCSS"],
         texto="Dashboard de uma plataforma de iGaming reproduzido com fidelidade visual, "
               "com dados mockados simulando o consumo de uma API."),
]

CONTATOS = [  # (arquivo, rótulo, detalhe, ícone, cor)
    ("whatsapp", "WhatsApp", "mande uma mensagem", "mdi_whatsapp", "#25d366"),
    ("email", "E-mail", "lucascarlosjobs@gmail.com", "mdi_email", "#ffd23f"),
    ("linkedin", "LinkedIn", "/in/lucascarlosdev", "mdi_linkedin", "#4d8dff"),
]

# ---------------------------------------------------------------- visual
# As imagens são desenhadas no tamanho em que o GitHub mostra (README com 846 px no computador)
# e salvas em resolução tripla. Regra: nenhum texto abaixo de 16 px.
LARG = 846          # bloco de largura inteira
MEIA = 415          # card lado a lado (49%)
BOTAO = 271         # botão de contato (32%)
MIN = 16

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap');
:root{--bg:#0b1020;--pn:#111933;--pn2:#18224a;--cob:#1640d6;--azul:#4d7cff;--yel:#ffd23f;--txt:#e8ecf8;--mut:#9aa4c7;--lin:#26315c}
*{box-sizing:border-box}
html,body{margin:0;background:transparent}
body{font-family:Poppins,system-ui,sans-serif;color:var(--txt);padding:0;font-size:16px}
.mono{font-family:'JetBrains Mono',monospace}
.card{background:var(--bg);border:2px solid var(--lin);border-radius:18px;padding:26px 28px;position:relative;overflow:hidden}
.grade{position:absolute;inset:0;background-image:linear-gradient(rgba(77,124,255,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(77,124,255,.07) 1px,transparent 1px);background-size:28px 28px;pointer-events:none}
.sec{display:flex;align-items:center;gap:12px;margin:0 0 18px}
.sec .n{font:700 16px 'JetBrains Mono';color:var(--yel);border:2px solid var(--yel);border-radius:8px;padding:1px 8px}
.sec h2{margin:0;font-size:26px;font-weight:700;letter-spacing:-.4px}
.sec .dir{margin-left:auto;color:var(--mut);font:16px 'JetBrains Mono'}
.chip{display:inline-flex;align-items:center;gap:8px;background:var(--pn);border:1.5px solid var(--lin);border-radius:999px;padding:6px 14px 6px 11px;font-size:16px;font-weight:500;margin:0 7px 9px 0}
.chip i{width:10px;height:10px;border-radius:50%;display:inline-block}
.chip.estudo{border-style:dashed;border-color:#4a5585}
.rot{font:600 16px 'JetBrains Mono';letter-spacing:.5px;margin:0 0 12px}
b{color:#fff;font-weight:600}
"""


def pagina(corpo, largura):
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head>"
            f"<body><div style='width:{largura}px'>{corpo}</div></body></html>")


def img_topo():
    term = [("$", "whoami"), ("", "lucas · 5 anos de front-end"), ("$", "stack --hoje"),
            ("", "angular vue php yii"), ("$", "estudando --agora"), ("", "fundamentos node postgres aws"), ("$", "")]
    linhas = "".join(
        f"<div><span style='color:var(--yel)'>{p}</span> <span style='color:{'#fff' if p else '#a9bbff'}'>{E(t)}</span>"
        + ("<span style='display:inline-block;width:10px;height:18px;background:var(--yel);vertical-align:-3px'></span>" if p and not t else "")
        + "</div>" for p, t in term)
    return pagina(f"""
<div class="card" style="padding:30px 30px;background:radial-gradient(120% 140% at 0% 0%,#1a3bc7 0%,#12205e 45%,#0b1020 100%);border-color:#2a3a7a;display:flex;gap:26px;align-items:center">
 <div class="grade"></div>
 <div style="flex:1;position:relative">
  <div class="mono" style="color:var(--yel);font-size:16px;font-weight:600">// full stack · front-end de coração</div>
  <div style="font-size:54px;font-weight:800;line-height:1.02;margin:10px 0 12px;letter-spacing:-1.5px">{E(NOME)}</div>
  <div style="font-size:18px;font-weight:600;color:#d3dcff;line-height:1.4">{re.sub(r'(\S+-\S+)', r"<span style='white-space:nowrap'>\1</span>", E(CARGO))}</div>
  <div style="font-size:16px;color:#b8c2e6;margin-top:10px;line-height:1.55">{E(FRASE)}</div>
 </div>
 <div class="mono" style="position:relative;width:330px;flex:none;background:rgba(5,8,20,.85);border:1.5px solid #34459a;border-radius:14px;box-shadow:7px 7px 0 var(--cob);margin-right:6px">
  <div style="padding:10px 14px;border-bottom:1.5px solid #26315c;display:flex;gap:7px">
   <i style="width:11px;height:11px;border-radius:50%;background:#ff5f57"></i><i style="width:11px;height:11px;border-radius:50%;background:#febc2e"></i><i style="width:11px;height:11px;border-radius:50%;background:#28c840"></i></div>
  <div style="padding:12px 16px 14px;font-size:16px;line-height:1.7">{linhas}</div>
 </div>
</div>""", LARG), 600


def img_sobre():
    par = "".join(f"<p style='margin:0 0 12px;font-size:17px;line-height:1.65;color:#d3d9f0'>{p}</p>" for p in SOBRE)
    nums = "".join(f"""<div style="flex:1;background:var(--pn);border:1.5px solid var(--lin);border-radius:14px;padding:14px 16px">
   <div style="font-size:40px;font-weight:800;color:var(--yel);line-height:1">{n}</div>
   <div style="font-size:16px;color:var(--mut);margin-top:6px;line-height:1.35">{E(t)}</div></div>""" for n, t in NUMEROS)
    return pagina(f"""<div class="card"><div class="sec"><span class="n">01</span><h2>Sobre mim</h2></div>
 {par}<div style="display:flex;gap:12px;margin-top:18px">{nums}</div></div>""", LARG), 900


def img_stack():
    hoje = "".join(f"<span class='chip'><i style='background:{c}'></i>{E(n)}</span>" for n, c in STACK_HOJE)
    est = "".join(f"<span class='chip estudo'><i style='background:{c}'></i>{E(n)}</span>" for n, c in STACK_ESTUDO)
    return pagina(f"""<div class="card"><div class="sec"><span class="n">02</span><h2>Ferramentas</h2></div>
 <div style="display:flex;gap:22px">
  <div style="flex:1"><div class="rot" style="color:var(--azul)">● NO DIA A DIA</div>{hoje}</div>
  <div style="width:2px;background:var(--lin)"></div>
  <div style="flex:1"><div class="rot" style="color:var(--yel)">◌ ESTUDANDO AGORA</div>{est}</div>
 </div></div>""", LARG), 900


def img_titulo_projetos():
    return pagina("""<div class="card" style="padding:18px 28px"><div class="sec" style="margin:0"><span class="n">03</span><h2>Projetos em destaque</h2>
 <span class="dir">clique no card</span></div></div>""", LARG), 300


COR_STATUS = {"Em andamento": ("#1640d6", "#fff"), "Concluído": ("#1f9d55", "#fff"),
              "Teste técnico": ("#ffd23f", "#15161c"), "Em uso": ("#1f9d55", "#fff"), "Estudo": ("#2a3566", "#dfe5ff")}


def img_projeto(p):
    fundo, cor = COR_STATUS.get(p["status"], ("#2a3566", "#fff"))
    chips = "".join(f"<span class='chip' style='padding:4px 12px;margin:0 6px 7px 0'>{E(s)}</span>" for s in p["stack"])
    return pagina(f"""<div class="card" style="height:360px;padding:22px 22px">
 <div style="display:flex;align-items:center;justify-content:space-between">
  <span style="background:{fundo};color:{cor};font-size:16px;font-weight:600;border-radius:999px;padding:3px 13px">{E(p['status'])}</span>
  <span style="font-size:16px;color:var(--azul);font-weight:500">ver projeto →</span></div>
 <div style="font-size:24px;font-weight:700;margin:14px 0 8px;letter-spacing:-.4px">{E(p['nome'])}</div>
 <div style="font-size:16px;line-height:1.55;color:#ccd3ec">{E(p['texto'])}</div>
 <div style="position:absolute;left:22px;right:16px;bottom:14px">{chips}</div>
</div>""", MEIA), 500


def img_reservado():
    return pagina("""<div class="card" style="height:360px;padding:22px;border:2px dashed #3a4780;background:rgba(11,16,32,.92);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">
 <div class="grade"></div>
 <div style="width:74px;height:74px;border-radius:50%;border:2.5px dashed var(--yel);display:flex;align-items:center;justify-content:center;color:var(--yel);font:400 46px Poppins;line-height:1;position:relative">+</div>
 <div class="mono" style="color:var(--yel);font-size:16px;font-weight:600;margin-top:18px;position:relative">// espaço reservado</div>
 <div style="font-size:24px;font-weight:700;margin:8px 0 8px;letter-spacing:-.4px;position:relative">Próximo destaque</div>
 <div style="font-size:16px;line-height:1.55;color:var(--mut);max-width:300px;position:relative">Guardado para o próximo projeto que merecer aparecer aqui.</div>
</div>""", MEIA), 500


def img_titulo_github():
    return pagina("""<div class="card" style="padding:18px 28px"><div class="sec" style="margin:0"><span class="n">04</span><h2>No GitHub</h2>
 <span class="dir">atualiza sozinho todo dia</span></div></div>""", LARG), 300


def img_contato():
    return pagina("""<div class="card" style="text-align:center;padding:30px;background:radial-gradient(100% 160% at 50% 0%,#18307f 0%,#0b1020 70%)">
 <div class="grade"></div>
 <div class="mono" style="color:var(--yel);font-size:16px;font-weight:600;position:relative">// sempre aberto a uma boa conversa</div>
 <div style="font-size:42px;font-weight:800;letter-spacing:-1px;margin-top:6px;position:relative">Vamos conversar?</div>
 <div style="font-size:17px;color:#c3cced;margin-top:6px;position:relative">Projetos, oportunidades ou só trocar uma ideia sobre front-end e back-end.</div>
</div>""", LARG), 400


def img_botao(rotulo, detalhe, icone, cor):
    svg = (RAIZ / "imagens" / "icones" / f"{icone}.svg").read_text(encoding="utf-8")
    svg = re.sub(r'fill="[^"]*"', 'fill="#0b1020"', svg)
    svg = re.sub(r'<svg ', '<svg style="width:26px;height:26px" ', svg, count=1)
    return pagina(f"""<div class="card" style="display:flex;align-items:center;gap:14px;padding:13px 16px;border-radius:16px">
 <div style="width:46px;height:46px;border-radius:12px;background:{cor};display:flex;align-items:center;justify-content:center;flex:none">{svg}</div>
 <div style="flex:1;font-size:19px;font-weight:700">{E(rotulo)}</div>
 <div style="font-size:20px;color:{cor};font-weight:700">→</div>
</div>""", BOTAO), 200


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
                        f"--user-data-dir={tmp}", "--force-device-scale-factor=3", "--virtual-time-budget=6000",
                        f"--window-size=900,{altura}", f"--screenshot={destino}", h.as_uri()], check=True, capture_output=True)
    im = Image.open(destino).convert("RGBA")
    caixa = im.getchannel("A").getbbox()
    if caixa:
        im = im.crop(caixa)  # corta a sobra transparente nos quatro lados
    im.quantize(colors=128, method=Image.Quantize.FASTOCTREE).save(destino, optimize=True)
    return rel


def todas():
    lista = [("topo.png", *img_topo()), ("sobre.png", *img_sobre()), ("ferramentas.png", *img_stack()),
             ("projetos.png", *img_titulo_projetos()), ("github.png", *img_titulo_github()), ("contato.png", *img_contato())]
    lista += [(f"projetos/{p['arquivo']}.png", *img_projeto(p)) for p in PROJETOS]
    lista.append(("projetos/reservado.png", *img_reservado()))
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
