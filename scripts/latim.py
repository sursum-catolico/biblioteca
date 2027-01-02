"""O latim dentro dos livros: onde está, e o que dizem dele a Vulgata Clementina, o Missal e o Breviário.

- zonas(): trechos da página que estão em latim (cada palavra puxa para um lado; trocar de língua custa).
- passagens(): trechos tirados desses textos, alinhados palavra a palavra, mesmo com muito erro
  de OCR («el capillis eapitis sui tergebal» = et capillis capitis sui tergebat, Luc. 7, 38).

dados/liturgia.txt.gz: Missal e Breviário (ver liturgia.py).
dados/vulgata.txt.gz: Vulgata Clementina, domínio público, de github.com/scrollmapper/bible_databases.
"""
import functools
import gzip
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent.parent / "dados" / "vulgata.txt.gz"
LITURGIA = ARQUIVO.with_name("liturgia.txt.gz")
PAL = re.compile(r"[^\W\d_]+")
SIGLAS = {
    "Genesis": "Gen.", "Exodus": "Exod.", "Leviticus": "Lev.", "Numbers": "Num.", "Deuteronomy": "Deut.",
    "Joshua": "Jos.", "Judges": "Judic.", "Ruth": "Ruth", "I Samuel": "I Reg.", "II Samuel": "II Reg.",
    "I Kings": "III Reg.", "II Kings": "IV Reg.", "I Chronicles": "I Par.", "II Chronicles": "II Par.",
    "Ezra": "I Esdr.", "Nehemiah": "II Esdr.", "Tobit": "Tob.", "Judith": "Judith", "Esther": "Esth.", "Job": "Job",
    "Psalms": "Ps.", "Proverbs": "Prov.", "Ecclesiastes": "Eccles.", "Song of Solomon": "Cant.", "Wisdom": "Sap.",
    "Sirach": "Eccli.", "Isaiah": "Isai.", "Jeremiah": "Jerem.", "Lamentations": "Thren.", "Baruch": "Bar.",
    "Ezekiel": "Ezech.", "Daniel": "Dan.", "Hosea": "Osee", "Joel": "Joel", "Amos": "Amos", "Obadiah": "Abd.",
    "Jonah": "Jon.", "Micah": "Mich.", "Nahum": "Nah.", "Habakkuk": "Hab.", "Zephaniah": "Soph.", "Haggai": "Agg.",
    "Zechariah": "Zach.", "Malachi": "Mal.", "I Maccabees": "I Mach.", "II Maccabees": "II Mach.",
    "Matthew": "Matth.", "Mark": "Marc.", "Luke": "Luc.", "John": "Joan.", "Acts": "Act.", "Romans": "Rom.",
    "I Corinthians": "I Cor.", "II Corinthians": "II Cor.", "Galatians": "Gal.", "Ephesians": "Ephes.",
    "Philippians": "Philipp.", "Colossians": "Coloss.", "I Thessalonians": "I Thess.", "II Thessalonians": "II Thess.",
    "I Timothy": "I Tim.", "II Timothy": "II Tim.", "Titus": "Tit.", "Philemon": "Philem.", "Hebrews": "Hebr.",
    "James": "Jac.", "I Peter": "I Petr.", "II Peter": "II Petr.", "I John": "I Joan.", "II John": "II Joan.",
    "III John": "III Joan.", "Jude": "Judæ", "Revelation of John": "Apoc.",
}
LARGA = str.maketrans({**dict.fromkeys("tlfij1", "l"), **dict.fromkeys("ceo", "e"), **dict.fromkeys("nuhbv", "n")})


def simples(p):
    """Sem acento, minúscula, æ = ae."""
    p = p.lower().replace("æ", "ae").replace("œ", "oe")
    return "".join(c for c in unicodedata.normalize("NFD", p) if not unicodedata.combining(c))


@functools.lru_cache(maxsize=None)
def larga(k):
    """Iguala as letras que o OCR mais confunde: et/el, capitis/eapitis, nobis/uobis."""
    return k.translate(LARGA)


@functools.lru_cache(maxsize=1 << 20)
def distancia(a, b):
    v = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        n = [i]
        for j, y in enumerate(b, 1):
            n.append(min(n[-1] + 1, v[j] + 1, v[j - 1] + (x != y)))
        v = n
    return v[-1]


