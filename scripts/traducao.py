"""Traduções próprias da biblioteca: divisão do original em trechos, contexto para traduzir e conferência.

Um livro traduzido é uma pasta normal em livros/, com:
  meta.yml            com o bloco "traducao:" (ver README, "Traduções")
  original/NNNN.txt   o original, em trechos; a 1ª linha pode ser <!-- p. 12-13 --> (páginas do escaneamento)
  paginas/NNNN.txt    a tradução do trecho de mesmo número (é o que os revisores corrigem)

Cada trecho começa e termina em fim de parágrafo e tem os mesmos parágrafos que o original, na mesma
ordem. É isso que permite a leitura lado a lado e a conferência.

glossario/termos.yml  termos e como traduzi-los
glossario/memoria/    *.tsv com trechos de traduções LIVRES de outros (de, para, original, tradução, fonte)
                      Nunca pôr aqui tradução protegida: o repositório é público.

    python scripts/traducao.py dividir SLUG ARQUIVO     original (.md/.txt, com <!-- p. N --> onde muda a página)
    python scripts/traducao.py dividir SLUG --livro X   original = livro X desta biblioteca
    python scripts/traducao.py contexto SLUG N          tudo o que se deve consultar antes de traduzir o trecho N
    python scripts/traducao.py conferir SLUG            omissões, parágrafos, notas, números e glossário
"""
import argparse
import csv
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comum import LANG_HTML, LIVROS, RAIZ, carregar_yaml, livros  # noqa: E402
from paginas import intervalo, ler  # noqa: E402

GLOSSARIO = RAIZ / "glossario"
TAMANHO = 1800                       # letras por trecho, mais ou menos
PAGINA = re.compile(r"<!--\s*p\.\s*(\d+)(?:-(\d+))?\s*-->[ \t]*\n?")


def eh_traducao(meta):
    return bool(meta.get("traducao"))


def lingua(codigo):
    return LANG_HTML.get(str(codigo).split("+")[0], str(codigo)).split("-")[0]


def paragrafos(texto):
    texto = re.sub(r"^(#{1,4} .*)$", r"\n\1\n", PAGINA.sub("", texto), flags=re.M)
    return [re.sub(r"[ \t]*\n[ \t]*", "\n" if b.lstrip().startswith("| ") else " ", b.strip())
            for b in re.split(r"\n\s*\n", texto) if b.strip()]


def originais(pasta):
    """{n: (texto sem a marca, primeira página do escaneamento ou None, última)}"""
    out = {}
    for f in sorted((Path(pasta) / "original").glob("*.txt")):
        t = f.read_text(encoding="utf-8")
        m = PAGINA.match(t)
        a = int(m[1]) if m else None
        out[int(f.stem)] = (PAGINA.sub("", t).strip(), a, int(m[2] or m[1]) if m else None)
    return out


# ---------- dividir ----------

def trechos_de(blocos, tamanho=TAMANHO):
    """blocos = [(parágrafo, página inicial, página final)] -> [[blocos do trecho]].
    Um título abre trecho novo, e nunca fica sozinho; uma epígrafe curta segue com o texto."""
    out, atual, letras = [], [], 0
    for b in blocos:
        titulo = b[0].startswith("#")
        so_titulos = all(x[0].startswith("#") for x in atual)
        if atual and not so_titulos and (titulo or letras > 400 and letras + len(b[0]) > tamanho * 1.25):
            out.append(atual)
            atual, letras = [], 0
        atual.append(b)
        letras += len(b[0])
    return out + ([atual] if atual else [])


def blocos_de_texto(texto):
    """Parágrafos com as páginas em que estão. Uma marca no meio do parágrafo não o divide."""
    res, pag = [], None
    for b in re.split(r"\n\s*\n", re.sub(r"^(#{1,4} .*)$", r"\n\1\n", texto, flags=re.M)):
        marcas = [int(m[1]) for m in PAGINA.finditer(b)]
        limpo = PAGINA.sub(" ", b).strip()
        if limpo:
            ini = marcas[0] if marcas and PAGINA.match(b.lstrip()) else pag
            res.append((paragrafos(limpo)[0], ini, marcas[-1] if marcas else pag))
        pag = marcas[-1] if marcas else pag
    return res


