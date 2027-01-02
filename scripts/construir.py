"""Constrói o site da biblioteca em dist/: catálogo + página, EPUB, PDF e Markdown de cada livro.

Uso:  python scripts/construir.py
"""
import functools
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
import aprender  # noqa: E402
import confianca  # noqa: E402
import programa_ocr  # noqa: E402
import testemunho  # noqa: E402
import traducao  # noqa: E402
import trechos  # noqa: E402
from comum import RAIZ, config, lang_html, livros  # noqa: E402
from limpar import limpar  # noqa: E402
from paginas import intervalo, ler, obter_pdf, renderizar, tem_paginas  # noqa: E402

DIST = RAIZ / "dist"
MODELOS = RAIZ / "modelos"
TEXTOS = yaml.safe_load((RAIZ / "textos-site.yml").read_text(encoding="utf-8"))


def idiomas(cfg):
    """Idiomas publicados (biblioteca.yml); o primeiro fica na raiz do site."""
    return [i for i in (cfg.get("idiomas") or ["es"]) if i in TEXTOS] or ["es"]


def ui(cfg, lang):
    """Idioma da interface de um livro ('pt-BR' -> 'pt'): o do livro, se publicado; senão o principal."""
    base = lang.split("-")[0]
    return base if base in idiomas(cfg) else idiomas(cfg)[0]


def prefixo(cfg, i):
    """Pasta do idioma a partir da raiz do site: '' para o principal, 'pt/' para os outros."""
    return "" if i == idiomas(cfg)[0] else f"{i}/"


def topo(cfg, i, raiz, trocar=None):
    """Cabeçalho comum: nome da biblioteca, menu com os outros sites do projeto e, nas páginas
    fixas, o seletor de idioma. raiz = caminho até a raiz do site; trocar = página a abrir em cada idioma."""
    e = html.escape
    links = "".join(f'<a href="{e(r["url"])}">{e(r["nome"])}</a>'
                    for r in cfg.get("rede") or [] if not r["url"].rstrip("/").endswith("/biblioteca"))
    if trocar is not None and len(idiomas(cfg)) > 1:
        links += '<span class="idiomas">' + " ".join(
            f'<b>{j.upper()}</b>' if j == i else
            f'<a href="{raiz}{prefixo(cfg, j)}{trocar}" hreflang="{j}" lang="{j}" '
            f'title="{e(TEXTOS[j]["nome_idioma"])}">{j.upper()}</a>'
            for j in idiomas(cfg)) + '</span>'
    menu = f'<nav class="rede">{links}</nav>' if links else ""
    return (f'<header class="topo"><a class="marca" href="{raiz}{prefixo(cfg, i)}">{e(TEXTOS[i]["nome"])}</a>'
            f'{menu}</header>')


def alternativas(cfg, raiz, pagina=""):
    """<link rel=alternate hreflang> para o Google saber das versões em outros idiomas."""
    return "".join(f'<link rel="alternate" hreflang="{j}" href="{raiz}{prefixo(cfg, j)}{pagina}">'
                   for j in idiomas(cfg))


def site_url(repo):
    """Endereço público do site (GitHub Pages), para as prévias de link (WhatsApp, redes)."""
    dono, _, nome = (repo or "sursum-catolico/biblioteca").partition("/")
    return f"https://{dono}.github.io/{nome}/"


