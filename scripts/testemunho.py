"""Tira dúvidas do OCR com outras edições do mesmo livro (testemunhas), para a página "Revisar".

livros/<slug>/edicoes.yml lista as outras edições no archive.org. Cada uma foi impressa e lida pelo OCR
em separado, e raramente erra a mesma letra no mesmo lugar:
  - outra edição traz a mesma palavra: a dúvida cai;
  - traz outra, que é palavra conhecida: vira sugestão, com a leitura da outra edição.
Nada é trocado no texto: quem decide é o revisor, com a imagem. Edições podem ter palavras diferentes.

Um item com "mesmo_escaneamento: true" é outra leitura da mesma imagem: repete erros nossos («cn», «noslres»),
então só sugere, nunca derruba uma dúvida. "so_confirma: true": livro de grafia modernizada, em que a outra
edição não serve para sugerir. "s_longo: true": edição antiga, com o «s» longo lido como «f».

O latim é tratado à parte (scripts/latim.py): a página diz que trechos estão em latim, e o que vem da
Bíblia, do Missal ou do Breviário é conferido com eles, com a citação.

O resultado vai para livros/<slug>/edicoes.json (usado por construir.py), e só é refeito se o livro mudou.
Livro sem edicoes.yml: procura no archive.org, mede quanto cada achado coincide com o livro e grava os bons.
Para não procurar: um edicoes.yml com "edicoes: []".

    python scripts/testemunho.py                 todos os livros (o que roda a cada publicação)
    python scripts/testemunho.py SLUG …          só estes
    python scripts/testemunho.py --procurar SLUG procura de novo outras edições
    python scripts/testemunho.py --medir SLUG …  compara com o que os revisores corrigiram
"""
import bisect
import difflib
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import latim  # noqa: E402

N = 4                # palavras seguidas que servem de âncora
PAL = re.compile(r"[^\W\d_]+")
CORTADA = re.compile(r"([^\W\d_]+)[-¬][ \t]*\n\s*([^\W\d_]+)|[^\W\d_]+")     # inclui a dividida no fim da linha
# acentos que o original pode ter mesmo: «suspírase», «dejáre», «necessàriamente», «entêrro»
ACENTO_ANTIGO = re.compile(r"[áéíóú][a-zñ]*(me|te|se|le|lo|la|les|los|las|nos)$|[áéí]re[ns]?$|[êôàèìòù]")
ARQUIVO = "edicoes.json"
LISTA = "edicoes.yml"
VERSAO = 7           # mudar quando as regras mudarem, para refazer tudo
ARCHIVE = "https://archive.org/"


def dobrar(p, s_longo=False):
    """Chave de comparação: sem acento e com a grafia antiga igualada à nova (dexar/dejar, quando/cuando)."""
    p = p.lower()
    p = p.replace("ñ", "\0")
    p = "".join(c for c in unicodedata.normalize("NFD", p) if not unicodedata.combining(c)).replace("\0", "ñ")
    for a, b in (("ph", "f"), ("th", "t"), ("ch", "\1"), ("qua", "cua"), ("quo", "cuo"), ("æ", "ae"), ("œ", "oe"),
                 ("ss", "s"), ("mm", "m"), ("x", "j"), ("ge", "je"), ("gi", "ji"), ("ze", "ce"), ("zi", "ci"), ("v", "b")):
        p = p.replace(a, b)
    if s_longo:                           # português antigo, com o «s» longo lido como «f»
        p = re.sub(r"(.)\1", r"\1", p.replace("f", "s").replace("z", "s").replace("y", "i"))
        p = re.sub(r"^h(?=um)|(?<=[aeiou])h(?=[aeiou])", "", p)
        p = re.sub(r"am$|aõ$", "ao", p)
    p = re.sub(r"^(y)(?=[^aeiou]|$)", "i", p)
    p = re.sub(r"y$|y(?=[^aeiou])", "i", p)
    return p


