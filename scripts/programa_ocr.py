"""Programa de OCR que roda no navegador (dist/ocr/): um HTML só, com o que a biblioteca já aprendeu.

Junta modelos/ocr/ (app.html, app.js, nucleo.js) com o vocabulário dos livros daqui, os erros que os
revisores já corrigiram (aprendizado/) e a frequência das palavras de cada língua (frequencias.json.gz).
É refeito a cada publicação do site, por construir.py.

Uso isolado:  python scripts/programa_ocr.py [ARQUIVO.html]
"""
import base64
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import aprender  # noqa: E402
from comum import RAIZ, livros  # noqa: E402
from paginas import ler  # noqa: E402

PASTA = RAIZ / "modelos" / "ocr"


def dados():
    """{língua: {f: palavras por frequência, p: pares de palavras, c: confusões de letras, nomes, rev}}"""
    f, p = aprender.DADOS / "correcoes.tsv", aprender.DADOS / "paginas-revisadas.txt"
    linhas = [tuple((x + "\t").split("\t")[:5]) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
    vistas = {tuple(x.split()) for x in p.read_text().splitlines()} if p.exists() else set()
    geral = json.loads(gzip.decompress((PASTA / "frequencias.json.gz").read_bytes()))
    textos, revisados, onde = defaultdict(list), defaultdict(list), {}
    for pasta, meta in livros():
        if meta.get("traducao"):
            continue
        l = onde[pasta.name] = aprender.lingua(meta)
        for n, t in ler(pasta):
            textos[l].append(t)
            if (pasta.name, str(n)) in vistas:
                revisados[l].append(t)
    palavras = lambda t: aprender.PALAVRA.findall(t)
    saida = {}
    for l in ["spa", *geral]:
        freq, pares, maiusculas = Counter(), Counter(), Counter()
        for t in textos[l]:
            ws = palavras(t)
            baixas = [w.lower() for w in ws]
            freq.update(baixas)
            pares.update(zip(baixas, baixas[1:]))
            maiusculas.update(w.lower() for w in ws if w[0].isupper())
        nomes = [w for w, n in maiusculas.items() if n > .8 * freq[w] and freq[w] >= 8]
        for linha in geral.get(l, "").splitlines():
            n, *ws = linha.split(" ")
            freq.update(dict.fromkeys(ws, int(n)))
        daqui = [x for x in linhas if onde.get(x[0]) == l]
        corrigidas = {w.lower() for x in daqui if not x[4] for w in palavras(x[2])}
        desfeitas = {w.lower() for x in daqui if x[4] for w in palavras(x[3])}
        certas = {w.lower() for t in revisados[l] for w in palavras(t)} - corrigidas | desfeitas
        por_n, por_a = defaultdict(list), defaultdict(list)
        for w, n in freq.items():
            if n >= 2:
                por_n[n].append(w)
        for (a, b), n in pares.items():
            if n >= 4:
                por_a[a].append(f"{b}{n}")
        saida[l] = {"f": "\n".join(f"{n} {' '.join(ws)}" for n, ws in sorted(por_n.items(), reverse=True)),
                    "p": "\n".join(f"{a} {' '.join(x)}" for a, x in por_a.items()),
                    "c": [[a, b, n] for (a, b), n in sorted(aprender.confusoes(daqui).items(), key=lambda x: -x[1])],
                    "nomes": " ".join(nomes), "rev": " ".join(sorted(certas))}
    return saida


def construir(destino):
    d = gzip.compress(json.dumps(dados(), ensure_ascii=False).encode("utf-8"), 9, mtime=0)
    pagina = (PASTA / "app.html").read_text(encoding="utf-8")
    for marca, arq in (("__NUCLEO__", "nucleo.js"), ("__APP__", "app.js")):
        pagina = pagina.replace(marca, (PASTA / arq).read_text(encoding="utf-8"))
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(pagina.replace("__DADOS__", base64.b64encode(d).decode()), encoding="utf-8")


if __name__ == "__main__":
    construir(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "dist" / "ocr" / "index.html")