def previa(titulo, descricao, url, imagem, tipo="website", locale="es"):
    """Tags Open Graph: título, texto e imagem que aparecem ao compartilhar o link."""
    e = html.escape
    loc = {"es": "es_AR", "pt": "pt_BR", "en": "en_US"}.get(locale.split("-")[0][:2], "es_AR")
    return (f'<link rel="canonical" href="{e(url)}">'
            f'<meta property="og:type" content="{tipo}"><meta property="og:locale" content="{loc}">'
            f'<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(descricao)}">'
            f'<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(imagem)}">'
            f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta name="twitter:card" content="summary_large_image">')


@functools.cache
def lidos():
    return traducao.leituras()


def ficha(meta, t=None):
    partes = [meta.get("edicao_origem"), meta.get("tradutor") and f"Trad. {meta['tradutor']}"]
    if traducao.eh_traducao(meta) and t:
        tr = meta["traducao"]
        lingua = t["linguas"].get(traducao.lingua(tr["de"]), tr["de"])
        es = set(traducao.estados(meta["pasta"], lidos()).values())
        feito = es == {"aprovado"}
        partes.append(t[("traducao_revisada" if tr.get("revisor") else "traducao_revisada_anonima") if feito
                        else "traducao_sem_revisor" if es <= {"sem"} else "traducao_em_revisao"]
                      .format(lingua=lingua, revisor=tr.get("revisor", "")))
    return " · ".join(p for p in partes if p)


def pandoc(entrada, saida, *args):
    subprocess.run(["pandoc", str(entrada), "-f", "markdown-smart", "-o", str(saida), *args],
                   check=True)


def construir_livro(pasta, meta, cfg, repo):
    slug = meta["slug"]
    destino = DIST / slug
    destino.mkdir(parents=True, exist_ok=True)
    revisavel = tem_paginas(pasta)
    if revisavel:
        # o livro é montado a partir das páginas revisadas
        texto = destino / f"{slug}.md"
        texto.write_text(montar_traducao(pasta) if traducao.eh_traducao(meta)
                         else trechos.montar(pasta, meta) if (pasta / "origem.md").exists()
                         else limpar(ler(pasta), meta), encoding="utf-8")
        construir_revisao(pasta, meta, cfg, repo, destino)
    else:
        texto = pasta / "texto.md"
    titulo, autor, lang = meta.get("titulo", slug), meta.get("autor", ""), lang_html(meta)
    i = ui(cfg, lang)
    t = TEXTOS[i]
    trad, progresso = traducao.eh_traducao(meta), None
    if trad:
        # o estado da tradução vem dos trechos aprovados, não do meta.yml
        meta["pasta"], es = pasta, list(traducao.estados(pasta, lidos()).values())
        progresso = {"total": len(es), "aprovados": es.count("aprovado"), "revisados": len(es) - es.count("sem")}
        meta["status"] = ("revisado" if progresso["aprovados"] == len(es) else
                          "corrigido" if progresso["revisados"] else "automatico")
    status_texto = t["status_traducao" if trad else "status"].get(meta["status"], meta["status"])
    if trad:
        construir_bilingue(pasta, meta, cfg, i, destino)

    with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False, encoding="utf-8") as f:
        yaml.safe_dump({"title": titulo, "author": autor, "lang": lang,
                        "rights": meta.get("direitos") or ("Original em domínio público" if trad else "Domínio público"), "publisher": t["nome"]},
                       f, allow_unicode=True)
        metafile = f.name

    # EPUB
    pandoc(texto, destino / f"{slug}.epub", "--metadata-file", metafile, "--toc",
           "--split-level=2", "--css", str(MODELOS / "epub.css"))

    # Página web
    erro_url = (f"https://github.com/{repo}/issues/new?" + urllib.parse.urlencode(
        {"title": f"Erro em {titulo}", "body": "Capítulo/trecho:\n\nComo está:\n\nComo deveria ser:\n"})
        if repo else "#")
    if revisavel:
        erro_url = "revisar/"
    variaveis = {"slug": slug, "ficha": ficha(meta, t), "status": meta["status"],
                 "status_texto": status_texto, "bilingue": t["bilingue"] if trad else "",
                 "progresso": t["progresso"].format(**progresso) if trad else "",
                 "descricao": meta.get("descricao", ""), "fonte_url": meta.get("fonte_url", ""),
                 "revisar": "1" if revisavel else "",
                 "topo": topo(cfg, i, "../"),
                 "previa": previa(f"{titulo} — {autor}", meta.get("descricao") or
                                  t["meta_livro"].format(titulo=titulo, autor=autor),
                                  f"{site_url(repo)}{slug}/", f"{site_url(repo)}compartilhar.png",
                                  "book", lang),
                 "meta_descricao": html.escape(t["meta_livro"].format(titulo=titulo, autor=autor)),
                 "baixar_epub": t["baixar_epub"], "baixar_pdf": t["baixar_pdf"],
                 "baixar_md": t["baixar_md"], "ajudar": t["ajudar"], "original": t["original"],
                 "erro": t["erro_traducao"] if trad and revisavel else t["erro_revisar" if meta.get("pdf_revisao") or not (pasta / "origem.md").exists()
                           else "erro_revisar_texto"] if revisavel else
                         t["erro_aviso"].format(url=html.escape(erro_url))}
    vs = [a for k, v in variaveis.items() if v for a in ("-V", f"{k}={v}")]
    pandoc(texto, destino / "index.html", "--metadata-file", metafile, "--standalone",
           "--template", str(MODELOS / "livro.html"), "--toc", "--toc-depth=2", *vs)

    # PDF (A5) via WeasyPrint
    from weasyprint import HTML, CSS
    corpo = subprocess.run(["pandoc", str(texto), "-f", "markdown-smart", "-t", "html"],
                           capture_output=True, text=True, check=True).stdout
    e = html.escape
    pagina = (f'<html lang="{lang}"><body><section class="rosto"><h1>{e(titulo)}</h1>'
              f'<p class="autor">{e(autor)}</p><p class="ficha">{e(ficha(meta, t))}<br>'
              f'{e(t["nome"])}</p></section>{corpo}</body></html>')
    HTML(string=pagina).write_pdf(destino / f"{slug}.pdf",
                                  stylesheets=[CSS(filename=str(MODELOS / "pdf.css"))])

    if not revisavel:
        shutil.copy(texto, destino / f"{slug}.md")
    os.unlink(metafile)
    return {"slug": slug, "titulo": titulo, "autor": autor, "idioma": lang,
            "status": meta["status"], "ano": meta.get("ano"), "traducao": trad, "progresso": progresso,
            "de": traducao.lingua(meta["traducao"]["de"]) if trad else "", "revisavel": revisavel,
            "oculto": meta.get("publicar") == "revisao", "descricao": meta.get("descricao", "")}