def grafia_antiga(k):
    """Chave mais larga: esplicar/explicar, esceso/exceso, humilmente…"""
    return re.sub(r"j(?=[^aeiou])", "s", k).replace("h", "").replace("sc", "s")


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
    def __init__(self, paginas, texto, freq, conhece, s_longo=False):
        """paginas = [(n, texto)]; freq = palavras dos nossos livros; conhece(p) = está no dicionário?"""
        self.freq, self.conhece = freq, conhece
        maiusculas = Counter(m[0].lower() for _, t in paginas for m in PAL.finditer(t) if m[0][0].isupper())
        aqui = Counter(m[0].lower() for _, t in paginas for m in PAL.finditer(t))
        self.nomes = {w for w, n in maiusculas.items() if n > .8 * aqui[w] and n >= 3}
        self.grafia = {}                      # chave -> a forma mais usada nos nossos livros
        for w, _ in sorted(freq.items(), key=lambda x: x[1]):
            self.grafia[dobrar(w, s_longo)] = w
        self.nossas, self.onde = [], {}
        for n, t in paginas:
            for m in CORTADA.finditer(t):
                self.onde[n, m.start()] = len(self.nossas)
                if m[1]:
                    self.onde[n, m.start(2)] = len(self.nossas)
                self.nossas.append((n, m.start(), (m[1] + m[2]) if m[1] else m[0], bool(m[1])))
        self.delas = palavras_testemunho(texto)
        v = latim.vulgata()                   # latim que não aparece certo em nenhum livro nosso
        for w in set(self.delas):
            if w.lower() in v.conta:
                self.grafia.setdefault(dobrar(w, s_longo), w.lower())
        self.a, self.b = [dobrar(x[2], s_longo) for x in self.nossas], [dobrar(w, s_longo) for w in self.delas]
        self.mapa = alinhar(self.a, self.b)

    def boa(self, w):
        return self.conhece(w) or self.freq[w] >= (15 if len(w) > 3 else 3000)     # «cn» aparece muito, e é erro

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
            if re.search(r"[a-zà-ÿ][A-ZÀ-Þ]", w):      # «KanT», «GocvEL»: maiúscula no meio é erro
                certo = not re.search(r"[a-zà-ÿ][A-ZÀ-Þ]", lida) and self.boa(c)
                return ("sugere", recompor(w[:1], c), lida) if certo else None
            if sem_til(w) == sem_til(lida) and w.lower() != lida.lower() and existe:
                return "acento", "", lida     # as letras conferem, mas o acento não: a dúvida continua
            if existe or w.lower() == lida.lower():
                return "confirma", "", lida
            # só o acento muda: é sujeira da imagem («ciertá») se a nossa forma quase não aparece; se
            # aparece, é a grafia do livro («êle», «fé»). Se mudam letras, é grafia antiga («hereges»)
            sujeira = sem_til(w) == sem_til(c) and self.freq[c] >= 20 * max(1, self.freq[w.lower()]) >= 20
            if ACENTO_ANTIGO.search(w.lower()) and not ACENTO_ANTIGO.search(c):
                return None
            return ("sugere", recompor(w, c), lida) if sujeira and self.boa(c) and self.freq[w.lower()] <= 2 else None
        if grafia_antiga(self.a[i]) == grafia_antiga(chave):
            return None                       # «esplicar» / «explicar»: cada edição com a sua grafia
        if len(w) == 1 and not duvidosa and (w, c) != ("v", "y"):
            return None
        perto = distancia(self.a[i], chave)
        if perto > max(1, len(self.a[i]) // 2):
            return None                       # outra palavra mesmo: as edições diferem ali
        if not existe and c and self.boa(c):
            return "sugere", recompor(w, c), lida
        if duvidosa and len(lida) > 1 and self.boa(c):
            return "consulta", recompor(w, c), lida
        return None


# ---------- o que se sabe das línguas ----------

def hunspell(palavras, dicionario):
    """As que estão no dicionário; nenhuma, se ele não estiver instalado."""
    ps = sorted(palavras)
    r = subprocess.run(["hunspell", "-i", "utf-8", "-l", "-d", str(dicionario)], input="\n".join(ps) + "\n",
                       capture_output=True, text=True)
    if r.returncode:
        print(f"  aviso: dicionário {dicionario} não encontrado")
        return set()
    return set(ps) - set(r.stdout.split())


class Lingua:
    """Palavras de todos os livros de uma língua, mais os dicionários dela e de latim (DIC_LATIM, sem extensão)."""

    def __init__(self, lingua, textos):
        import aprender
        self.freq = Counter(w.lower() for t in textos for w in PAL.findall(t))
        self.vernaculo = hunspell(self.freq, aprender.DICIONARIOS.get(lingua))
        la = os.environ.get("DIC_LATIM")
        self.latim = hunspell(self.freq, la) if la else set()

    def conhece(self, w):
        return w in self.vernaculo or self.em_latim(w)

    def em_latim(self, w):
        return w in self.latim or latim.simples(w) in latim.vulgata().formas


def linguas(livros_):
    import aprender
    from paginas import ler
    textos = {}
    for pasta, meta in livros_:
        if serve(pasta, meta):
            textos.setdefault(aprender.lingua(meta), []).extend(t for _, t in ler(pasta))
    return {l: Lingua(l, ts) for l, ts in textos.items() if l in aprender.DICIONARIOS}


def serve(pasta, meta):
    return not meta.get("traducao") and meta.get("publicar") is not False and (pasta / "paginas").is_dir()


# ---------- archive.org ----------

def baixar(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "biblioteca (sursum-catolico.github.io)"})
    for vez in range(3):
        try:
            with urllib.request.urlopen(pedido, timeout=90) as r:
                return r.read().decode("utf-8", "replace")
        except OSError:
            if vez == 2:
                raise
            time.sleep(5 * (vez + 1))


