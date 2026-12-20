"""Gera todas as imagens do README do perfil (pasta imagens/).

Uso:  python ferramentas/gerar_imagens.py            (gera tudo)
      python ferramentas/gerar_imagens.py agora       (só as que têm "agora" no nome)

Para mudar um texto, edite os dados abaixo e rode de novo.
Para avançar na trilha, NÃO precisa rodar nada: troque o número em
imagens/agora/semana-NN.svg no README.md (versão animada; o .png parado continua sendo gerado).
"""
import html, pathlib, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent
IMG = RAIZ / "imagens"
E = html.escape

# ---------------------------------------------------------------- dados
NOME = "Lucas Silva"
CARGO = "Desenvolvedor full stack pleno · base forte no front-end, aprofundando o back-end"
FRASE = "Transformo ideias em interfaces que encantam."

SOBRE = [
    "Sou desenvolvedor full stack pleno, com <b>5 anos</b> de experiência. Domino o front-end com <b>Angular</b>, "
    "<b>Vue.js</b>, <b>TypeScript</b> e <b>WordPress</b>, e no trabalho atual atuo também no back-end com <b>PHP</b> "
    "e o framework <b>Yii</b>. Cuido de performance, acessibilidade e de uma experiência que funciona bem em qualquer tela.",
    "Agora estou me aprofundando no back-end: fechando lacunas que a prática deixou e fortalecendo a base em <b>Node.js</b>, "
    "<b>bancos de dados</b>, <b>arquitetura</b> e <b>nuvem</b>. Os estudos ficam registrados em público no repositório da trilha.",
]
NUMEROS = [("5", "anos de experiência com desenvolvimento"), ("3", "frameworks principais: Angular, Vue e Yii"), ("39", "semanas para revisar\na base e aprofundar o\nback-end")]

# (nome, cor da bolinha)
STACK_HOJE = [("Angular", "#dd0031"), ("Vue.js", "#42b883"), ("PHP", "#777bb4"), ("Yii", "#40b3d8"),
              ("TypeScript", "#3178c6"), ("JavaScript", "#f7df1e"), ("Nuxt", "#00dc82"), ("HTML", "#e34f26"),
              ("CSS / SCSS", "#cc6699"), ("Bootstrap", "#7952b3"), ("WordPress", "#21759b"), ("Git", "#f05032"), ("Figma", "#a259ff")]
STACK_ESTUDO = [("Node.js", "#5fa04e"), ("Express", "#bbbbbb"), ("PostgreSQL", "#4169e1"), ("Prisma / ORM", "#5a67d8"),
                ("Testes", "#c21325"), ("Docker", "#2496ed"), ("CI/CD", "#2088ff"), ("AWS", "#ff9900"),
                ("Redis", "#ff4438"), ("Mensageria", "#ff6600"), ("ClickHouse", "#faff69")]