@functools.lru_cache(maxsize=1 << 20)
def pontos(a, b):
    if a == b:
        return 3 if len(a) > 2 else 2
    if larga(a) == larga(b):
        return 2 if len(a) > 3 else 1
    if abs(len(a) - len(b)) > 2 or min(len(a), len(b)) < 3:
        return -2
    return 1 if distancia(a, b) <= max(1, max(len(a), len(b)) // 3) else -2


class Vulgata:
    def __init__(self, arquivo=ARQUIVO):
        self.palavras, self.chaves, self.ref, livro = [], [], [], None
        for linha in gzip.open(arquivo, "rt", encoding="utf-8"):
            if linha.startswith("### "):
                livro = SIGLAS.get(linha[4:].strip())
            m = re.match(r"\[(\d+):(\d+)\] (.*)", linha)
            if m and livro:
                for w in PAL.findall(m[3]):
                    self.palavras.append(w)
                    self.chaves.append(simples(w))
                    self.ref.append((livro, int(m[1]), int(m[2])))
        self.biblia = len(self.palavras)           # daqui em diante é liturgia
        titulo = ""
        for linha in gzip.open(LITURGIA, "rt", encoding="utf-8") if LITURGIA.exists() else ():
            if linha.startswith("### "):
                titulo = linha[4:].strip().rstrip(".")
                continue
            ws = PAL.findall(linha)
            self.palavras += ws + ["§"]            # «§»: nada passa de um texto para o outro
            self.chaves += [simples(w) for w in ws] + ["§"]
            self.ref += [titulo] * (len(ws) + 1)
        self.conta = Counter(w.lower() for w in self.palavras)
        self.maiusculas = Counter(w.lower() for w in self.palavras if w[0].isupper())
        self.formas = set(self.chaves)
        self.indice = defaultdict(list)
        ls = [larga(k) for k in self.chaves]
        for j in range(len(ls) - 2):
            self.indice[ls[j], ls[j + 1], ls[j + 2]].append(j)

    def citar(self, j):
        r = self.ref[j]
        return r if isinstance(r, str) else f"Vulgata, {r[0]} {r[1]}, {r[2]}"

    def com_ae(self, w):
        """tue -> tuæ, quesumus -> quæsumus: o «æ» que o OCR lê como «e»."""
        k = w.lower()
        cands = [k[:i] + "æ" + k[i + 1:] for i, c in enumerate(k) if c == "e"]
        melhor = max(cands, key=lambda c: self.conta[c], default=k)
        if self.conta[melhor] <= 5 * self.conta[k]:
            return w
        return melhor[:1].upper() + melhor[1:] if w[:1].isupper() else melhor

    def passagens(self, chaves):
        """[(pontos, {índice nosso: índice na Vulgata})], sem sobreposição, das mais seguras para as menos."""
        ls = [larga(k) for k in chaves]
        abertas, cadeias = [], []
        for i in range(len(ls) - 2):
            for j in self.indice.get((ls[i], ls[i + 1], ls[i + 2]), ())[:150]:
                for c in reversed(abertas[-400:]):
                    di, dj = i - c[-1][0], j - c[-1][1]
                    if 0 < di <= 15 and 0 < dj <= 20 and abs(di - dj) <= 6:
                        c.append((i, j))
                        break
                else:
                    abertas.append([(i, j)])
            if i % 50 == 0:
                cadeias += [c for c in abertas if i - c[-1][0] > 15 and len(c) >= 2]
                abertas = [c for c in abertas if i - c[-1][0] <= 15]
        cadeias += [c for c in abertas if len(c) >= 2]
        achadas = [r for r in (self.alinhar(chaves, c) for c in cadeias) if r]
        # em empate, a Bíblia: as antífonas quase sempre são dela
        achadas.sort(key=lambda r: -r[0] * (1.15 if next(iter(r[1].values())) < self.biblia else 1))
        usadas, boas = set(), []
        for p, mapa in achadas:
            livre = {i: j for i, j in mapa.items() if i not in usadas}
            if len(livre) < .8 * len(mapa):
                continue
            usadas |= set(range(min(mapa), max(mapa) + 1))
            boas.append((p, livre))
        return boas

    def alinhar(self, chaves, cadeia):
        """Alinhamento local (Smith-Waterman, numa faixa em torno da cadeia)."""
        i0, i1 = max(0, cadeia[0][0] - 40), min(len(chaves), cadeia[-1][0] + 43)
        ds = [j - i for i, j in cadeia]
        lo, hi = min(ds) - 8, max(ds) + 8
        linha, volta, melhor, onde = {}, {}, 0, None
        for i in range(i0, i1):
            nova = {}
            for j in range(max(0, i + lo), min(len(self.chaves), i + hi + 1)):
                s = pontos(chaves[i], self.chaves[j])
                a, b, c = linha.get(j - 1, 0) + s, linha.get(j, 0) - 2, nova.get(j - 1, 0) - 2
                m = max(a, b, c)
                if m <= 0:
                    continue
                nova[j] = m
                volta[i, j] = 0 if m == a else 1 if m == b else 2
                if m > melhor:
                    melhor, onde = m, (i, j)
            linha = nova
        if melhor < 14:
            return None
        mapa, iguais = {}, 0
        i, j = onde
        while (i, j) in volta:
            v = volta[i, j]
            if v == 0:
                mapa[i] = j
                iguais += chaves[i] == self.chaves[j] and len(chaves[i]) > 2
                i, j = i - 1, j - 1
            elif v == 1:
                i -= 1
            else:
                j -= 1
        return (melhor, mapa) if iguais >= 4 else None


@functools.lru_cache(maxsize=1)
def vulgata():
    return Vulgata()


def zonas(palavras, latim, vernaculo, certas=()):
    """[True se a palavra está em trecho de latim]. latim(k), vernaculo(k): a palavra existe nessa língua?
    certas = índices que já se sabe serem latim (passagens da Vulgata)."""
    troca, certas = 4.0, set(certas)
    v = [0.0, -1.0]                                # vernáculo, latim
    passos = []
    for i, w in enumerate(palavras):
        k = w.lower()
        la, ve = latim(k), vernaculo(k)
        e = 20 if i in certas else 1.5 if la and not ve else -1.5 if ve and not la else 0
        if len(k) <= 2 and i not in certas:
            e /= 2
        a, b = v
        de0 = (a, 0) if a >= b - troca else (b - troca, 1)
        de1 = (b, 1) if b >= a - troca else (a - troca, 0)
        passos.append((de0[1], de1[1]))
        v = [de0[0] - e / 2, de1[0] + e / 2]
    estado, saida = int(v[1] > v[0]), []
    for p in reversed(passos):
        saida.append(bool(estado))
        estado = p[estado]
    return saida[::-1]