def montar_traducao(pasta):
    """O livro traduzido: cada trecho começa e termina em fim de parágrafo, então basta juntar."""
    from limpar import montar_prontas
    pags = [(n, t) for n, t in ler(pasta) if t.strip()]
    return montar_prontas(pags, {n for n, _ in pags})


def construir_bilingue(pasta, meta, cfg, i, destino):
    """Leitura lado a lado: original e tradução, parágrafo por parágrafo."""
    e, t, trad = html.escape, TEXTOS[i], dict(ler(pasta))
    de, para = traducao.lingua(meta["traducao"]["de"]), lang_html(meta)
    pares, numeros = [], []
    for n, (orig, _, _) in traducao.originais(pasta).items():
        if not trad.get(n, "").strip():
            continue
        a, b = traducao.paragrafos(orig), traducao.paragrafos(trad[n])
        # se os parágrafos não batem, o trecho inteiro vira uma linha só
        novos = list(zip(a, b)) if len(a) == len(b) else [("\n\n".join(a), "\n\n".join(b))]
        pares += novos
        numeros += [n] * len(novos)
    # tudo num pandoc só, com uma marca entre as células
    marca = "\n\nCELULACELULA\n\n"
    corpo = subprocess.run(["pandoc", "-f", "markdown-smart-auto_identifiers", "-t", "html"], check=True, capture_output=True, text=True,
                           input=marca.join(x for p in pares for x in p)).stdout
    corpo, _, notas = corpo.partition('<section id="footnotes"')
    if not notas:
        corpo, _, notas = corpo.partition('<section class="footnotes')
        abre = '<section class="footnotes'
    else:
        abre = '<section id="footnotes"'
    cel = corpo.split("<p>CELULACELULA</p>")
    linhas = "".join(f'<div class="par"><div lang="{de}">{cel[k]}</div><div lang="{para}">{cel[k + 1]}</div>'
                     f'<a class="corrigir" href="../revisar/#p={numeros[k // 2]}" title="{e(t["corrigir_trecho"])}" '
                     f'aria-label="{e(t["corrigir_trecho"])}">✎</a></div>'
                     for k in range(0, len(cel) - 1, 2))
    titulo = f'{meta.get("titulo")} — {t["bilingue"]}'
    (destino / "bilingue").mkdir(exist_ok=True)
    (destino / "bilingue" / "index.html").write_text(
        f'<!DOCTYPE html><html lang="{i}"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(titulo)}</title>'
        f'<link rel="stylesheet" href="../../estilo.css"></head><body>{topo(cfg, i, "../../")}'
        f'<main class="bilingue"><p><a href="../">← {e(meta.get("titulo"))}</a></p>'
        f'<p class="ficha">{e(ficha(meta, t))}<br>{e(t["bilingue_dica"])}</p>{linhas}{abre + notas if notas else ""}</main></body></html>',
        encoding="utf-8")