# Projetos em destaque: um card por projeto (imagens/projetos/<arquivo>.png)
PROJETOS = [
    dict(arquivo="trilha-diaria", nome="Trilha diária", status="App Android",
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


TERMINAL = [("whoami", "lucas · full stack pleno"), ("stack --hoje", "angular vue php yii"),
            ("estudando --agora", "fundamentos node postgres aws")]


def img_topo(modo="normal"):
    """modo: normal (PNG parado), base (terminal vazio), texto (só as letras do terminal), medir (posições em JSON)."""
    ln = ""
    for cmd, out in TERMINAL:
        ln += (f"<div class='ln'><span class='p' style='color:var(--yel)'>$</span> <span class='c' style='color:#fff'>{E(cmd)}</span></div>"
               f"<div class='ln'><span class='o' style='color:#a9bbff'>{E(out)}</span></div>")
    if modo == "normal":
        ln += ("<div class='ln'><span class='p' style='color:var(--yel)'>$</span> <span style='display:inline-block;width:10px;"
               "height:18px;background:var(--yel);vertical-align:-3px'></span></div>")
    else:
        ln += "<div class='ln'><span class='p' style='color:var(--yel)'>$</span> <span class='c' style='color:#fff'>clear</span></div>"
    extra = {"base": ".ln{visibility:hidden}",
             "texto": ".card,.card *{visibility:hidden}.ln,.ln *{visibility:visible}"}.get(modo, "")
    script = ""
    if modo == "medir":
        script = """<pre id="saida"></pre><script>document.fonts.ready.then(()=>{const c=document.querySelector('.card').getBoundingClientRect();
const r=e=>{const b=e.getBoundingClientRect();return [b.left-c.left,b.top-c.top,b.width,b.height]};
document.getElementById('saida').textContent='@@'+JSON.stringify({card:[c.width,c.height],
p:[...document.querySelectorAll('.p')].map(r),c:[...document.querySelectorAll('.c')].map(r),o:[...document.querySelectorAll('.o')].map(r)})+'@@'})</script>"""
    return pagina(f"""<style>{extra}</style>
<div class="card" style="padding:30px 30px;background:radial-gradient(120% 140% at 0% 0%,#1a3bc7 0%,#12205e 45%,#0b1020 100%);border-color:#2a3a7a;display:flex;gap:26px;align-items:center">
 <div class="grade"></div>
 <div style="flex:1;position:relative">
  <div class="mono" style="color:var(--yel);font-size:16px;font-weight:600">// 5 anos construindo para a web</div>
  <div style="font-size:54px;font-weight:800;line-height:1.02;margin:10px 0 12px;letter-spacing:-1.5px">{E(NOME)}</div>
  <div style="font-size:18px;font-weight:600;color:#d3dcff;line-height:1.4">{re.sub(r'(\S+-\S+)', r"<span style='white-space:nowrap'>\1</span>", E(CARGO))}</div>
  <div style="font-size:16px;color:#b8c2e6;margin-top:10px;line-height:1.55">{E(FRASE)}</div>
 </div>
 <div class="mono" style="position:relative;width:330px;flex:none;background:rgba(5,8,20,.85);border:1.5px solid #34459a;border-radius:14px;box-shadow:7px 7px 0 var(--cob);margin-right:6px">
  <div style="padding:10px 14px;border-bottom:1.5px solid #26315c;display:flex;gap:7px">
   <i style="width:11px;height:11px;border-radius:50%;background:#ff5f57"></i><i style="width:11px;height:11px;border-radius:50%;background:#febc2e"></i><i style="width:11px;height:11px;border-radius:50%;background:#28c840"></i></div>
  <div style="padding:12px 16px 14px;font-size:16px;line-height:1.7">{ln}</div>
 </div>
</div>{script}""", LARG), 600


def topo_animado(ch):
    """imagens/topo.svg: o topo com o terminal digitando. Fundo e letras são imagens (3x) dentro do SVG;
    cada comando é revelado letra por letra; no fim digita "clear", limpa e recomeça."""
    import base64, io, json
    with tempfile.TemporaryDirectory() as tmp:
        h = pathlib.Path(tmp) / "m.html"
        h.write_text(img_topo("medir")[0], encoding="utf-8")
        dom = subprocess.run([ch, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}", "--virtual-time-budget=6000",
                              "--window-size=900,600", "--dump-dom", h.as_uri()], capture_output=True, text=True, encoding="utf-8").stdout
    m = json.loads(html.unescape(dom.split("@@")[1]))
    W, H = m["card"]

    def foto(modo):
        with tempfile.TemporaryDirectory() as tmp:
            h = pathlib.Path(tmp) / "p.html"
            png = pathlib.Path(tmp) / "p.png"
            h.write_text(img_topo(modo)[0], encoding="utf-8")
            subprocess.run([ch, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                            *(["--no-sandbox"] if sys.platform.startswith("linux") else []),
                            f"--user-data-dir={tmp}", "--force-device-scale-factor=3", "--virtual-time-budget=6000",
                            "--window-size=900,600", f"--screenshot={png}", h.as_uri()], check=True, capture_output=True)
            im = Image.open(png).convert("RGBA").crop((0, 0, round(W * 3), round(H * 3)))
        buf = io.BytesIO()
        im.quantize(colors=128 if modo == "base" else 64, method=Image.Quantize.FASTOCTREE).save(buf, "PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode()

    fundo, letras = foto("base"), foto("texto")
    VEL = 0.07
    cw = m["c"][0][2] / len(TERMINAL[0][0])          # largura de um caractere (fonte monoespaçada)
    t, ev = 0.6, []
    for cmd, _ in TERMINAL:
        ini = t; t += len(cmd) * VEL + 0.35
        ev.append((ini, t)); t += 0.55
    final = ev[-1][1]
    clear_ini = final + 2.2
    clear_fim = clear_ini + 5 * VEL + 0.35
    T = clear_fim + 0.7
    k = lambda x: f"{x / T:.4f}"
    anim = lambda attr, kts, vals: (f'<animate attributeName="{attr}" dur="{T:.2f}s" repeatCount="indefinite" calcMode="discrete" '
                                    f'keyTimes="{";".join(kts)}" values="{";".join(vals)}"/>')
    def aparece(de, ate=clear_fim): return anim("opacity", ["0", k(de), k(ate)], ["0", "1", "0"])

    partes, n = [], 0
    def caixa(r, extra=""):
        nonlocal n
        n += 1
        x, y, w, hh = r
        partes.append(f'<clipPath id="k{n}"><rect x="{x - 2:.1f}" y="{y:.1f}" width="{w + 4:.1f}" height="{hh:.1f}">{extra}</rect></clipPath>')
        return f"k{n}"
    def digita(r, texto, ini):
        x, y, w, hh = r
        vals, kts = ["0"], ["0"]
        for i in range(1, len(texto) + 1):
            vals.append(f"{i * cw + 2:.1f}"); kts.append(k(ini + (i - 1) * VEL))
        vals.append("0"); kts.append(k(clear_fim))
        global_id = caixa((x, y, -4, hh), anim("width", kts, vals))
        partes.append(f'<use href="#tx" clip-path="url(#{global_id})"/>')

    for i, (cmd, _) in enumerate(TERMINAL):
        idp = caixa(m["p"][i])
        partes.append(f'<use href="#tx" clip-path="url(#{idp})"/>' if i == 0 else
                      f'<g opacity="0">{aparece(ev[i - 1][1])}<use href="#tx" clip-path="url(#{idp})"/></g>')
        digita(m["c"][i], cmd, ev[i][0])
        ido = caixa(m["o"][i])
        partes.append(f'<g opacity="0">{aparece(ev[i][1])}<use href="#tx" clip-path="url(#{ido})"/></g>')
    idp = caixa(m["p"][-1])
    partes.append(f'<g opacity="0">{aparece(final)}<use href="#tx" clip-path="url(#{idp})"/></g>')
    digita(m["c"][-1], "clear", clear_ini)
    cx, cy, _, ch_ = m["c"][-1]
    partes.append(f'<g opacity="0">{aparece(final, clear_ini)}<rect x="{cx:.1f}" y="{cy + (ch_ - 18) / 2 + 1:.1f}" width="10" height="18" fill="#ffd23f">'
                  '<animate attributeName="opacity" dur="1s" repeatCount="indefinite" calcMode="discrete" values="1;0"/></rect></g>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}">'
           f'<defs><image id="tx" width="{W:.0f}" height="{H:.0f}" href="data:image/png;base64,{letras}" xlink:href="data:image/png;base64,{letras}"/></defs>'
           f'<image width="{W:.0f}" height="{H:.0f}" href="data:image/png;base64,{fundo}" xlink:href="data:image/png;base64,{fundo}"/>'
           + "".join(partes) + "</svg>")
    (IMG / "topo.svg").write_text(svg, encoding="utf-8")
    return "topo.svg"


def img_sobre():
    par = "".join(f"<p style='margin:0 0 12px;font-size:17px;line-height:1.65;color:#d3d9f0'>{p}</p>" for p in SOBRE)
    nums = "".join(f"""<div style="flex:1;background:var(--pn);border:1.5px solid var(--lin);border-radius:14px;padding:14px 16px">
   <div style="font-size:40px;font-weight:800;color:var(--yel);line-height:1">{n}</div>
   <div style="font-size:16px;color:var(--mut);margin-top:6px;line-height:1.35">{re.sub(r'(\S+-\S+)', r"<span style='white-space:nowrap'>\1</span>", E(t)).replace(chr(10), '<br>')}</div></div>""" for n, t in NUMEROS)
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
        return "background:var(--pn);border-color:#33407a"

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
            stat, cor = "<span style='color:var(--mut)'>na fila</span>", "#c9d0ea"
        cheio = 100 if feita else (frac * 100 if atual else 0)
        trecho = "" if i == len(FASES) - 1 else f"""<div style="position:absolute;left:16px;top:38px;bottom:-12px;width:4px;background:var(--lin);border-radius:2px">
      <div style="height:{cheio}%;background:linear-gradient(180deg,#ffd23f,#ffe27a);border-radius:2px"></div></div>"""
        blocos = ""
        for _ in range(q):
            s += 1
            blocos += f"<i style='display:block;width:16px;height:16px;border-radius:4px;border:2px solid;{semana(s)}'></i>"
        linhas += f"""<div style="display:flex;align-items:center;gap:14px;position:relative;padding:6px 0">
   <div style="width:36px;flex:none;position:relative;align-self:stretch;display:flex;align-items:center">{trecho}
    <div style="width:36px;height:36px;border-radius:50%;border:2.5px solid;display:flex;align-items:center;justify-content:center;font:700 16px 'JetBrains Mono';position:relative;z-index:1;{st}">{rot}</div></div>
   <div style="flex:1;min-width:0"><div style="font-size:17px;line-height:1.3;color:{cor};font-weight:{700 if atual else 500}">{E(t)}</div>
    <div style="font-size:16px;color:var(--mut);margin-top:1px">fase {i} · {q} semanas</div></div>
   <div style="width:124px;display:flex;gap:4px;flex:none">{blocos}</div><span style="width:96px;text-align:right;font-size:16px;font-weight:500;flex:none">{stat}</span></div>"""
    if fim:
        resumo = "<b style='color:var(--yel)'>Trilha concluída!</b> Base reforçada: agora sou full stack."
    else:
        resumo = f"{n} de {TOTAL} semanas entregues · fase {fa}: <b>{E(FASES[fa][0])}</b>"
    return pagina(f"""<div class="card"><div class="sec"><span class="n">03</span><h2>Agora</h2><span class="dir">ver a trilha →</span></div>
 <div style="display:flex;align-items:center;gap:18px;margin-bottom:18px">
  <div style="font-size:54px;font-weight:800;color:var(--yel);letter-spacing:-2px;line-height:1">{pct}%</div>
  <div><div style="font-size:19px;font-weight:700">Reforçando a base, rumo ao full stack</div>
  <div style="font-size:16px;color:#d3d9f0;margin-top:3px;line-height:1.45">{resumo}</div></div></div>
 <div>{linhas}</div></div>""", LARG), 1400

# ---------------------------------------------------------------- Agora animado (imagens/agora/semana-NN.svg)
# Por cima da foto do card: o percentual sobe de 0% até o valor (uma vez só), a borda do círculo da fase
# atual tem um arco girando (carregando) e a luz do círculo e do quadradinho da semana atual respira devagar.
LUZ_C, LUZ_Q = "box-shadow:0 0 0 5px rgba(255,210,63,.18)", "box-shadow:0 0 0 3px rgba(255,210,63,.22)"
MEDE = """<pre id="saida"></pre><script>document.fonts.ready.then(()=>setTimeout(()=>{const c=document.querySelector('%s').getBoundingClientRect();
const r=e=>e?(b=>[b.left-c.left,b.top-c.top,b.width,b.height])(e.getBoundingClientRect()):null;
document.getElementById('saida').textContent='@@'+JSON.stringify({card:[c.width,c.height],%s})+'@@'},2500))</script>"""


def _medir(doc, ch):
    import json
    with tempfile.TemporaryDirectory() as tmp:
        h = pathlib.Path(tmp) / "m.html"
        h.write_text(doc, encoding="utf-8")
        dom = subprocess.run([ch, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}", "--virtual-time-budget=6000",
                              "--force-device-scale-factor=3", "--window-size=900,1400", "--dump-dom", h.as_uri()],
                             capture_output=True, text=True, encoding="utf-8").stdout
    return json.loads(html.unescape(dom.split("@@")[1]))


def _foto64(doc, W, H, cores, ch):
    import base64, io
    with tempfile.TemporaryDirectory() as tmp:
        h = pathlib.Path(tmp) / "p.html"
        png = pathlib.Path(tmp) / "p.png"
        h.write_text(doc, encoding="utf-8")
        subprocess.run([ch, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        *(["--no-sandbox"] if sys.platform.startswith("linux") else []),
                        f"--user-data-dir={tmp}", "--force-device-scale-factor=3", "--virtual-time-budget=6000",
                        "--window-size=900,1400", f"--screenshot={png}", h.as_uri()], check=True, capture_output=True)
        im = Image.open(png).convert("RGBA").crop((0, 0, round(W * 3), round(H * 3)))
    buf = io.BytesIO()
    im.quantize(colors=cores, method=Image.Quantize.FASTOCTREE).save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def agora_animado(n, ch):
    pct = round(n * 100 / TOTAL)

    def doc(modo):
        d = img_agora(n)[0].replace(LUZ_C, 'box-shadow:none" data-luz="c').replace(LUZ_Q, "box-shadow:none' data-luz='q")
        # a borda do círculo atual vira um trilho apagado; o arco amarelo gira por cima
        d = d.replace('border-color:var(--yel);color:var(--yel);box-shadow:none" data-luz',
                      'border-color:rgba(255,210,63,.22);color:var(--yel);box-shadow:none" data-luz')
        d = d.replace(f">{pct}%<", f"><span id='pct'>{pct}%</span><")
        extra = "#pct{visibility:hidden}" if modo == "base" and pct else ""
        mede = MEDE % (".card", "c:r(document.querySelector('[data-luz=c]')),q:r(document.querySelector('[data-luz=q]')),"
                                "p:r(document.getElementById('pct'))") if modo == "medir" else ""
        return d.replace("</body>", f"<style>{extra}</style>{mede}</body>")

    def folha(medir):  # todos os percentuais de 0% até o atual, no mesmo estilo do número grande
        v = "".join(f'<div style="display:inline-block;font-size:54px;font-weight:800;color:var(--yel);letter-spacing:-2px;'
                    f'line-height:1;margin:0 16px 30px 0"><span class="v">{i}%</span></div>' for i in range(pct + 1))
        mede = MEDE % (".fo", "v:[...document.querySelectorAll('.v')].map(r)") if medir else ""
        return pagina(f'<div class="fo" style="padding:4px">{v}</div>{mede}', LARG)

    m = _medir(doc("medir"), ch)
    W, H = m["card"]
    fundo = _foto64(doc("base"), W, H, 128, ch)
    partes, defs = [], ""

    def respira(menor, maior):
        return (f'<animate attributeName="stroke-opacity" dur="2.8s" repeatCount="indefinite" calcMode="spline" '
                f'keyTimes="0;.5;1" values="{menor};{maior};{menor}" keySplines=".45 0 .55 1;.45 0 .55 1"/>')

    if m["c"]:  # círculo da fase atual: arco girando + luz
        x, y, w, h = m["c"]
        cx, cy, r = x + w / 2, y + h / 2, w / 2
        L = 2 * 3.14159265 * (r - 1.25)
        partes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 1.25:.2f}" fill="none" stroke="#ffd23f" stroke-width="2.5" stroke-linecap="round" '
                      f'stroke-dasharray="{L * .28:.2f} {L:.2f}"><animateTransform attributeName="transform" type="rotate" '
                      f'from="0 {cx:.1f} {cy:.1f}" to="360 {cx:.1f} {cy:.1f}" dur="1.8s" repeatCount="indefinite"/></circle>'
                      f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 2.5:.1f}" fill="none" stroke="#ffd23f" stroke-width="5" stroke-opacity=".18">{respira(".08", ".34")}</circle>')
    if m["q"]:  # quadradinho da semana atual: só a luz
        x, y, w, h = m["q"]
        partes.append(f'<rect x="{x - 1.5:.1f}" y="{y - 1.5:.1f}" width="{w + 3:.1f}" height="{h + 3:.1f}" rx="5.5" fill="none" stroke="#ffd23f" '
                      f'stroke-width="3" stroke-opacity=".22">{respira(".08", ".40")}</rect>')
    if pct:  # percentual: sobe de 0% até o valor em 1,4 s, freando no fim, e para
        mf = _medir(folha(True), ch)
        sprite = _foto64(folha(False), *mf["card"], 32, ch)
        defs = f'<image id="sp" width="{mf["card"][0]:.0f}" height="{mf["card"][1]:.0f}" href="data:image/png;base64,{sprite}" xlink:href="data:image/png;base64,{sprite}"/>'
        quando = lambda v: 0.4 + 1.4 * (1 - (1 - v / pct) ** (1 / 2.2))
        px, py = m["p"][0], m["p"][1]
        for v, (sx, sy, sw, sh) in enumerate(mf["v"]):
            if v == 0:
                anim, op = f'<set attributeName="opacity" to="0" begin="{quando(1):.3f}s" fill="freeze"/>', "1"
            elif v == pct:
                anim, op = f'<set attributeName="opacity" to="1" begin="{quando(v):.3f}s" fill="freeze"/>', "0"
            else:
                anim, op = f'<set attributeName="opacity" to="1" begin="{quando(v):.3f}s" dur="{quando(v + 1) - quando(v):.3f}s"/>', "0"
            partes.append(f'<clipPath id="v{v}"><rect x="{sx - 2:.1f}" y="{sy - 4:.1f}" width="{sw + 4:.1f}" height="{sh + 8:.1f}"/></clipPath>'
                          f'<g opacity="{op}">{anim}<g transform="translate({px - sx:.1f} {py - sy:.1f})"><use href="#sp" xlink:href="#sp" clip-path="url(#v{v})"/></g></g>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}">'
           f'<defs>{defs}</defs><image width="{W:.0f}" height="{H:.0f}" href="data:image/png;base64,{fundo}" xlink:href="data:image/png;base64,{fundo}"/>'
           + "".join(partes) + "</svg>")
    rel = f"agora/semana-{n:02d}.svg"
    (IMG / rel).write_text(svg, encoding="utf-8")
    return rel