def texto_edicao(ed):
    """Texto do OCR do archive.org. BASE_EDICOES: pasta local com os arquivos já baixados (para testes)."""
    nome = ed.get("arquivo") or ed["archive"] + "_djvu.txt"
    local = os.environ.get("BASE_EDICOES")
    if local:
        return (Path(local) / ed["archive"] / nome).read_text(encoding="utf-8", errors="replace")
    return baixar(f"{ARCHIVE}download/{ed['archive']}/{urllib.parse.quote(nome)}")


def grupos(palavras):
    return {tuple(palavras[i:i + 5]) for i in range(len(palavras) - 4)}


def coincide(paginas, texto):
    """Parte do nosso livro (grupos de 5 palavras) que aparece igual no outro texto."""
    a = grupos([dobrar(w) for _, t in paginas for w in PAL.findall(t)])
    return len(a & grupos([dobrar(w) for w in palavras_testemunho(texto)])) / max(1, len(a))


def erros_em_comum(t):
    """Dos nossos erros de leitura claros (não existe, e a uma letra parecida há palavra comum: «monaslerio»),
    quantos o outro texto traz iguais? Muitos = mesmo escaneamento. 1.0 se há poucos para saber."""
    from confianca import TROCAS
    n = iguais = 0
    for i, (_, _, w, _) in enumerate(t.nossas):
        m = t.mapa.get(i)
        if not w.islower() or len(w) < 5 or t.freq[w] > 2 or not isinstance(m, list) or t.existe(w) or not t.firme(i):
            continue
        if any(t.freq[w[:k] + b + w[k + len(a):]] >= 30 for a, b in TROCAS for k in range(len(w)) if w.startswith(a, k)):
            n += 1
            iguais += t.delas[m[0]].lower() == w
    return iguais / n if n >= 20 else 1.0


