"""Compara um livro com outra edição da mesma obra (testemunho) e usa-a para tirar dúvidas do OCR.

As duas edições foram lidas pelo OCR em separado, e raramente erram a mesma letra no mesmo lugar:
  - a outra edição traz a mesma palavra (sem contar acento e grafia antiga): a dúvida cai;
  - traz outra, e é palavra conhecida: vira sugestão, com a leitura da outra edição.
Nada é trocado no texto. Edições podem ter palavras diferentes de propósito.

Teste feito com janeiro do Año Cristiano (1864 x Madri, 1818): ver testemunhos/LEIA-ME.md.
"""
import bisect
import difflib
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

N = 4                # palavras seguidas que servem de âncora
PAL = re.compile(r"[^\W\d_]+")


def dobrar(p):
    """Chave de comparação: sem acento e com a grafia antiga igualada à nova (dexar/dejar, quando/cuando)."""
    p = p.lower()
    p = p.replace("ñ", "\0")
    p = "".join(c for c in unicodedata.normalize("NFD", p) if not unicodedata.combining(c)).replace("\0", "ñ")
    for a, b in (("ph", "f"), ("th", "t"), ("ch", "\1"), ("qua", "cua"), ("quo", "cuo"), ("æ", "ae"), ("œ", "oe"),
                 ("ss", "s"), ("mm", "m"), ("x", "j"), ("ge", "je"), ("gi", "ji"), ("ze", "ce"), ("zi", "ci"), ("v", "b")):
        p = p.replace(a, b)
    p = re.sub(r"^(y)(?=[^aeiou]|$)", "i", p)
    p = re.sub(r"y$|y(?=[^aeiou])", "i", p)
    return p


def palavras_testemunho(texto):
    """Palavras da outra edição, com as divididas no fim da linha juntas."""
    texto = re.sub(r"([^\W\d_])[-=¬]\s*\n\s*(?=[^\W\d_])", r"\1", texto)
    return PAL.findall(texto)


def alinhar(a, b):
    """{índice em a: [índices em b]} entre duas listas de chaves. Âncoras: grupos de N palavras que só
    aparecem uma vez em cada lado, na mesma ordem; entre elas, difflib."""
    def unicos(x):
        g = [tuple(x[i:i + N]) for i in range(len(x) - N + 1)]
        c = Counter(g)
        return {k: i for i, k in enumerate(g) if c[k] == 1}
    ua, ub = unicos(a), unicos(b)
    pares = sorted((i, ub[k]) for k, i in ua.items() if k in ub)
    # maior sequência crescente: joga fora as âncoras fora de ordem
    fins, ids, ant = [], [], [-1] * len(pares)
    for k, (_, j) in enumerate(pares):
        p = bisect.bisect_left(fins, j)
        fins[p:p + 1] = [j]
        ids[p:p + 1] = [k]
        ant[k] = ids[p - 1] if p else -1
    k, cadeia = ids[-1] if ids else -1, []
    while k >= 0:
        cadeia.append(pares[k])
        k = ant[k]
    cadeia.reverse()
    mapa = {}
    for i, j in cadeia:
        for d in range(N):
            mapa[i + d] = [j + d]
    ai = bj = 0
    for i, j in cadeia + [(len(a), len(b))]:
        if i > ai and j > bj and i - ai < 400 and j - bj < 400:
            for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a[ai:i], b[bj:j], autojunk=False).get_opcodes():
                if t == "equal" or t == "replace" and i2 - i1 == j2 - j1:
                    for d in range(i2 - i1):
                        mapa[ai + i1 + d] = [bj + j1 + d]
                elif t == "replace" and i2 - i1 <= 3 and j2 - j1 <= 4:
                    for d in range(i1, i2):
                        mapa[ai + d] = (list(range(bj + j1, bj + j2)), i2 - i1)
        ai, bj = max(ai, i + N), max(bj, j + N)
    return mapa


def sem_til(p):
    return "".join(c for c in unicodedata.normalize("NFD", p.lower()) if not unicodedata.combining(c))


def distancia(a, b):
    v = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        n = [i]
        for j, y in enumerate(b, 1):
            n.append(min(n[-1] + 1, v[j] + 1, v[j - 1] + (x != y)))
        v = n
    return v[-1]