def dividir(slug, arquivo=None, livro=None):
    pasta = LIVROS / slug
    destino = pasta / "original"
    if destino.exists() and any(destino.glob("*.txt")):
        sys.exit(f"{destino} já existe. Apague a pasta para dividir de novo (os números dos trechos podem mudar).")
    if livro:
        import trechos
        from limpar import limpar
        pl, ml = next((p, m) for p, m in livros() if p.name == livro)
        texto = trechos.montar(pl, ml) if (pl / "origem.md").exists() else limpar(ler(pl), ml)
    else:
        texto = Path(arquivo).read_text(encoding="utf-8")
    partes = trechos_de(blocos_de_texto(texto))
    destino.mkdir(parents=True, exist_ok=True)
    (pasta / "paginas").mkdir(exist_ok=True)
    for n, bs in enumerate(partes, 1):
        ps = [p for b in bs for p in b[1:] if p]
        marca = f"<!-- p. {min(ps)}" + (f"-{max(ps)}" if max(ps) > min(ps) else "") + " -->\n" if ps else ""
        (destino / f"{n:04d}.txt").write_text(marca + "\n\n".join(b[0] for b in bs) + "\n", encoding="utf-8")
    print(f"{len(partes)} trechos em {destino.relative_to(RAIZ)}")


# ---------- glossário ----------