def procurar(pasta, meta, paginas, lingua, minimo=.25):
    """Procura no archive.org outras edições e devolve as que coincidem com o livro."""
    vazias = {"de", "del", "la", "las", "los", "el", "y", "e", "o", "a", "do", "da", "dos", "das", "para", "parte", "tomo"}
    limpa = lambda x: [w for w in PAL.findall(sem_til(re.sub(r"\(.*?\)", "", str(x)))) if w not in vazias and len(w) > 1]
    titulo = limpa(re.split(r" [—–:] ", str(meta.get("titulo", "")))[0])[:5]
    autor = [w for w in limpa(str(meta.get("autor", "")).split(",")[0]) if len(w) > 2]
    if not titulo:
        return []
    busca = f"mediatype:texts AND title:({' '.join(titulo)})" + (f" AND (creator:({autor[-1]}) OR title:({autor[-1]}))" if autor else "")
    url = ARCHIVE + "advancedsearch.php?" + urllib.parse.urlencode(
        {"q": busca, "fl[]": ["identifier", "title", "date"], "rows": 25, "output": "json"}, doseq=True)
    achados = []
    for doc in json.loads(baixar(url))["response"]["docs"]:
        ident = doc["identifier"]
        if ident in str(meta.get("fonte_url", "")) + str(meta.get("edicao_origem", "")):
            continue
        try:
            arqs = [f["name"] for f in json.loads(baixar(f"{ARCHIVE}metadata/{ident}")).get("files", [])
                    if f["name"].endswith("_djvu.txt")]
        except (OSError, ValueError):
            continue
        for arq in arqs[:16]:
            ed = {"nome": str(doc.get("date", ""))[:4] or ident, "archive": ident, "arquivo": arq}
            try:
                texto = texto_edicao(ed)
            except OSError:
                continue
            c = coincide(paginas, texto)
            if c < minimo:
                continue
            t = Testemunho(paginas, texto, lingua.freq, lingua.conhece)
            ed["coincide"] = round(c, 2)
            if erros_em_comum(t) > .03:      # edições independentes: até 0,01; mesma imagem: 0,05 ou mais
                ed["mesmo_escaneamento"] = True
            achados.append(ed)
    achados.sort(key=lambda e: (e.get("mesmo_escaneamento", False), -e["coincide"]))
    return [e for e in achados if not e.get("mesmo_escaneamento")][:3] + [e for e in achados if e.get("mesmo_escaneamento")][:1]


def gravar_lista(pasta, edicoes, nota):
    import yaml
    (pasta / LISTA).write_text(f"# {nota} Ver scripts/testemunho.py.\n" +
                               yaml.safe_dump({"edicoes": edicoes}, allow_unicode=True, sort_keys=False), encoding="utf-8")


# ---------- veredito: junta as edições ----------

def veredito(i, testemunhas, duvidosa):
    """testemunhas = [(Testemunho, é o mesmo escaneamento?)]
    ("ok",) | ("sug", correção, [[nº da edição, leitura]]) | None"""
    rs = [(k, t.julgar(i, duvidosa), mesma) for k, (t, mesma) in enumerate(testemunhas)]
    rs = [(k, r, mesma) for k, r, mesma in rs if r]
    sugere = [(k, r) for k, r, mesma in rs if r[0] == "sugere" or r[0] == "consulta" and not mesma]
    if any(r[0] == "confirma" and not mesma for _, r, mesma in rs):
        # uma edição confirma e outra corrige: só a palavra que existe fica confirmada
        existe = testemunhas[0][0].existe(testemunhas[0][0].nossas[i][2].lower())
        return ("ok",) if existe or not sugere else None
    if not sugere:
        return None
    votos = Counter()
    for _, r in sugere:
        votos[r[1]] += 1.5 if r[0] == "sugere" else 1
    certa = votos.most_common(1)[0][0]
    return "sug", certa, [[k, r[2]] for k, r in sugere if r[1] == certa]


VARIANTES = (("h", ""), ("oe", "ae"), ("y", "i"), ("ci", "ti"), ("mpt", "mt"), ("ii", "i"), ("quu", "cu"), ("j", "i"))


