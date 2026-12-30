"""Aprende com as correções dos revisores e melhora as páginas que ninguém corrigiu ainda.

1. Lê no histórico do git as correções aprovadas e anota, em aprendizado/correcoes.tsv, cada
   palavra trocada (errada → certa).
2. Tira daí as confusões de letras do OCR (l por t, c por e, palavras coladas…).
3. Nas páginas ainda não corrigidas por ninguém:
   - troca segura: a palavra não existe, uma confusão conhecida dá uma palavra muito usada nos
     livros, e só uma. É corrigida sozinha;
   - o resto vira sugestão na página "Revisar" (ver sugestoes(), usada por construir.py).

Nunca muda uma página que um revisor corrigiu ou que tem correção esperando aprovação, nem uma
palavra que apareça numa página já revisada. Para vetar uma troca errada, basta desfazê-la numa
correção comum: a palavra passa a constar numa página revisada.

livros/<slug>/automaticas.json guarda o que foi trocado: {página: {"h": hash do texto, "t": [[de, para], …]}}

    python scripts/aprender.py            aprende e aplica
    python scripts/aprender.py --medir    mede o acerto, sem mudar nada
"""
import difflib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comum import RAIZ, livros
from confianca import carregar as carregar_confianca, hash_texto
from paginas import ler

DADOS = RAIZ / "aprendizado"
ARQUIVO = "automaticas.json"
PALAVRA = re.compile(r"[^\W\d_]+")
DICIONARIOS = {"spa": "es_ES,es_AR", "por": "pt_BR,fr_FR"}     # A Psicologia da Fé cita muito francês
ROBOS = ("noreply@anthropic.com", "github-actions[bot]")
VEZES = 3            # páginas em que a confusão foi corrigida, para valer sozinha
FREQ = 30            # vezes que a palavra certa aparece nos livros
FREQ_SUGESTAO = 8
NOME = 3000          # nome próprio: só os que aparecem o tempo todo (Jesucristo); «Fr. Mafeo» não é «Mateo»
ENCLITICO = re.compile(r"([áéíóú][a-zñ]*|r|ndo)(me|te|se|le|lo|la|les|los|las|nos)$")   # «guárdale» existe


def git(*args):
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True, check=True).stdout


# ---------- 1. o que os revisores corrigiram ----------

def trocas(antes, depois):
    """[(errado, certo)] entre duas versões de uma página: uma palavra por outra, ou uma por duas (coladas)."""
    a, b, out = antes.split(), depois.split(), []
    for tipo, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tipo != "replace":
            continue
        if i2 - i1 == j2 - j1:
            out += zip(a[i1:i2], b[j1:j2])
        elif i2 - i1 == 1 and j2 - j1 == 2:
            out.append((a[i1], " ".join(b[j1:j2])))
    return out