@functools.cache
def aprendido():
    return aprender.aprendido()


def construir_revisao(pasta, meta, cfg, repo, destino):
    """Imagens das páginas (JPEG leve) + paginas.json + página do revisor."""
    rev = destino / "revisar"
    with tempfile.TemporaryDirectory() as tmp:
        # livro montado de outro texto: sem PDF aqui (pdf_revisao aponta para o PDF de outro site nosso)
        origem = trechos.ler_origem(pasta)
        try:
            pdf = None if origem else obter_pdf(pasta, meta, tmp)
        except OSError as erro:            # o site do escaneamento não respondeu: sai sem as imagens desta vez
            print(f"::warning::{pasta.name}: não deu para baixar o escaneamento ({erro})")
            pdf = None
        rev.mkdir(parents=True, exist_ok=True)
        imagens = renderizar(pdf, rev / "img", meta, dpi=110, formato="jpg", largura_max=900) if pdf else []
    paginas = [{"n": n, "texto": t, "img": f"img/{n:04d}.jpg" if n <= len(imagens) else None}
               for n, t in ler(pasta)]
    if origem:
        # na ordem do livro; "corrigida" = diferente do texto automático
        por_n = {p["n"]: p for p in paginas}
        paginas = [por_n[n] for n, _, _ in origem if n in por_n]
        autom = {n: t for n, _, t in origem}
        for p in paginas:
            n = p["n"]
            if meta.get("pdf_revisao"):
                p["pdf"] = n if n < 1000 else (n - 1000) // 10
                p["rotulo"] = f"{p['pdf']}" + ("" if n < 1000 else "bcdefghij"[n % 10 - 1])
    if traducao.eh_traducao(meta):
        preparar_traducao(pasta, meta, paginas, len(imagens))
    # trechos duvidosos do OCR (confianca.json): prioridade das páginas e destaques no texto
    certeza, fora = confianca.carregar(pasta), intervalo(meta.get("paginas_ignorar"))
    # páginas em que só o aprender.py mexeu não contam como corrigidas; "e" = erros que se repetem
    autos, modelo_lingua = aprender.carregar(pasta), aprendido().get(aprender.lingua(meta))
    edicoes = testemunho.carregar(pasta)
    for p in paginas if certeza else []:
        c = certeza.get(p["n"], {"h": "", "d": []})
        h = confianca.hash_texto(p["texto"])
        p.update(d=c["d"], corrigida=h != autos.get(p["n"], {}).get("h") and
                 (p["texto"].strip() != autom[p["n"]] if origem else c["h"] != h), fora=p["n"] in fora)
        if modelo_lingua and not p["fora"]:
            p["e"] = aprender.sugestoes(modelo_lingua, p["texto"])
        if not p["fora"]:
            testemunho.para_revisao(p, edicoes)      # o que as outras edições dizem das dúvidas
    (rev / "paginas.json").write_text(json.dumps(paginas, ensure_ascii=False), encoding="utf-8")
    pdf_url = meta.get("pdf_revisao", "")
    if pdf_url == "fonte.pdf":           # a página "Revisar" desenha as imagens direto do PDF
        shutil.copy(pasta / "fonte.pdf", rev / "fonte.pdf")
    rc = cfg.get("revisao") or {}
    conf = {"slug": meta["slug"], "titulo": meta.get("titulo", meta["slug"]),
            "worker": rc.get("worker_url", ""), "turnstile": rc.get("turnstile_sitekey", ""),
            "edicoes": edicoes.get("edicoes", []), "confianca": bool(certeza), "traducao": traducao.eh_traducao(meta), "de": traducao.lingua(meta["traducao"]["de"]) if traducao.eh_traducao(meta) else "", "pdf": pdf_url, "repo": repo, "biblioteca": TEXTOS[ui(cfg, lang_html(meta))]["nome"]}
    modelo = (MODELOS / "revisar.html").read_text(encoding="utf-8")
    modelo = traduzir_interface(modelo, ui(cfg, lang_html(meta)))
    (rev / "index.html").write_text(
        modelo.replace("__CONFIG__", json.dumps(conf, ensure_ascii=False))
              .replace("__TITULO__", html.escape(conf["titulo"]))
              .replace("__BIBLIOTECA__", html.escape(conf["biblioteca"])),
        encoding="utf-8")