class Latim:
    """O latim de um livro: zonas e passagens da Vulgata, pela numeração de Testemunho.nossas."""

    def __init__(self, t0, lingua):
        self.t0, self.lingua, self.v = t0, lingua, latim.vulgata()
        self.chaves = [latim.simples(x[2]) for x in t0.nossas]
        self.mapa = {}
        for _, m in self.v.passagens(self.chaves):
            self.mapa.update(m)
        self.zona = latim.zonas([x[2] for x in t0.nossas], lingua.em_latim,
                                lambda k: k in lingua.vernaculo, self.mapa)

    def certo(self, i):
        """A palavra existe em latim (como está, sem ser «tue» por «tuæ»)?"""
        w = self.t0.nossas[i][2]
        return self.lingua.em_latim(w.lower()) and self.v.com_ae(w) == w

    def vulgata(self, i, duvidosa):
        """Como veredito(): ("ok",) | ("sug", correção, [["Vulgata, Luc. 7, 38", leitura]]) | None"""
        return self.da_epoca(self.coladas(i) or self.uma(i, duvidosa))

    def coladas(self, i):
        """«sageneemissee» = sagenæ missæ: entre as vizinhas cabem duas ou três palavras, e juntas dão a nossa."""
        a, b, k = self.mapa.get(i - 1), self.mapa.get(i + 1), self.chaves[i]
        if a is None or b is None or not 2 <= b - a - 1 <= 3 or len(k) < 5 or self.certo(i):
            return None
        meio = range(a + 1, b)
        junto = "".join(self.v.chaves[j] for j in meio)
        if "§" in junto or distancia(k, junto) > len(junto) // 4 or self.vizinhas(i) < 3:
            return None
        lidas = [self.v.palavras[j] for j in meio]
        novas = [x if self.nome(x) else x.lower() for x in lidas]
        return "sug", " ".join([recompor(self.t0.nossas[i][2][:1], novas[0]), *novas[1:]]), [[self.v.citar(a + 1), " ".join(lidas)]]

    @staticmethod
    def da_epoca(v):
        """As edições dos séculos XVIII e XIX imprimem cœlum e cæteri, e não cælum e ceteri."""
        if v and v[0] == "sug":
            return "sug", re.sub(r"\b([Cc])eter(?=[aiou])", r"\1æter", re.sub(r"\b([Cc])æl(?=[ieou])", r"\1œl", v[1])), v[2]
        return v

    def vizinhas(self, i):
        return sum(latim.pontos(self.chaves[k], self.v.chaves[self.mapa[k]]) > 0
                   for k in (i - 3, i - 2, i - 1, i + 1, i + 2, i + 3) if k in self.mapa)

    def uma(self, i, duvidosa):
        j = self.mapa.get(i)
        if j is None:
            return None
        perto = self.vizinhas(i)
        if perto < 3:
            return None
        w, k, lida, c = self.t0.nossas[i][2], self.chaves[i], self.v.palavras[j], self.v.chaves[j]
        if k == c:
            return None if re.search(r"[a-zà-ÿ][A-ZÀ-Þ]", w) else ("ok",)
        a, b = k, c
        for x, y in VARIANTES:
            a, b = a.replace(x, y), b.replace(x, y)
        longe = .7 if duvidosa and perto >= 5 and not self.certo(i) else .5      # no meio de um trecho firme
        if a == b or distancia(k, c) > max(1, int(len(k) * longe)):
            return None                       # charitas/caritas, cœlum/cælum: cada edição com a sua grafia
        if self.certo(i) and not duvidosa and latim.larga(k) != latim.larga(c):
            return None                       # o missal às vezes muda a palavra: assumpsit/assumit
        nova = lida if lida[0].isupper() and self.nome(lida) else recompor(w, lida.lower())
        if len(k) - len(c) >= 3 and (k.startswith(c) or k.endswith(c)):      # «Majushorum»: duas palavras coladas
            resto = w[len(lida):] if k.startswith(c) else w[:-len(lida)]
            if len(k) != len(w) or len(c) != len(lida) or latim.simples(resto) not in self.v.formas or self.certo(i):
                return None
            nova = f"{w[:len(lida)]} {resto}" if k.startswith(c) else f"{resto} {w[-len(lida):]}"
        return "sug", nova, [[self.v.citar(j), lida]]

    @functools.lru_cache(maxsize=None)
    def nome(self, lida):
        """Deus, Jesus…: maiúscula quase sempre."""
        return self.v.maiusculas[lida.lower()] > .8 * self.v.conta[lida.lower()]