def img_titulo_projetos():
    return pagina("""<div class="card" style="padding:18px 28px"><div class="sec" style="margin:0"><span class="n">04</span><h2>Projetos em destaque</h2>
 <span class="dir">clique no card</span></div></div>""", LARG), 300


COR_STATUS = {"Em andamento": ("#1640d6", "#fff"), "Concluído": ("#1f9d55", "#fff"),
              "Teste técnico": ("#ffd23f", "#15161c"), "App Android": ("#1f9d55", "#fff"), "Estudo": ("#2a3566", "#dfe5ff")}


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
 <div style="font-size:16px;line-height:1.55;color:var(--mut);max-width:300px;position:relative">Em breve, um novo projeto.</div>
</div>""", MEIA), 500


def img_titulo_github():
    return pagina("""<div class="card" style="padding:18px 28px"><div class="sec" style="margin:0"><span class="n">05</span><h2>No GitHub</h2>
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
    lista += [(f"agora/semana-{n:02d}.png", *img_agora(n)) for n in range(TOTAL + 1)]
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
    if filtro in "topo.svg":
        print("ok", topo_animado(ch))
    sem = [n for n in range(TOTAL + 1) if filtro in f"agora/semana-{n:02d}.svg"]
    with ThreadPoolExecutor(6) as ex:
        for rel in ex.map(lambda n: agora_animado(n, ch), sem):
            print("ok", rel)
    print(len(lista), "imagens")