def traduzir_interface(modelo, i):
    """A página "Revisar" está escrita em português; modelos/revisar-<idioma>.yml tem as frases em outra língua."""
    f = MODELOS / f"revisar-{i}.yml"
    if not f.exists():
        return modelo
    for pt, outra in sorted(yaml.safe_load(f.read_text(encoding="utf-8")).items(), key=lambda x: -len(x[0])):
        if pt not in modelo:
            print(f"  aviso: {f.name}: não achei «{pt}» em revisar.html")
        modelo = modelo.replace(pt, outra)
    return modelo


def portas(itens, t, raiz):
    """As duas maneiras de ajudar, na página "Como colaborar": comparar com o escaneamento ou revisar tradução."""
    e = html.escape
    livro = lambda x, extra="": (f'<li><a href="{raiz}{e(x["slug"])}/revisar/" lang="{e(x["idioma"])}">{e(x["titulo"])}</a>'
                                 f' <small>{e(x["autor"])}{extra}</small></li>')
    ocr = [x for x in itens if x["revisavel"] and not x["traducao"] and x["status"] != "revisado"]
    trad = {}
    for x in itens:
        if x["traducao"] and x["status"] != "revisado":
            trad.setdefault((x["de"], x["idioma"].split("-")[0]), []).append(x)
    lista_trad = "".join(
        f'<h3>{e(t["linguas"].get(de, de))} → {e(t["linguas"].get(para, para))}</h3><ul>'
        + "".join(livro(x, " · " + e(t["progresso"].format(**x["progresso"]))) for x in xs) + "</ul>"
        for (de, para), xs in sorted(trad.items())) or f'<p class="vazio">{e(t["porta_trad_vazia"])}</p>'
    return (f'<div class="portas"><section id="escaneo"><h2>{e(t["porta_ocr"])}</h2><p>{e(t["porta_ocr_texto"])}</p>'
            f'<details><summary>{e(t["porta_ocr_lista"].format(n=len(ocr)))}</summary><ul>{"".join(map(livro, ocr))}</ul></details></section>'
            f'<section id="traducciones"><h2>{e(t["porta_trad"])}</h2><p>{e(t["porta_trad_texto"])}</p>{lista_trad}</section></div>')


def preparar_traducao(pasta, meta, paginas, imagens):
    """Página "Revisar" de uma tradução: o original ao lado, com os termos do glossário e os avisos."""
    de, para = traducao.lingua(meta["traducao"]["de"]), traducao.lingua(meta["idioma"])
    orig, termos, avisos = traducao.originais(pasta), traducao.glossario(), {}
    for n, _, aviso in traducao.problemas(pasta, meta):
        avisos.setdefault(n, []).append(aviso)
    es = traducao.estados(pasta, lidos())
    for p in paginas:
        texto, a, b = orig.get(p["n"], ("", None, None))
        p.update(original=texto, img=None, avisos=avisos.get(p["n"], []), estado=es.get(p["n"], "sem"),
                 termos=[traducao.verbete(t, de, para) for t in traducao.termos_em(texto, de, para, termos)],
                 scans=[f"img/{k:04d}.jpg" for k in range(a, b + 1) if k <= imagens] if a else [])


BUSCA_JS = """<script>
const b=document.getElementById('busca');let filtro='';
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
function aplicar(){const q=norm(b.value);document.querySelectorAll('.livro').forEach(el=>{
 el.style.display=norm(el.dataset.busca).includes(q)&&(!filtro||el.dataset.idioma===filtro)?'':'none';});}
b.addEventListener('input',aplicar);
document.querySelectorAll('.filtros button').forEach(bt=>bt.addEventListener('click',()=>{
 filtro=bt.dataset.idioma;document.querySelectorAll('.filtros button').forEach(x=>x.classList.toggle('ativo',x===bt));aplicar();}));
</script>"""