def recompor(velha, nova):
    return nova.upper() if len(velha) > 1 and velha.isupper() else nova[:1].upper() + nova[1:] if velha[:1].isupper() else nova


class Testemunho:
    def __init__(self, paginas, texto, freq, conhece):
        """paginas = [(n, texto)]; freq = palavras dos nossos livros; conhece(p) = está no dicionário?"""
        self.freq, self.conhece = freq, conhece
        maiusculas = Counter(m[0].lower() for _, t in paginas for m in PAL.finditer(t) if m[0][0].isupper())
        aqui = Counter(m[0].lower() for _, t in paginas for m in PAL.finditer(t))
        self.nomes = {w for w, n in maiusculas.items() if n > .8 * aqui[w] and n >= 3}
        self.grafia = {}                      # chave -> a forma mais usada nos nossos livros
        for w, _ in sorted(freq.items(), key=lambda x: x[1]):
            self.grafia[dobrar(w)] = w
        self.nossas = [(n, m.start(), m[0]) for n, t in paginas for m in PAL.finditer(t)]
        self.delas = palavras_testemunho(texto)
        self.a, self.b = [dobrar(x[2]) for x in self.nossas], [dobrar(w) for w in self.delas]
        self.mapa = alinhar(self.a, self.b)
        self.onde = {(n, ini): i for i, (n, ini, _) in enumerate(self.nossas)}

    def boa(self, w):
        return self.conhece(w) or self.freq[w] >= 15

    def existe(self, w):
        """A palavra existe, na grafia de hoje ou na antiga (acepcion = acepción, pareceria = parecería)?"""
        return self.boa(w) or any(self.conhece(re.sub(a, b, w)) for a, b in (
            (r"([cs])ion$", r"\1ión"), (r"ia(s|n|mos)?$", r"ía\1"), (r"ais$", "áis"), (r"eis$", "éis")))

    def firme(self, i):
        """As palavras em volta batem? Sem isso, o alinhamento não prova nada."""
        viz = [k for k in (i - 3, i - 2, i - 1, i + 1, i + 2, i + 3) if 0 <= k < len(self.a)]
        return sum(isinstance(self.mapa.get(k), list) and self.a[k] == self.b[self.mapa[k][0]] for k in viz) >= 3

    def julgar(self, i, duvidosa=True):
        """O que a outra edição diz da palavra i:
        ("confirma", "", leitura)          as duas edições trazem a mesma palavra
        ("sugere", correção, leitura)      a nossa não existe, e a dela existe
        ("consulta", correção, leitura)    as duas existem: o revisor olha a imagem
        ("acento", "", leitura)            só o acento é diferente
        None                               não há trecho correspondente"""
        m = self.mapa.get(i)
        if m is None or not self.firme(i):
            return None
        w = self.nossas[i][2]
        existe = self.existe(w.lower())
        if isinstance(m, tuple):              # uma palavra nossa por duas dela: coladas
            js, k = m
            lida = " ".join(self.delas[j] for j in js)
            if k == 1 and len(js) == 2 and "".join(self.b[j] for j in js) == self.a[i] and not existe:
                duas = [self.grafia.get(self.b[j], "") for j in js]
                if all(self.boa(x) for x in duas):
                    duas = [d[:1].upper() + d[1:] if d in self.nomes or k == 0 and w[:1].isupper() else d
                            for k, d in enumerate(duas)]
                    return "sugere", " ".join(duas), lida
            return None
        lida = self.delas[m[0]]
        chave = self.b[m[0]]
        c = self.grafia.get(chave, "")
        if self.a[i] == chave:
            if sem_til(w) == sem_til(lida) and w.lower() != lida.lower() and existe:
                return "acento", "", lida     # as letras conferem, mas o acento não: a dúvida continua
            if existe or w.lower() == lida.lower():
                return "confirma", "", lida
            return ("sugere", recompor(w, c), lida) if self.boa(c) and c != w.lower() else None   # só o acento
        perto = distancia(self.a[i], chave)
        if perto > max(1, len(self.a[i]) // 2):
            return None                       # outra palavra mesmo: as edições diferem ali
        if not existe and c and self.boa(c):
            return "sugere", recompor(w, c), lida
        if duvidosa and len(lida) > 1 and self.boa(c):
            return "consulta", recompor(w, c), lida
        return None
