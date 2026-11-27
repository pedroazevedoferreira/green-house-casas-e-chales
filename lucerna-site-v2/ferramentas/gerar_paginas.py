"""Gera as páginas próprias de cada projeto e as imagens de prévia (WhatsApp, Instagram, Google).

Rode de novo sempre que mudar algo em assets/js/produtos.js (preço, nome, foto) ou o endereço do site:

    python ferramentas/gerar_paginas.py

O que ele faz:
  1. Lê o catálogo de assets/js/produtos.js (com o Node).
  2. Cria assets/img/og/<id>.jpg (1200 x 630) para cada projeto e assets/img/og/padrao.jpg para as demais páginas,
     desenhando um cartão com foto, nome e preço (usa o Edge ou o Chrome instalado, sem janela).
  3. Cria projeto-<id>.html a partir de projeto.html, com título, descrição e prévia daquele projeto.
  4. Atualiza o bloco de prévia (entre <!-- og:inicio --> e <!-- og:fim -->) nas páginas principais.
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ENDERECO = "https://pedroazevedoferreira.github.io/green-house-casas-e-chales/"  # troque quando tiver domínio próprio
RAIZ = Path(__file__).resolve().parent.parent
OG = RAIZ / "assets" / "img" / "og"
NAVEGADORES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]
PAGINAS = ["index.html", "projetos.html", "pacotes.html", "light-steel-frame.html", "sobre.html", "contato.html"]


def catalogo():
    js = ("global.window={};require(process.argv[1]);const L=window.LUCERNA;"
          "console.log(JSON.stringify(L.PROJETOS.map(p=>Object.assign({},p,{precos:Object.fromEntries(L.PACOTES.map(k=>[k.id,L.preco(p,k.id)]))}))))")
    saida = subprocess.run(["node", "-e", js, str(RAIZ / "assets" / "js" / "produtos.js")],
                           capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(saida.stdout)


def brl(n):
    return "R$ " + f"{n:,.0f}".replace(",", ".")


def navegador():
    for c in NAVEGADORES:
        if os.path.exists(c):
            return c
    sys.exit("Edge ou Chrome não encontrado.")


def logo_escura():
    s = (RAIZ / "marca" / "logo-horizontal-escura.svg").read_text(encoding="utf-8")
    return re.sub(r'<rect width="640" height="160" fill="[^"]+"/>', "", s).replace('width="640" height="160"', 'width="300" height="75"')


ICONE = ('<svg viewBox="0 0 100 84" width="220" fill="none" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M24 40V62M76 40V62" stroke="#F3F0E8" stroke-width="4.5"/><rect x="33" y="40" width="16" height="13" stroke="#F3F0E8" stroke-width="3.5"/>'
         '<path d="M41 40V53M33 46.5H49" stroke="#F3F0E8" stroke-width="2.6"/><path d="M57 62V43H67V62" stroke="#F3F0E8" stroke-width="3.5"/>'
         '<path d="M13 44L50 10L87 44" stroke="#8FAF6E" stroke-width="10" stroke-linecap="square" stroke-linejoin="miter"/>'
         '<path d="M4 66C22 60 36 61 50 65S78 69 96 62" stroke="#F3F0E8" stroke-width="4.5"/><path d="M6 76C24 70 38 71 52 75S80 79 94 72" stroke="#F3F0E8" stroke-width="4.5"/></svg>')


def cartao_html(foto, rotulo, titulo, linha, preco_rot, preco):
    if foto:
        esquerda = f'<div style="background:url(\'{foto.as_uri()}\') center/cover"></div>'
    else:
        esquerda = f'<div style="background:#2E4A3F;display:grid;place-content:center;justify-items:center;gap:18px;color:#F3F0E8;font:600 26px Manrope">{ICONE}<span>Fotos em breve</span></div>'
    bloco_preco = (f'<div style="margin-top:auto"><div style="font:700 17px Manrope;letter-spacing:.08em;color:#D9CBB5">{preco_rot}</div>'
                   f'<div style="font:600 60px \'Source Serif 4\';color:#F3F0E8;line-height:1.1">{preco}</div></div>') if preco else ""
    return f'''<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700&family=Source+Serif+4:opsz,wght@8..60,600&display=block" rel="stylesheet">
<style>html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}</style></head>
<body><div style="display:grid;grid-template-columns:660px 540px;width:1200px;height:630px">{esquerda}
<div style="background:#243B32;padding:48px 52px;display:flex;flex-direction:column;gap:14px">
{logo_escura()}
<div style="margin-top:28px;font:700 18px Manrope;letter-spacing:.1em;color:#8FAF6E">{html.escape(rotulo)}</div>
<div style="font:600 62px/1.05 'Source Serif 4';color:#F3F0E8">{html.escape(titulo)}</div>
<div style="font:500 24px/1.4 Manrope;color:#D9CBB5">{html.escape(linha)}</div>
{bloco_preco}
<div style="font:500 15px Manrope;color:#A9B8AE">Imagem ilustrativa · valores de referência</div>
</div></div></body></html>'''


def fotografar(conteudo, destino):
    with tempfile.TemporaryDirectory() as tmp:
        pagina = Path(tmp) / "cartao.html"
        png = Path(tmp) / "cartao.png"
        pagina.write_text(conteudo, encoding="utf-8")
        subprocess.run([navegador(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,630",
                        "--virtual-time-budget=4000", f"--screenshot={png}", pagina.as_uri()],
                       capture_output=True, check=False, timeout=120)
        Image.open(png).convert("RGB").crop((0, 0, 1200, 630)).save(destino, "JPEG", quality=84, optimize=True, progressive=True)


def bloco_og(titulo, descricao, url, imagem):
    e = lambda t: html.escape(t, quote=True)
    return ("<!-- og:inicio -->\n"
            f'  <link rel="canonical" href="{e(url)}">\n'
            '  <meta property="og:type" content="website">\n'
            '  <meta property="og:site_name" content="Green House Casas e Chalés">\n'
            '  <meta property="og:locale" content="pt_BR">\n'
            f'  <meta property="og:title" content="{e(titulo)}">\n'
            f'  <meta property="og:description" content="{e(descricao)}">\n'
            f'  <meta property="og:url" content="{e(url)}">\n'
            f'  <meta property="og:image" content="{e(imagem)}">\n'
            '  <meta property="og:image:width" content="1200">\n'
            '  <meta property="og:image:height" content="630">\n'
            '  <meta name="twitter:card" content="summary_large_image">\n'
            "  <!-- og:fim -->")


def inserir_og(texto, bloco):
    if "<!-- og:inicio -->" in texto:
        return re.sub(r"<!-- og:inicio -->.*?<!-- og:fim -->", lambda m: bloco, texto, flags=re.S)
    return re.sub(r'(<meta name="description"[^>]*>)', lambda m: m.group(1) + "\n  " + bloco, texto, count=1)


def ler(p):
    return p.read_bytes().decode("utf-8")


def gravar(p, texto):
    # mantém a quebra de linha do Windows usada no projeto
    p.write_bytes(texto.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))


def main():
    OG.mkdir(parents=True, exist_ok=True)
    projetos = catalogo()
    img = RAIZ / "assets" / "img"

    # imagem padrão
    fotografar(cartao_html(img / "home-hero-1600.webp", "CASAS E CHALÉS", "Seu chalé em light steel frame",
                           f"Modelos de {min(p['area'] for p in projetos)} a {max(p['area'] for p in projetos)} m², com preço por pacote.",
                           "CHALÉS A PARTIR DE", brl(min(p["precos"]["chave"] for p in projetos))), OG / "padrao.jpg")
    for nome in PAGINAS:
        caminho = RAIZ / nome
        t = ler(caminho)
        titulo = re.search(r"<title>(.*?)</title>", t).group(1)
        desc = re.search(r'<meta name="description" content="([^"]*)"', t).group(1)
        url = ENDERECO + ("" if nome == "index.html" else nome)
        gravar(caminho, inserir_og(t, bloco_og(html.unescape(titulo), html.unescape(desc), url, ENDERECO + "assets/img/og/padrao.jpg")))

    # um cartão e uma página por projeto
    modelo = ler(RAIZ / "projeto.html")
    for p in projetos:
        quartos = f"{p['quartos']} {'quartos' if p['quartos'] > 1 else 'quarto'}" if p["quartos"] else "Estúdio"
        linha = f"{p['area']} m² · {quartos} · {p['banheiros']} {'banheiros' if p['banheiros'] > 1 else 'banheiro'}"
        foto = img / f"{p['img']}-1600.webp" if p.get("img") else None
        fotografar(cartao_html(foto, f"{p['tipoLabel']} · {p['estilo']}".upper(), p["nome"], linha,
                               "CHAVE NA MÃO A PARTIR DE", brl(p["precos"]["chave"])), OG / f"{p['id']}.jpg")

        titulo = f"{p['nome']}, {p['area']} m² | Green House Casas e Chalés"
        desc = f"{p['frase']} Chave na Mão a partir de {brl(p['precos']['chave'])}. Veja planta, ficha técnica e pacotes."
        url = ENDERECO + f"projeto-{p['id']}.html"
        t = re.sub(r"<title>.*?</title>", lambda m: f"<title>{html.escape(titulo)}</title>", modelo, count=1)
        t = re.sub(r'<meta name="description" content="[^"]*">', lambda m: f'<meta name="description" content="{html.escape(desc, quote=True)}">', t, count=1)
        t = inserir_og(t, bloco_og(titulo, desc, url, ENDERECO + f"assets/img/og/{p['id']}.jpg"))
        t = t.replace('<script src="assets/js/config.js', f'<script>window.PROJETO_ID = "{p["id"]}";</script>\n  <script src="assets/js/config.js', 1)
        t = t.replace("<!doctype html>", "<!doctype html>\n<!-- Gerado por ferramentas/gerar_paginas.py a partir de projeto.html: não edite à mão. -->", 1)
        gravar(RAIZ / f"projeto-{p['id']}.html", t)
        print("ok", p["id"])


if __name__ == "__main__":
    main()