def construir_catalogo(itens, cfg, repo):
    e = html.escape
    todos = sorted(itens, key=lambda x: (x["autor"].lower(), x["titulo"].lower()))
    itens = [x for x in todos if not x["oculto"]]      # "publicar: revisao": só na página "Como colaborar"
    gh = f"https://github.com/{repo}/issues" if repo else "#"
    # idiomas dos livros (filtro), com o nome escrito no próprio idioma
    langs = sorted({x["idioma"].split("-")[0] for x in itens})
    for i in idiomas(cfg):
        t, pre = TEXTOS[i], prefixo(cfg, i)
        raiz = "../" if pre else ""
        pasta = DIST / pre
        pasta.mkdir(parents=True, exist_ok=True)
        cartoes = "\n".join(
            f'<a class="livro" href="{raiz}{e(x["slug"])}/" data-idioma="{e(x["idioma"].split("-")[0])}" '
            f'data-busca="{e((x["titulo"] + " " + x["autor"]).lower())}">'
            f'<h2 lang="{e(x["idioma"])}">{e(x["titulo"])}</h2><p>{e(x["autor"])}'
            f'{" · " + str(x["ano"]) if x.get("ano") else ""} · '
            + (f'<span class="selo traducao">{e(t["rotulo_traducao"])}</span> ' if x["traducao"] else "") +
            f'<span class="selo {e(x["status"])}" title="{e(t["status_traducao" if x["traducao"] else "status"].get(x["status"], ""))}">'
            f'{e(t["rotulo"].get(x["status"], x["status"]))}</span></p></a>'
            for x in itens)
        # legenda dos selos (só os que aparecem), já que o "title" não funciona no celular
        presentes = [k for k in ("automatico", "corrigido", "revisado") if any(x["status"] == k and not x["traducao"] for x in itens)]
        legenda = ('<p class="legenda">' + " · ".join(
            f'<span class="selo {k}">{e(t["rotulo"][k])}</span> {e(t["status"][k])}' for k in presentes)
            + (f' · <span class="selo traducao">{e(t["rotulo_traducao"])}</span> {e(t["legenda_traducao"])}'
               if any(x["traducao"] for x in itens) else "") + '</p>') if presentes else ""
        filtros = ""
        if len(langs) > 1:
            filtros = ('<div class="filtros"><button class="ativo" data-idioma="">' + e(t["todos"]) + '</button>'
                       + "".join(f'<button data-idioma="{l}" lang="{l}">'
                                 f'{e(TEXTOS[l]["nome_idioma"]) if l in TEXTOS else l}</button>' for l in langs)
                       + '</div>')
        destaque = (f'<a class="destaque" href="{e(cfg["destaque_url"])}"><b>{e(t["destaque_titulo"])}</b>'
                    f'<span>{e(t["destaque_texto"])}</span></a>') if cfg.get("destaque_url") else ""
        pagina = f"""<!DOCTYPE html>
<html lang="{i}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t['nome'])}</title>
<meta name="description" content="{e(t['descricao'])}">
{previa(t['nome'], t['descricao'], site_url(repo) + pre, site_url(repo) + "compartilhar.png", locale=i)}
{alternativas(cfg, raiz)}
<link rel="stylesheet" href="{raiz}estilo.css"></head><body>
{topo(cfg, i, raiz, trocar="")}
<main>
<p class="intro">{e(t['descricao'])}</p>
{destaque}
<a class="destaque" href="plan-de-lectura.html"><b>{e(t['plano'])}</b><span>{e(t['plano_intro'].split(':')[0])}.</span></a>
<input id="busca" type="search" placeholder="{e(t['buscar'])}" aria-label="{e(t['buscar'])}">
{filtros}
<div id="lista">
{cartoes}
</div>
{legenda}
</main>
<footer>{e(t['rodape'].format(n=len(itens)))} · <a href="plan-de-lectura.html">{e(t['plano'])}</a> · <a href="colaborar.html">{e(t['como_colaborar'])}</a></footer>
{BUSCA_JS}
</body></html>"""
        (pasta / "index.html").write_text(pagina, encoding="utf-8")
        colab = f"""<!DOCTYPE html>
<html lang="{i}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t['como_colaborar'])} — {e(t['nome'])}</title>
{previa(t['como_colaborar'] + " — " + t['nome'], t['descricao'], site_url(repo) + pre + "colaborar.html", site_url(repo) + "compartilhar.png", locale=i)}
{alternativas(cfg, raiz, "colaborar.html")}
<link rel="stylesheet" href="{raiz}estilo.css"></head><body>
{topo(cfg, i, raiz, trocar="colaborar.html")}
<main>{t['colaborar_html'].replace('{issues}', gh).replace('{portas}', portas(todos, t, raiz))}</main></body></html>"""
        (pasta / "colaborar.html").write_text(colab, encoding="utf-8")
    fora = ("oculto", "revisavel")
    (DIST / "catalogo.json").write_text(json.dumps([{k: v for k, v in x.items() if k not in fora} for x in itens], ensure_ascii=False, indent=1), encoding="utf-8")