def historico():
    """Correções aprovadas novas -> correcoes.tsv; devolve [(livro, página, errado, certo)] e as
    páginas em que alguém mexeu, {(livro, página)}."""
    DADOS.mkdir(exist_ok=True)
    f, marca = DADOS / "correcoes.tsv", DADOS / "ultimo-commit.txt"
    paginas_f = DADOS / "paginas-revisadas.txt"
    linhas = [tuple((x + "\t").split("\t")[:5]) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
    vistas = {tuple(x.split()) for x in paginas_f.read_text().splitlines()} if paginas_f.exists() else set()
    faixa = "HEAD"
    if marca.exists():
        faixa = marca.read_text().strip() + "..HEAD"
    novos = git("log", "--reverse", "--no-merges", "--format=%H %ae", faixa, "--", "livros").splitlines()
    for linha in novos:
        h, email = linha.split(" ", 1)
        if any(r in email for r in ROBOS):
            continue
        arqs = [x for x in git("show", "--name-status", "--format=", h).splitlines() if "/paginas/" in x]
        if len(arqs) > 5:                  # não é uma correção de revisor: livro novo, refeito…
            continue
        for x in arqs:
            tipo, arq = x.split("\t")[:2]
            livro, pag = arq.split("/")[1], str(int(Path(arq).stem))
            vistas.add((livro, pag))
            if tipo == "M":
                autos = automaticas_em(f"{h}^", livro, pag)
                for a, b in trocas(git("show", f"{h}^:{arq}"), git("show", f"{h}:{arq}")):
                    ws = lambda t: " ".join(PALAVRA.findall(t))
                    linhas.append((livro, pag, a, b, "desfeita" if [ws(b), ws(a)] in autos else ""))
    f.write_text("".join("\t".join(x).rstrip("\t") + "\n" for x in linhas), encoding="utf-8")
    paginas_f.write_text("".join(f"{a} {b}\n" for a, b in sorted(vistas, key=lambda x: (x[0], int(x[1])))))
    marca.write_text(git("rev-parse", "HEAD"))
    return linhas, vistas


def automaticas_em(commit, livro, pag):
    r = subprocess.run(["git", "-C", str(RAIZ), "show", f"{commit}:livros/{livro}/{ARQUIVO}"], capture_output=True, text=True)
    return json.loads(r.stdout).get(pag, {}).get("t", []) if r.returncode == 0 else []


def esperando():
    """Páginas com ramo de correção (aberta ou já aprovada)."""
    r = re.findall(r"refs/heads/correcao/([a-z0-9-]+)-p(\d+)-", git("ls-remote", "--heads", "origin", "correcao/*"))
    return set(r)


# ---------- 2. o que dá para aprender ----------

def confusoes(linhas):
    """{(letras erradas, certas): nº de páginas}. Ignora acento, pontuação e maiúscula: não são erro de letra parecida."""
    onde = defaultdict(set)
    for livro, pag, a, b, desfeita in linhas:
        if desfeita:
            continue
        a, b = " ".join(PALAVRA.findall(a)), " ".join(PALAVRA.findall(b))
        if not a or not b or a.lower() == b.lower() or " " in b or " " in a:
            continue
        ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
        if len(ops) > 2 or difflib.SequenceMatcher(None, a, b).ratio() < .5:
            continue
        for _, i1, i2, j1, j2 in ops:
            x, y = a[i1:i2], b[j1:j2]
            if x and y and len(x) <= 2 and len(y) <= 2 and x.lower() != y.lower() and not so_acento(x, y):
                onde[x.lower(), y.lower()].add((livro, pag))
    return {k: len(v) for k, v in onde.items()}


def so_acento(x, y):
    import unicodedata
    base = lambda t: "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))
    return base(x) == base(y)


def existem(palavras, lingua):
    """As que estão no dicionário (hunspell)."""
    ps = sorted(set(palavras))
    r = subprocess.run(["hunspell", "-i", "utf-8", "-l", "-d", DICIONARIOS[lingua]], input="\n".join(ps) + "\n",
                       capture_output=True, text=True, check=True)
    return set(ps) - set(r.stdout.split())


class Modelo:
    """O que se sabe de uma língua: palavras dos livros, dicionário e confusões do OCR."""

    def __init__(self, idioma, textos, revisados, linhas):
        self.conf = confusoes(linhas)
        self.freq, self.pares = Counter(), Counter()
        for t in textos:
            ws = [w.lower() for w in PALAVRA.findall(t)]
            self.freq.update(ws)
            self.pares.update(zip(ws, ws[1:]))
        formas = set(PALAVRA.findall(" ".join(textos)))
        ha = existem(formas | {w.lower() for w in formas}, idioma)
        self.dic = {w.lower() for w in ha}
        maiusculas = Counter(w.lower() for t in textos for w in PALAVRA.findall(t) if w[0].isupper())
        self.nomes = {w for w, n in maiusculas.items() if n > .8 * self.freq[w]}
        self.vetar(revisados, linhas)

    def vetar(self, revisados, linhas):
        """Palavras de páginas revisadas não são trocadas sozinhas, a menos que um revisor já as tenha
        corrigido em outro lugar (na página revisada, então, o erro só passou despercebido)."""
        corrigidas = {w.lower() for x in linhas if not x[4] for w in PALAVRA.findall(x[2])}
        desfeitas = {w.lower() for x in linhas if x[4] for w in PALAVRA.findall(x[3])}
        self.revisadas = {w.lower() for t in revisados for w in PALAVRA.findall(t)} - corrigidas | desfeitas
        self.memo = {}

    def candidatas(self, p):
        """{palavra possível: força da confusão}, trocando uma confusão conhecida por vez."""
        out = Counter()
        for (a, b), n in self.conf.items():
            if n < (2 if len(p) > 4 else 5):      # palavra curta: só as confusões muito vistas
                continue
            i = p.find(a)
            while i >= 0:
                c = p[:i] + b + p[i + len(a):]
                if self.freq[c] >= FREQ_SUGESTAO and self.freq[c] > 20 * self.freq[p]:
                    out[c] = max(out[c], n)
                i = p.find(a, i + 1)
        return out

    def outra_perto(self, p, c):
        """Há outra palavra dos livros a uma letra de p, além de c? Então a troca não é segura."""
        letras = "abcdefghijlmnopqrstuvxyzáéíóúñçãõâêô"
        perto = {p[:i] + p[i + 1:] for i in range(len(p))}
        perto |= {p[:i] + x + p[j:] for x in letras for i in range(len(p) + 1) for j in (i, i + 1)}
        return any(w not in (p, c) and self.freq[w] >= 2 and (w in self.dic or self.freq[w] >= FREQ) for w in perto)

    def coladas(self, p):
        """«dela» -> «de la»: o par de palavras aparece muito nos livros."""
        cs = [(self.pares[p[:i], p[i:]], p[:i] + " " + p[i:]) for i in range(1, len(p))
              if self.freq[p[:i]] >= 200 and self.freq[p[i:]] >= FREQ]
        n, c = max(cs, default=(0, ""))
        return c if n >= FREQ_SUGESTAO and n > 20 * self.freq[p] else ""

    def julgar(self, palavra):
        """(correção, segura?) ou None. Não olha o contexto."""
        if palavra not in self.memo:
            self.memo[palavra] = self._julgar(palavra)
        return self.memo[palavra]

    def _julgar(self, palavra):
        p = palavra.lower()
        if len(p) < 3 or p in self.dic or (palavra.isupper()):
            return None
        cs = self.candidatas(p)
        if cs:
            ordem = sorted(cs, key=lambda c: -self.freq[c])
            c = ordem[0]
            unica = len(ordem) == 1 or self.freq[c] > 50 * self.freq[ordem[1]]
            segura = (unica and len(p) >= 5 and cs[c] >= VEZES and self.freq[c] >= FREQ and c in self.dic
                      and p not in self.revisadas and palavra[1:].islower() and not self.outra_perto(p, c)
                      and (palavra[0].islower() or c[0] == p[0] and self.freq[c] >= 10 * FREQ)
                      and (c not in self.nomes or palavra[0].isupper() and self.freq[c] >= NOME)
                      and not ENCLITICO.search(p))
            return recompor(palavra, c), segura
        c = self.coladas(p) if len(p) >= 4 else ""
        if c:
            a, b = c.split()
            segura = (self.pares[a, b] >= FREQ and p not in self.revisadas and palavra.islower() and a in self.dic
                      and b in self.dic and len(p) >= 5 and self.freq[p] <= 3
                      and not self.outra_perto(p, ""))
            return recompor(palavra, c), segura
        return None

    def pagina(self, texto):
        """[(início, fim, palavra, correção, segura?)] no texto de uma página."""
        ms, out = list(PALAVRA.finditer(texto)), []
        for i, m in enumerate(ms):
            p = m[0]
            j = self.julgar(p)
            if not j:
                j = self.no_contexto(ms, i)
                if j:
                    out.append((m.start(), m.end(), p, j, False))
                continue
            c, segura = j
            antes, depois = texto[max(0, m.start() - 1):m.start()], texto[m.end():m.end() + 2]
            cortada = depois[:1] == "-" or re.search(r"[-=—]\s*$", texto[max(0, m.start() - 4):m.start()])
            if cortada:                        # pedaço de palavra dividida no fim da linha
                continue
            # com número ou sinal grudado: só sugere
            segura = segura and bool(re.match(r"$|\s|[.,;:?!)»”\"](\s|$)", depois)) and (not antes or antes in " \n(«“\"¿¡")
            # no meio de latim ou de outra língua: só sugere, e se as palavras vizinhas confirmam
            viz = [x[0].lower() for x in ms[max(0, i - 4):i] + ms[i + 1:i + 5]]
            conhecidas = sum(v in self.dic for v in viz)
            segura = segura and conhecidas >= .75 * max(4, len(viz))
            if conhecidas < .75 * len(viz):
                ant, seg = (ms[i - 1][0].lower() if i else ""), (ms[i + 1][0].lower() if i + 1 < len(ms) else "")
                par = lambda w: self.pares[ant, w.split()[0]] + self.pares[w.split()[-1], seg]
                if par(c.lower()) <= max(1, 5 * par(p.lower())):
                    continue
            out.append((m.start(), m.end(), p, c, segura))
        return out

    def no_contexto(self, ms, i):
        """Palavra que existe, mas não naquele lugar (latim: «el» por «et»)."""
        p = ms[i][0].lower()
        if len(p) > 3 or not 0 < i < len(ms) - 1:
            return None
        ant, seg = ms[i - 1][0].lower(), ms[i + 1][0].lower()
        if self.pares[ant, p] > 1 or self.pares[p, seg] > 1:
            return None
        for (a, b), n in self.conf.items():
            if n >= VEZES and a in p:
                c = p.replace(a, b, 1)
                if self.freq[c] >= 200 and min(self.pares[ant, c], self.pares[c, seg]) >= 2 \
                        and self.pares[ant, c] + self.pares[c, seg] >= 8:
                    return recompor(ms[i][0], c)
        return None


def recompor(palavra, certa):
    """A correção com a maiúscula do original."""
    if palavra.isupper() and len(palavra) > 1:
        return certa.upper()
    return certa[0].upper() + certa[1:] if palavra[0].isupper() else certa


def aplicar(texto, achados):
    """Troca só as seguras. Devolve o texto e [[de, para]]."""
    feitas = [x for x in achados if x[4]]
    for ini, fim, _, c, _ in reversed(feitas):
        texto = texto[:ini] + c + texto[fim:]
    return texto, [[p, c] for _, _, p, c, _ in feitas]


# ---------- 3. páginas ----------

def lingua(meta):
    return str(meta["idioma"]).split("+")[0]


def carregar(pasta):
    f = Path(pasta) / ARQUIVO
    return {int(k): v for k, v in json.loads(f.read_text(encoding="utf-8")).items()} if f.exists() else {}


def salvar(pasta, autos):
    f = Path(pasta) / ARQUIVO
    if autos:
        linhas = [f'"{n}": ' + json.dumps(v, ensure_ascii=False, separators=(",", ":")) for n, v in sorted(autos.items())]
        f.write_text("{\n" + ",\n".join(linhas) + "\n}\n", encoding="utf-8")
    elif f.exists():
        f.unlink()


def modelos(linhas, vistas):
    """{língua: Modelo} dos livros como estão agora."""
    textos, revisados, das = defaultdict(list), defaultdict(list), defaultdict(list)
    onde = {}
    for pasta, meta in livros():
        if meta.get("traducao"):           # tradução própria: as correções são de estilo, não de OCR
            continue
        l = onde[pasta.name] = lingua(meta)
        if l not in DICIONARIOS:
            continue
        for n, t in ler(pasta):
            textos[l].append(t)
            if (pasta.name, str(n)) in vistas:
                revisados[l].append(t)
    for x in linhas:
        das[onde.get(x[0])].append(x)      # livro que saiu do site: não conta
    return {l: Modelo(l, textos[l], revisados[l], das[l]) for l in textos}


def aprendido():
    """Os modelos com o que já está gravado em aprendizado/ (para as sugestões do site)."""
    f, p = DADOS / "correcoes.tsv", DADOS / "paginas-revisadas.txt"
    if not f.exists():
        return {}
    linhas = [tuple((x + "\t").split("\t")[:5]) for x in f.read_text(encoding="utf-8").splitlines()]
    return modelos(linhas, {tuple(x.split()) for x in p.read_text().splitlines()})


def principal():
    linhas, vistas = historico()
    vistas = vistas | esperando()
    ms = modelos(linhas, vistas)
    total = 0
    for pasta, meta in livros():
        m = ms.get(lingua(meta))
        if not m or meta.get("traducao") or not (pasta / "paginas").is_dir():
            continue
        autos, certeza = carregar(pasta), {} if (pasta / "origem.md").exists() else carregar_confianca(pasta)
        novas = 0
        for n, t in ler(pasta):
            h = hash_texto(t)
            if (pasta.name, str(n)) in vistas or (n in certeza and h not in (certeza[n]["h"], autos.get(n, {}).get("h"))):
                continue                       # alguém já corrigiu esta página
            t2, feitas = aplicar(t, m.pagina(t))
            if feitas:
                (pasta / "paginas" / f"{n:04d}.txt").write_text(t2, encoding="utf-8")
                novas += len(feitas)
            if feitas or n in autos:
                antigas = [x for x in autos.get(n, {}).get("t", []) if x not in feitas]
                autos[n] = {"h": hash_texto(t2), "t": antigas + feitas}
        if novas:
            print(f"- {pasta.name}: {novas} palavras corrigidas")
        salvar(pasta, autos)
        total += novas
    print(f"Total: {total} correções automáticas, aprendidas de {len(linhas)} trocas em {len(vistas)} páginas revisadas")


def sugestoes(modelo, texto):
    """[[palavra, anterior, seguinte, sugestão]] para a página "Revisar", com as palavras como o site as separa."""
    ws, out, achados = list(re.finditer(r"\S+", texto)), [], modelo.pagina(texto)
    k = 0
    for i, w in enumerate(ws):
        s, muda = w[0], False
        while k < len(achados) and achados[k][0] < w.start():
            k += 1
        daqui = []
        while k < len(achados) and achados[k][0] < w.end():
            daqui.append(achados[k])
            k += 1
        for ini, fim, _, c, _ in reversed(daqui):
            s, muda = s[:ini - w.start()] + c + s[fim - w.start():], True
        if muda:
            out.append([w[0], ws[i - 1][0] if i else "", ws[i + 1][0] if i + 1 < len(ws) else "", s])
    return out


def medir():
    """Validação: aprende sem uma parte das páginas corrigidas e confere nelas o que faria."""
    commits = {}
    for linha in git("log", "--no-merges", "--format=%H %ae", "--", "livros").splitlines():
        h, email = linha.split(" ", 1)
        if any(r in email for r in ROBOS):
            continue
        arqs = [x for x in git("show", "--name-only", "--format=", h).split() if "/paginas/" in x]
        if len(arqs) <= 5:
            for a in arqs:
                commits.setdefault(a, [None, h])[0] = h        # primeira e última correção
    casos = [(a.split("/")[1], str(int(Path(a).stem)), git("show", f"{p}^:{a}"), git("show", f"{u}:{a}"))
             for a, (p, u) in commits.items()]
    linhas = [(l, n, x, y, "") for l, n, a, d in casos for x, y in trocas(a, d)]
    base = modelos(linhas, set())
    portugues = {p.name for p, meta in livros() if lingua(meta) == "por"}
    cont, partes = Counter(), 5
    for k in range(partes):
        teste = casos[k::partes]
        fora = {(l, n) for l, n, _, _ in teste}
        for l, m in base.items():
            treino = [x for x in linhas if (x[0], x[1]) not in fora and (x[0] in portugues) == (l == "por")]
            m.conf, m.memo = confusoes(treino), {}
            m.vetar([d for l2, n2, _, d in casos if (l2, n2) not in fora], treino)
        for livro, n, antes, depois in teste:
            m = base["por" if livro in portugues else "spa"]
            tem = Counter(w.lower() for w in PALAVRA.findall(depois))
            tinha = Counter(w.lower() for w in PALAVRA.findall(antes))
            for _, _, p, c, segura in m.pagina(antes):
                tipo = "segura" if segura else "sugestão"
                humano = tem[p.lower()] < tinha[p.lower()]
                certo = humano and all(tem[x] > tinha[x] or tem[x] for x in c.lower().split())
                cont[tipo, "igual ao revisor" if certo else "revisor pôs outra" if humano else "revisor deixou"] += 1
                if not certo or segura:
                    print(f"  {tipo:9} {'ok ' if certo else 'OUT' if humano else 'MANT'} {livro} p{n}: {p} → {c}")
    for k, v in sorted(cont.items()):
        print(k, v)
    print("trocas feitas pelos revisores:", len(linhas))


if __name__ == "__main__":
    medir() if "--medir" in sys.argv else principal()