def simples(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return t.replace("’", "'").replace("æ", "ae").replace("œ", "oe")


def lista(v):
    return [] if v is None else [str(x) for x in v] if isinstance(v, list) else [str(v)]


def padrao(formas):
    """«hábito» casa também «hábitos»; «virtu*» casa «virtud», «virtudes», «virtuoso»."""
    alts = []
    for f in formas:
        f = simples(f)
        alts.append(re.escape(f[:-1]) + r"\w*" if f.endswith("*") else re.escape(f) + r"(?:s|es)?")
    return re.compile(r"(?<!\w)(?:" + "|".join(alts) + r")(?!\w)") if alts else None


def glossario():
    f = GLOSSARIO / "termos.yml"
    return (carregar_yaml(f) or []) if f.exists() else []


def termos_em(texto, de, para, termos=None):
    """Verbetes do glossário que aparecem no trecho original e têm tradução na língua de destino."""
    alvo = simples(texto)
    return [t for t in (glossario() if termos is None else termos)
            if t.get(para) and (p := padrao(lista(t.get(de)))) and p.search(alvo)]


def verbete(t, de, para):
    """O verbete, resumido para a página "Revisar"."""
    return {"o": " / ".join(x.rstrip("*") for x in lista(t[de])), "t": " / ".join(x.rstrip("*") for x in lista(t[para])),
            "e": ", ".join(x.rstrip("*") for x in lista((t.get("evitar") or {}).get(para))),
            "n": t.get("nota", ""), "ok": t.get("situacao") == "aprovado"}


# ---------- memória ----------

def memoria(de, para, menos=None):
    """[(original, tradução, fonte)]: trechos aprovados das nossas traduções e os de traduções livres."""
    out = []
    for pasta, meta in livros():
        if not eh_traducao(meta) or lingua(meta["traducao"]["de"]) != de or lingua(meta["idioma"]) != para:
            continue
        traduzidos, orig = dict(ler(pasta)), originais(pasta)
        ok = set(orig) if meta["status"] == "revisado" else intervalo(meta["traducao"].get("aprovados"))
        for n in sorted(ok & orig.keys() & traduzidos.keys()):
            if (pasta.name, n) == menos:
                continue
            a, b = paragrafos(orig[n][0]), paragrafos(traduzidos[n])
            if len(a) == len(b):
                out += [(x, y, f"{pasta.name}, trecho {n}") for x, y in zip(a, b) if not x.startswith("#")]
    for f in sorted((GLOSSARIO / "memoria").glob("*.tsv")):
        with open(f, encoding="utf-8", newline="") as arq:
            for r in csv.DictReader(arq, delimiter="\t"):
                if r["de"] == de and r["para"] == para:
                    out.append((r["original"], r["traducao"], r["fonte"]))
    return out


def parecidos(texto, pares, quantos=4):
    """Os pares da memória mais parecidos com o texto (palavras em comum; as raras valem mais)."""
    sacos = [set(re.findall(r"\w{4,}", simples(o))) for o, _, _ in pares]
    df = Counter(w for s in sacos for w in s)
    alvo = set(re.findall(r"\w{4,}", simples(texto)))
    nota = lambda s: sum(math.log(1 + len(pares) / df[w]) for w in s & alvo) / math.sqrt(len(s) + 5)
    ordem = sorted(((nota(s), i) for i, s in enumerate(sacos)), reverse=True)
    return [pares[i] for v, i in ordem[:quantos] if v > 0]


def contexto(slug, n):
    pasta, meta = achar(slug)
    de, para = lingua(meta["traducao"]["de"]), lingua(meta["idioma"])
    orig, trad = originais(pasta), dict(ler(pasta))
    texto = orig[n][0]
    print(f"# {meta['titulo']}: trecho {n} de {len(orig)} ({de} → {para})\n")
    if meta["traducao"].get("tom"):
        print(f"Tom: {meta['traducao']['tom']}\n")
    print("## Glossário")
    for t in termos_em(texto, de, para):
        v = verbete(t, de, para)
        print(f"- {v['o']} → {v['t']}" + (f" (evitar: {v['e']})" if v["e"] else "")
              + (f". {v['n']}" if v["n"] else "") + ("" if v["ok"] else " [proposto]"))
    print("\n## Trechos aprovados parecidos")
    for o, t, fonte in parecidos(texto, memoria(de, para, (slug, n))):
        print(f"- [{fonte}]\n  {o}\n  → {t}")
    if n - 1 in trad:
        print(f"\n## Tradução do trecho anterior\n{trad[n - 1].strip()}")
    print(f"\n## Original\n{texto}")


# ---------- conferir ----------

def achar(slug):
    for p, m in livros():
        if p.name == slug:
            if not eh_traducao(m):
                sys.exit(f"{slug} não tem o bloco traducao: no meta.yml")
            return p, m
    sys.exit(f"livro {slug} não encontrado")


def problemas(pasta, meta):
    """[(trecho, grave?, aviso)]. Grave = quebra o alinhamento ou falta texto."""
    de, para = lingua(meta["traducao"]["de"]), lingua(meta["idioma"])
    orig, trad, termos, out = originais(pasta), dict(ler(pasta)), glossario(), []
    out += [(n, True, "tradução sem original correspondente") for n in trad.keys() - orig.keys()]
    for n, (texto, _, _) in orig.items():
        if not trad.get(n, "").strip():
            out.append((n, True, "falta traduzir"))
            continue
        a, b = paragrafos(texto), paragrafos(trad[n])
        if len(a) != len(b):
            out.append((n, True, f"{len(a)} parágrafos no original, {len(b)} na tradução"))
        elif [re.match(r"#*", x)[0] for x in a] != [re.match(r"#*", x)[0] for x in b]:
            out.append((n, True, "títulos em lugares diferentes"))
        ta, tb = "\n".join(a), "\n".join(b)
        if ta.count("^[") != tb.count("^["):
            out.append((n, True, f"{ta.count('^[')} notas no original, {tb.count('^[')} na tradução"))
        na, nb = (Counter(re.findall(r"\d+", t)) for t in (ta, tb))
        if na != nb:
            out.append((n, False, "números diferentes: " + ", ".join(sorted((na - nb) + (nb - na)))))
        for i, (x, y) in enumerate(zip(a, b) if len(a) == len(b) else [], 1):
            r = len(y) / len(x)
            if len(x) > 120 and not .7 <= r <= 1.4:
                out.append((n, False, f"parágrafo {i}: {'curto' if r < 1 else 'longo'} demais ({r:.0%} do original)"))
            px, py = re.findall(r"\w{4,}", simples(x)), set(re.findall(r"\w{4,}", simples(y)))
            limite = .75 if {de, para} == {"es", "pt"} else .5
            if len(px) > 12 and sum(w in py for w in px) / len(px) > limite:
                out.append((n, False, f"parágrafo {i}: parece não traduzido"))
        sb = simples(tb)
        for t in termos_em(ta, de, para, termos):
            nome = lista(t[de])[0].rstrip("*")
            if not padrao(lista(t[para])).search(sb):
                out.append((n, False, f"glossário: «{nome}» sem «{' / '.join(lista(t[para]))}»"))
            ruim = padrao(lista((t.get("evitar") or {}).get(para)))
            if ruim and (m := ruim.search(sb)):
                out.append((n, False, f"glossário: «{nome}» traduzido por «{m[0]}», a evitar"))
    return sorted(out)


def conferir(slug):
    pasta, meta = achar(slug)
    ps = problemas(pasta, meta)
    for n, grave, aviso in ps:
        print(f"{'ERRO ' if grave else 'aviso'} trecho {n}: {aviso}")
    graves = sum(g for _, g, _ in ps)
    print(f"{len(originais(pasta))} trechos: {graves} erro(s), {len(ps) - graves} aviso(s)")
    return graves


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dividir")
    d.add_argument("slug")
    d.add_argument("arquivo", nargs="?")
    d.add_argument("--livro")
    c = sub.add_parser("contexto")
    c.add_argument("slug")
    c.add_argument("n", type=int)
    sub.add_parser("conferir").add_argument("slug")
    a = ap.parse_args()
    if a.cmd == "dividir":
        if bool(a.arquivo) == bool(a.livro):
            ap.error("diga o arquivo do original ou --livro")
        dividir(a.slug, a.arquivo, a.livro)
    elif a.cmd == "contexto":
        contexto(a.slug, a.n)
    else:
        sys.exit(1 if conferir(a.slug) else 0)


if __name__ == "__main__":
    main()