def decidir(i, testemunhas, la, duvidosa):
    """Junta o que dizem as outras edições e a Vulgata."""
    ve, vv = veredito(i, testemunhas, duvidosa), la.vulgata(i, duvidosa)
    if vv and vv[0] == "ok":
        return vv
    if not la.zona[i]:
        return ve
    if vv:
        if not ve or ve[0] == "ok" and not la.certo(i):
            return vv
        if ve[0] == "ok":
            return ve
        if latim.simples(ve[1]).replace("ae", "e") == latim.simples(vv[1]).replace("ae", "e"):
            return "sug", vv[1], ve[2] + vv[2]
        return ve if len(ve[2]) > 1 and la.lingua.em_latim(ve[1].lower()) else vv
    if ve and ve[0] == "sug":
        nova = " ".join(la.v.com_ae(w) for w in ve[1].split())
        if not all(la.lingua.em_latim(w.lower()) for w in nova.split()) or nova == la.t0.nossas[i][2]:
            return None                       # palavra de outra língua no meio do latim
        return "sug", nova, ve[2]
    if ve and not la.certo(i):
        return None
    return ve


def comparar(pasta, paginas, testemunhas, certeza, lingua, sugerir=True):
    """{página: {"h": hash, "ok": [nº da palavra], "s": [[nº da palavra, sugestão, [[edição, leitura]]]],
                 "la": [[primeira, última palavra] de cada trecho em latim]}}
    As palavras são contadas como o site as separa (por espaço)."""
    from confianca import hash_texto
    t0, saida = testemunhas[0][0], {}
    la = Latim(t0, lingua)
    for n, texto in paginas:
        palavras = list(re.finditer(r"\S+", texto))
        ds = certeza.get(n, {}).get("d", [])
        duvidas = achar([d[:3] for d in ds], palavras)
        ok, sug, trechos = [], [], []
        for j, p in enumerate(palavras):
            partes = [(m.start(), m.end(), t0.onde.get((n, p.start() + m.start()))) for m in PAL.finditer(p[0])]
            if not partes or any(i is None for _, _, i in partes):
                continue
            if sum(la.zona[i] for _, _, i in partes) * 2 > len(partes):
                if trechos and trechos[-1][3]:
                    trechos[-1][1:3] = [j, trechos[-1][2] + 1]
                else:
                    trechos.append([j, j, 1, True])
            elif trechos:
                trechos[-1][3] = False
            vs = [decidir(i, testemunhas, la, j in duvidas) for _, _, i in partes]
            colado = re.search(r"\d[^\W\d_]|[^\W\d_]\d", p[0])       # «2jus», «2l»: o número é erro de leitura
            if all(v and v[0] == "ok" for v in vs) and not colado:
                if j in duvidas or not all(t0.boa(t0.nossas[i][2].lower()) for _, _, i in partes):
                    ok.append(j)
                continue
            if j in duvidas and ds[duvidas[j]][3] == 2 and not any(vs) and all(la.zona[i] and la.certo(i) for _, _, i in partes):
                ok.append(j)                  # «estranha» só para quem esperava espanhol ou português
                continue
            if any(t0.nossas[i][3] for _, _, i in partes):
                continue                       # palavra dividida entre duas linhas: só confirma
            nova, lidas = p[0], []
            for (a, b, _), v in reversed(list(zip(partes, vs))):
                if v and v[0] == "sug":
                    nova, lidas = nova[:a] + v[1] + nova[b:], v[2] + lidas
            if colado and nova != p[0]:
                nova = re.sub(r"\d+(?=[^\W\d_])|(?<=[^\W\d_])\d+", "", nova)
            if (sugerir or any(isinstance(x[0], str) for x in lidas)) and nova != p[0] and not p[0].endswith(("-", "¬")):
                sug.append([j, nova, lidas])
        saida[n] = {"h": hash_texto(texto), "ok": ok, "s": sug, "la": [x[:2] for x in trechos if x[2] >= 3]}
    return saida