PLANO_CSS = """<style>
.etapa{border-top:1px solid var(--linha);padding-top:.5rem;margin-top:2rem}
.etapa h2{font-weight:normal;color:var(--acento);font-size:1.4rem;margin:.6rem 0 .4rem}
.etapa h2 small{color:var(--suave);font-size:.9rem;margin-right:.4rem}
.etapa h3{font:600 .8rem/1 system-ui,sans-serif;letter-spacing:.05em;text-transform:uppercase;color:var(--suave);margin:1.2rem 0 .4rem}
.obras{list-style:none;padding:0;margin:0}
.obras li{padding:.45rem 0;border-bottom:1px dotted var(--linha)}
.obras .autor{color:var(--suave)} .obras .nota{display:block;font-size:.92rem;color:var(--suave)}
.selo.disponible{background:#dcebd9;color:#24502a}.selo.preparacion{background:#e3e8f0;color:#2c3e5c}
.selo.proximamente{background:#efe9e1;color:#6b6058}.selo.buscando{background:#f3e6c8;color:#6b4d0f}
ol.proximos li{margin:.2rem 0}
</style>"""


def construir_plano(itens, cfg, repo):
    """Página "Plan de lectura": o percurso tomista por etapas (plan-lectura.yml), com a situação de cada obra."""
    arq = RAIZ / "plan-lectura.yml"
    if not arq.exists():
        return False
    plano = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
    e = html.escape
    publicados = {x["slug"]: x for x in itens if not x["oculto"]}
    existentes = {pasta.name for pasta, _ in livros()}

    def situacao(obra):
        slug = obra.get("slug")
        if slug in publicados:
            return "disponible"
        if slug in existentes:
            return "preparacion"
        if slug:
            print(f"  aviso: plan-lectura.yml: não achei o livro «{slug}»")
        return obra.get("situacion", "proximamente")

    for i in idiomas(cfg):
        t, pre = TEXTOS[i], prefixo(cfg, i)
        raiz = "../" if pre else ""
        txt = lambda d: (d.get(i) or d.get("es") or "") if isinstance(d, dict) else (d or "")

        def obra_html(o):
            sit = situacao(o)
            nome = f'<cite>{e(o["titulo"])}</cite>'
            if sit == "disponible":
                nome = f'<a href="{raiz}{e(o["slug"])}/">{nome}</a>'
            trad = f' <span class="selo traducao">{e(t["plano_traducao"])}</span>' if o.get("traduccion") else ""
            nota = f'<span class="nota">{e(txt(o.get("nota")))}</span>' if o.get("nota") else ""
            return (f'<li>{nome} <span class="autor">— {e(o.get("autor", ""))}</span> '
                    f'<span class="selo {sit}">{e(t["plano_situacao"][sit])}</span>{trad}{nota}</li>')

        secoes = []
        for n, et in enumerate(plano.get("etapas") or []):
            blocos = ""
            for nivel, rot in (("inicio", t["plano_inicio"]), ("fuentes", t["plano_fuentes"])):
                obras = [o for o in et.get("libros") or [] if o.get("nivel", "fuentes") == nivel]
                if obras:
                    blocos += f'<h3>{e(rot)}</h3><ul class="obras">{"".join(map(obra_html, obras))}</ul>'
            numero = "" if et.get("id") == "espiritual" else f"<small>{n}.</small>"
            secoes.append(f'<section class="etapa" id="{e(et.get("id", str(n)))}"><h2>{numero}{e(txt(et["titulo"]))}</h2>'
                          f'<p>{e(txt(et.get("texto")))}</p>{blocos}</section>')
        todos = {o["titulo"].lower(): o for et in plano.get("etapas") or [] for o in et.get("libros") or []}
        fila = []
        for nome in plano.get("proximos") or []:
            o = next((v for k, v in todos.items() if nome.lower() in k), None)
            if o and situacao(o) != "disponible":
                fila.append(f'<li><cite>{e(o["titulo"])}</cite> <span class="autor">— {e(o.get("autor", ""))}</span></li>')
        proximos = (f'<h2>{e(t["plano_proximos"])}</h2><p>{t["plano_proximos_texto"]}</p>'
                    f'<ol class="proximos">{"".join(fila)}</ol>') if fila else ""
        pagina = f"""<!DOCTYPE html>
<html lang="{i}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t['plano'])} — {e(t['nome'])}</title>
<meta name="description" content="{e(t['plano_intro'])}">
{previa(t['plano'] + " — " + t['nome'], t['plano_intro'], site_url(repo) + pre + "plan-de-lectura.html", site_url(repo) + "compartilhar.png", locale=i)}
{alternativas(cfg, raiz, "plan-de-lectura.html")}
<link rel="stylesheet" href="{raiz}estilo.css">{PLANO_CSS}</head><body>
{topo(cfg, i, raiz, trocar="plan-de-lectura.html")}
<main><h1>{e(t['plano'])}</h1>
<p class="intro">{e(t['plano_intro'])}</p>
<p>{t['plano_como']}</p>
{proximos}
{"".join(secoes)}
<p class="legenda">{e(t['plano_aviso'])}</p>
</main>
<footer><a href="./">{e(t['nome'])}</a> · <a href="colaborar.html">{e(t['como_colaborar'])}</a></footer>
</body></html>"""
        (DIST / pre).mkdir(parents=True, exist_ok=True)
        (DIST / pre / "plan-de-lectura.html").write_text(pagina, encoding="utf-8")
    return True


