"""Monta dados/liturgia.txt.gz: o latim do Missal e do Breviário tradicionais, para conferir o OCR (latim.py).

Fonte: textos do projeto Divinum Officium (github.com/DivinumOfficium/divinum-officium, licença MIT,
"Copyright (c) 2026 Divinum Officium"; aviso completo em dados/LEIA-ME.md).

Entram as orações, antífonas e hinos, e as lições tiradas dos Padres da Igreja. Ficam de fora a Bíblia
(já está na Vulgata) e as vidas de santos.

    python scripts/liturgia.py PASTA_DO_DIVINUM_OFFICIUM     só para refazer o arquivo
"""
import gzip
import re
import sys
import unicodedata
from pathlib import Path

SAIDA = Path(__file__).resolve().parent.parent / "dados" / "liturgia.txt.gz"
PROPRIAS = re.compile(r"Oratio|Secreta|Postcommunio|Introitus|Graduale|Tractus|Offertorium|Communio|Sequentia|Prefatio|"
                      r"Super populum|Ant|Hymnus|Responsory|Versum|Invit|Benedictio|Commemoratio|Capitulum")
BIBLIA = re.compile(r"(Lectio|De (libro|Actibus|Epistola|Propheta|Parabolis)|Incipit)\b|!\w[\w ]* \d+[:,]\d")
FINAIS = {
    "Per Dominum": "Per Dominum nostrum Jesum Christum Filium tuum, qui tecum vivit et regnat in unitate Spiritus Sancti "
                   "Deus, per omnia sæcula sæculorum. Amen.",
    "Per eumdem": "Per eumdem Dominum nostrum Jesum Christum Filium tuum, qui tecum vivit et regnat in unitate ejusdem "
                  "Spiritus Sancti Deus, per omnia sæcula sæculorum. Amen.",
    "Qui vivis": "Qui vivis et regnas cum Deo Patre in unitate Spiritus Sancti Deus, per omnia sæcula sæculorum. Amen.",
    "Qui tecum": "Qui tecum vivit et regnat in unitate Spiritus Sancti Deus, per omnia sæcula sæculorum. Amen.",
}


def sem_acento(t):
    """Tira os acentos de leitura; ficam æ e œ."""
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)))


def limpar(linhas):
    saida = []
    for x in linhas:
        x = x.strip()
        if not x or x[0] in "@$&!_#(;{[":
            continue
        x = re.sub(r"^([vVrR]\.|[RV]\.br\.|Ant\.)\s*", "", x)
        x = re.sub(r";;.*$|\([^)]*\)|\{[^}]*\}|/:.*?:/", " ", x)
        x = re.sub(r"[*†‡+~]|\bN\.", " ", x)
        saida.append(x)
    return re.sub(r"\s+", " ", sem_acento(" ".join(saida))).strip()


def secoes(arquivo):
    nome, linhas = None, []
    for x in arquivo.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"\[([^\]]+)\]", x)
        if m:
            if nome:
                yield nome, linhas
            nome, linhas = m[1], []
        else:
            linhas.append(x)
    if nome:
        yield nome, linhas


def principal(base):
    base, vistos, saida = Path(base) / "web" / "www", set(), []

    def por(titulo, texto):
        chave = re.sub(r"\W+", " ", texto.lower()).strip()
        if len(chave.split()) >= 5 and chave not in vistos:
            vistos.add(chave)
            saida.append(f"### {titulo}\n{texto}\n")

    for t in FINAIS.values():
        por("Missale Romanum, conclusio", t)
    for livro, pasta in (("Missale", "missa"), ("Breviarium", "horas")):
        for parte in ("Sancti", "Tempora", "Commune"):
            for f in sorted((base / pasta / "Latin" / parte).glob("*.txt")):
                ss = list(secoes(f))
                oficio = limpar(next((l for n, l in ss if n == "Officium"), [])) or parte
                oficio = oficio if len(oficio) <= 48 else oficio[:48].rsplit(" ", 1)[0] + "…"
                padre = ""
                for n, linhas in ss:
                    if n.startswith("Lectio") and pasta == "horas":
                        # homilia ou sermão: a atribuição vem na 1.ª lição e vale para as seguintes
                        for i, x in enumerate(linhas):
                            m = re.match(r"(?:Homil[ií]a|Sermo|Ex (?:Lib|Ser|Tra|Hom|Com|Exp|Epi)\w*|De (?:Serm|Hom|Exp)\w*) .*", x)
                            if m:
                                padre, linhas = re.sub(r"\s+", " ", sem_acento(x)).strip()[:60], linhas[i + 1:]
                                break
                        else:
                            # leitura da Bíblia (já está na Vulgata) ou lição nova: não é do mesmo padre
                            if not re.fullmatch(r"Lectio(2|3|5|6|8|9)", n) or any(BIBLIA.match(sem_acento(x)) for x in linhas):
                                padre = ""
                        if padre:
                            por(f"Breviarium, {padre}", limpar(linhas))
                    elif PROPRIAS.match(n):
                        por(f"{livro}, {oficio}", limpar(linhas))
    SAIDA.write_bytes(gzip.compress("".join(saida).encode("utf-8"), 9, mtime=0))
    print(len(saida), "textos,", sum(len(x.split()) for x in saida), "palavras,", SAIDA.stat().st_size, "bytes")


if __name__ == "__main__":
    principal(sys.argv[1])