def achar(trechos, palavras):
    """{nº da palavra: nº do trecho}, como localizar() em modelos/revisar.html. trecho = [palavra, anterior, seguinte, …]"""
    onde, de = {}, 0
    for k, (w, ant, seg, *_) in enumerate(trechos):
        for j in range(de, len(palavras)):
            if palavras[j][0] == w and ((palavras[j - 1][0] if j else "") == ant
                                        or (palavras[j + 1][0] if j + 1 < len(palavras) else "") == seg):
                onde[j] = k
                de = j + 1
                break
    return onde


# ---------- para a página "Revisar" (construir.py) ----------

def carregar(pasta):
    f = Path(pasta) / ARQUIVO
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def para_revisao(pagina, dados):
    """Junta o que as outras edições dizem aos trechos da página: marca com 1 (no fim) as dúvidas que caíram
    e põe as sugestões em pagina["e"], com a origem: [palavra, anterior, seguinte, sugestão, [[edição, leitura]]]."""
    from confianca import hash_texto
    r = dados.get("paginas", {}).get(str(pagina["n"]))
    if not r or r["h"] != hash_texto(pagina["texto"]):
        return
    palavras = list(re.finditer(r"\S+", pagina["texto"]))
    ok = set(r["ok"])
    pagina["d"] = [list(d) for d in pagina["d"]]
    for j, k in achar(pagina["d"], palavras).items():
        if j in ok:
            pagina["d"][k].append(1)
    antes = pagina.get("e") or []
    em_latim = {j for a, b in r.get("la", []) for j in range(a, b + 1)}
    formas = latim.vulgata().formas
    todas = {j: antes[k] for j, k in achar(antes, palavras).items() if j not in ok and (
        j not in em_latim or all(latim.simples(w) in formas for w in PAL.findall(antes[k][3])))}
    pagina["la"] = r.get("la", [])
    viz = lambda j: palavras[j][0] if 0 <= j < len(palavras) else ""
    for j, nova, lidas in r["s"]:
        todas[j] = [viz(j), viz(j - 1), viz(j + 1), nova, lidas]
    pagina["e"] = [e for _, e in sorted(todas.items())]


# ---------- livros ----------

def montar(pasta, meta, paginas, lingua, edicoes):
    """([(Testemunho, mesma imagem?)], nomes das edições)"""
    ts = []
    for ed in edicoes:
        ts.append((Testemunho(paginas, texto_edicao(ed), lingua.freq, lingua.conhece, ed.get("s_longo", False)),
                   bool(ed.get("mesmo_escaneamento"))))
    return ts or [(Testemunho(paginas, "", lingua.freq, lingua.conhece), True)]      # só o latim