def construir_sitemap(itens, cfg, repo):
    """sitemap.xml: lista de páginas para os buscadores, com as versões em cada idioma."""
    base, e = site_url(repo), html.escape
    linhas = []
    for pagina in ("", "colaborar.html", "plan-de-lectura.html"):
        alt = "".join(f'<xhtml:link rel="alternate" hreflang="{j}" href="{e(base + prefixo(cfg, j) + pagina)}"/>'
                      for j in idiomas(cfg))
        linhas += [f"<url><loc>{e(base + prefixo(cfg, i) + pagina)}</loc>{alt}</url>" for i in idiomas(cfg)]
    linhas += [f'<url><loc>{e(base + x["slug"])}/</loc></url>' for x in itens if not x["oculto"]]
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(linhas) + "\n</urlset>\n", encoding="utf-8")


def main():
    cfg = config()
    repo = os.environ.get("GITHUB_REPOSITORY") or cfg.get("repositorio", "")
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copy(MODELOS / "estilo.css", DIST / "estilo.css")
    shutil.copy(MODELOS / "compartilhar.png", DIST / "compartilhar.png")
    for arq in MODELOS.glob("google*.html"):      # verificação do Google Search Console (não apagar)
        shutil.copy(arq, DIST / arq.name)
    itens = []
    for pasta, meta in livros():
        if meta.get("publicar") is False:
            print(f"- {pasta.name}: em preparação (publicar: false), pulando")
            continue
        if not (pasta / "texto.md").exists() and not tem_paginas(pasta):
            print(f"- {pasta.name}: ainda sem texto (aguardando OCR), pulando")
            continue
        print(f"- {pasta.name}")
        itens.append(construir_livro(pasta, meta, cfg, repo))
    construir_catalogo(itens, cfg, repo)
    construir_plano(itens, cfg, repo)
    construir_sitemap(itens, cfg, repo)
    try:
        programa_ocr.construir(DIST / "ocr" / "index.html")
    except Exception as erro:              # o programa de OCR nunca impede a publicação dos livros
        print(f"::warning::programa de OCR: não saiu desta vez ({erro!r})")
    (DIST / ".nojekyll").touch()
    print(f"Site gerado em dist/ com {len(itens)} livro(s).")


if __name__ == "__main__":
    main()