def chave(pasta, paginas, edicoes):
    f = pasta / "confianca.json"
    partes = [VERSAO, edicoes, paginas, f.read_text(encoding="utf-8") if f.exists() else ""]
    return hashlib.sha1(json.dumps(partes, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:16]


def principal(so=(), de_novo=False):
    import aprender
    from comum import carregar_yaml, livros
    from confianca import carregar as carregar_confianca
    from paginas import ler
    todos, ls = livros(), None
    for pasta, meta in todos:
        if so and pasta.name not in so or not serve(pasta, meta) or aprender.lingua(meta) not in aprender.DICIONARIOS:
            continue
        paginas = list(ler(pasta))
        lista = pasta / LISTA
        try:
            if de_novo or not lista.exists():
                ls = ls or linguas(todos)
                print(f"- {pasta.name}: procurando outras edições…")
                achadas = procurar(pasta, meta, paginas, ls[aprender.lingua(meta)])
                gravar_lista(pasta, achadas, "Outras edições achadas sozinhas no archive.org; conferir se são a mesma obra e tradução.")
                print(f"  {len(achadas)} aproveitada(s)")
            edicoes = carregar_yaml(lista).get("edicoes") or []
            k = chave(pasta, paginas, edicoes)
            if carregar(pasta).get("chave") == k:
                continue
            ls = ls or linguas(todos)
            ts = montar(pasta, meta, paginas, ls[aprender.lingua(meta)], edicoes)
        except (OSError, ValueError, KeyError) as erro:     # archive.org fora do ar: fica o resultado anterior
            print(f"::warning::{pasta.name}: não deu para consultar outras edições ({erro})")
            continue
        r = comparar(pasta, paginas, ts, carregar_confianca(pasta), ls[aprender.lingua(meta)], not any(e.get("so_confirma") for e in edicoes))
        linhas = [f'"{n}": ' + json.dumps(v, ensure_ascii=False, separators=(",", ":")) for n, v in r.items()]
        cab = json.dumps({"chave": k, "edicoes": [e["nome"] for e in edicoes]}, ensure_ascii=False)[:-1]
        (pasta / ARQUIVO).write_text(cab + ', "paginas": {\n' + ",\n".join(linhas) + "\n}}\n", encoding="utf-8")
        print(f"- {pasta.name}: {sum(len(v['ok']) for v in r.values())} palavras confirmadas, "
              f"{sum(len(v['s']) for v in r.values())} sugestões")


def medir(slugs):
    """Nas páginas já corrigidas: o que as outras edições diriam do texto de antes, e o que o revisor fez."""
    import aprender
    from comum import carregar_yaml, livros
    from paginas import ler
    todos = livros()
    ls, total = linguas(todos), Counter()
    for pasta, meta in todos:
        if pasta.name not in slugs:
            continue
        commits = {}
        for linha in aprender.git("log", "--no-merges", "--format=%H %ae", "--", f"livros/{pasta.name}/paginas").splitlines():
            h, email = linha.split(" ", 1)
            arqs = [x for x in aprender.git("show", "--name-only", "--format=", h).split() if "/paginas/" in x]
            if not any(r in email for r in aprender.ROBOS) and len(arqs) <= 5:
                for a in arqs:
                    commits.setdefault(a, [h, h])[0] = h          # primeira e última correção
        antes, depois = {}, {}
        for a, (p, u) in commits.items():
            try:
                n = int(Path(a).stem)
                antes[n], depois[n] = aprender.git("show", f"{p}^:{a}"), aprender.git("show", f"{u}:{a}")
            except subprocess.CalledProcessError:
                antes.pop(n, None)
        paginas = [(n, antes.get(n, t)) for n, t in ler(pasta)]
        ts = montar(pasta, meta, paginas, ls[aprender.lingua(meta)], carregar_yaml(pasta / LISTA)["edicoes"])
        la, cont = Latim(ts[0][0], ls[aprender.lingua(meta)]), Counter()
        for n in antes:
            a, b = [(m.start(), m[0]) for m in PAL.finditer(antes[n])], PAL.findall(depois[n])
            for tipo, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [w for _, w in a], b, autojunk=False).get_opcodes():
                if tipo == "delete" or tipo == "insert" or tipo == "replace" and i2 - i1 != j2 - j1:
                    continue
                for i in range(i1, i2):
                    w, h = a[i][1], b[j1 + i - i1]
                    k = ts[0][0].onde.get((n, a[i][0]))
                    v = decidir(k, ts, la, True) if k is not None and not ts[0][0].nossas[k][3] else None
                    if w == h:
                        cont[{None: "nada", "ok": "ok", "sug": "sugestão"}[v and v[0]], "revisor deixou"] += 1
                    else:
                        r = "nada" if not v else "ok" if v[0] == "ok" else "sugestão certa" if v[1].lower() == h.lower() else "sugestão outra"
                        cont[r, "revisor corrigiu"] += 1
                        if r in ("ok", "sugestão outra"):
                            print(f"  {r}: p. {n}: {w} | revisor: {h} | edições: {v[1:]}")
        print(f"- {pasta.name} ({len(antes)} páginas): " + "; ".join(f"{a}, {b}: {c}" for (b, a), c in sorted(cont.items())))


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--medir" in args:
        medir([a for a in args if a != "--medir"])
    else:
        principal([a for a in args if a != "--procurar"], "--procurar" in args)
