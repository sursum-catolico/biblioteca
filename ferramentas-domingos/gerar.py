"""Monta as páginas do livro (livros/dominicas-1-adviento-cuaresma/paginas) a partir de fase2.json."""
import json, re, statistics as st, sys, unicodedata
from collections import defaultdict, Counter
from difflib import SequenceMatcher
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import confianca
from conferir import dobra, partes, W
from titulos import DIAS, EPIST, EVANG, MEDIT
from mao import CAPS, NOTAS
try: from paginas_mao import PAGINAS, TROCAS
except ImportError: PAGINAS, TROCAS = {}, {}
LIVRO = Path(__file__).parent.parent / "livros/dominicas-1-adviento-cuaresma"
toks, P = json.load(open(W / "fase2.json"))
V = json.loads((W / "vg/package/vulgate.json").read_text())["booksData"]
PL = defaultdict(list)
for w in toks: PL[w["n"], w["li"]].append(w)
pag = {}
for n in range(3, 508):
    ls = [dict(l, ws=PL[n, i]) for i, l in enumerate(P[str(n)][0]) if PL[n, i]]
    cheias = [l for l in ls if l["col"] == 0 and l["x2"] - l["x"] > 950]
    esq = [l["x"] for l in ls if l["col"] < 2]
    for l in ls:
        viz = sorted(o["x"] for o in cheias if abs(o["y"] - l["y"]) < 420) or sorted(esq)
        l["ini"] = viz[len(viz) // 4] if l["col"] < 2 else 0
        l["fim"] = l["ini"] + 1138
    pag[n] = ls
txt = lambda l: " ".join(w["f"] for w in l["ws"])
EPI = {}
for x in EPIST: EPI[x[0]] = x
EVA, MED, DIA = {x[0]: x for x in EVANG}, {x[0]: x for x in MEDIT}, {x[0]: x for x in DIAS}
usados = Counter(); blocos = []          # blocos: {'n', 'tipo', 'ls', 'txt'}
def tira(ls, i, qtd):
    """linhas da altura da linha i até qtd linhas depois (em qualquer coluna)"""
    y = ls[i]["y"]; return [l for l in ls if y - 15 <= l["y"] <= y + (qtd - 1) * 62 + 18 + (70 if qtd > 1 else 0) * 0]
SEC = [(r"R\w{0,3}FLEXION|^\W*\w{0,4}\s*REFLEX|LEXIONES", "## Reflexiones"), (r"^\W*(\w\W*)?NOT\w?\W*$", "### Nota"), (r"^\W*JACU", "## Jaculatorias"), (r"^\W*PR[OÓ]P[OÓ]S", "## Propósitos"),
       (r"^\W*PUNTO\s+PRI", "### Punto primero"), (r"^\W*PUNTO\s+SE", "### Punto segundo")]
for n, ls in sorted(pag.items()):
    fora = set(); tit = {}
    LIXO = {66: "FATA A", 139: "5. . 2C"}
    if n in LIXO: fora |= {id(l) for l in ls if txt(l).startswith(LIXO[n])}
    if n == 7: fora |= {id(l) for l in ls if l["y"] < 740}; tit[0] = ["# Historia del Domingo"]
    for i, l in enumerate(ls):
        if id(l) in fora: continue
        t = txt(l); s = dobra(t)
        def poe(chave, qtd, texto, lst=None):
            for o in (lst or tira(ls, i, qtd)): fora.add(id(o))
            tit.setdefault(i, []).append(texto); usados[chave] += 1
        if n in DIA and n != 7 and ("d", n) not in usados:
            _, com, q, nome = DIA[n]
            if t.startswith(com or "PRIMER") and t.upper() == t:
                alt = {1: 10, 2: 135, 3: 260, 4: 240}[q]
                poe(("d", n), 0, "# " + nome, [o for o in ls if l["y"] - 15 <= o["y"] <= l["y"] + alt]); continue
        if re.search(r"oracion de la misa", s) and re.search(r"s[iu]g|gigui", s) and len(t) < 75 or n == 204 and re.match("la oracion de la misa", s):
            poe("o", 1, "### La Oracion de la Misa de este dia es la siguiente"); continue
        if n in EPI and ("e", n) not in usados and re.match(r"\W*(\w{1,2} )?(primera |segunda )?e[ps]\w+ es ", s[3:] if s.startswith("la ") else s):
            poe(("e", n), EPI[n][1], "## " + EPI[n][2]); continue
        if n in EVA and ("v", n) not in usados and re.match(r"\W*el evangelio es del", s) and len(t) < 75:
            poe(("v", n), 1, "## El Evangelio es del " + (EVA[n][1] or "capítulo 11. de San Matéo")); continue
        if l["col"] == 0 or len(t) < 24:
            if re.match(r"\W*\w{0,3}\W*MEDITACI", t) and len(t) < 25 and n in MED:
                y = l["y"]; q = MED[n][1]
                alvo = [o for o in ls if y < o["y"] <= y + 105 + 61 * q and not re.match(r"\W*PUNTO", txt(o))]
                alvo = sorted(alvo, key=lambda o: o["y"])
                ys = sorted({o["y"] for o in alvo}); corte = []
                for yy in ys:
                    if not corte or yy - corte[-1] > 20:
                        if len({round(c / 25) for c in corte}) >= q and len([1 for a, b in zip(corte, corte[1:]) if b - a > 20]) + 1 >= q and corte: break
                    corte.append(yy)
                poe(("m", n), 0, "## Meditacion. " + MED[n][2], [l] + [o for o in alvo if o["y"] <= corte[-1]]); continue
            if len(t) < 27 and sum(c.isupper() for c in t) > 2:
                for r, nome in SEC:
                    if re.search(r, t): poe(nome, 1, nome); break
                if id(l) in fora: continue
                if n == 210 and "SEGUNDO" in t: poe("### Punto segundo", 1, "### Punto segundo"); continue
    # notas de rodapé
    notas = [l for l in ls if id(l) not in fora and re.match(r"^\W*\(\d\)\s*\S", txt(l)) and l["y"] > 1900 and len(txt(l)) < 60 and l["y"] >= max(o["y"] for o in ls) - 130]
    for l in notas: fora.add(id(l))
    pag[n] = (ls, fora, tit, [txt(l) for l in notas])
import caps_auto
from votar import grafia, acentuar, conhece
ES, LA, _ = json.load(open(W / "vocab.json"))

# ---------- capitulares
def poe_cap(n, i, seg):
    l = pag[n][0][i]; t = txt(l); a = caps_auto.auto(l["ws"])
    for com, novo in CAPS.get(n, []):
        if t.startswith(com):
            q = len(com.split()); l["ws"][0].update(f=novo, ok=1, fixo=1); l["ws"][1:q] = []
            if com == "JC" or com == "Hæc": pass
            break
    else:
        if a: l["ws"][0].update(f=a[1], ok=1, fixo=1)
        elif not re.match(r"\W*[A-ZÁÉÍÓÚÑ][a-zà-ÿñ]*\b|\W*[A-ZÁÉÍÓ]\b", t): print("  capitular?", n, t[:40])
    if re.match(r"^\W*\d?\.? ?[A-ZÁÉÍÓÚÆ]{2}\b", l["ws"][0]["f"]): l["ws"][0]["f"] = l["ws"][0]["f"].capitalize()
    l["ws"][0]["cap"] = True
    if seg is not None:
        s = pag[n][0][seg]; x0 = s["ini"] if s["col"] == 1 or s["col"] == 0 else s["x"]
        while len(s["ws"]) > 1:
            w = s["ws"][0]; c = partes(w["f"])[1]
            if (w["b"][0] < x0 + 112 or re.match(r"\d", l["ws"][0]["f"])) and (len(c) <= 2 and not re.fullmatch(r"[a-zà-ÿ]{1,2}", c) or re.fullmatch(r"[\W\d_]*", w["f"])): s["ws"].pop(0)
            else: break
for n, i, seg in caps_auto.inicios(sys.modules[__name__]): poe_cap(n, i, seg)

# ---------- fluxo de linhas, com as palavras cortadas juntas
fluxo = []
for n in sorted(pag):
    ls, fora, tit, _ = pag[n]; em = None
    for i, l in enumerate(ls):
        for t in tit.get(i, []): fluxo.append({"n": n, "tit": t, "ws": []})
        if id(l) in fora or not l["ws"]: continue
        fluxo.append({"n": n, **l})
corpo = [l for l in fluxo if "tit" not in l]
def ruido(w, l, q):
    """aspas de começo de linha e ciscos"""
    return not re.search(r"[\w&]", w["f"]) and not re.fullmatch(r"[¿¡(),.;:?!]+", w["f"])
for l in corpo:
    l["aspas"] = bool(re.match(r"^(,,|[„\"»”“]|\",)", l["ws"][0]["f"]))
    l["ws"][0]["f"] = re.sub(r"^[\"„»«”“,.;:*'’—_-]+(?=[\w¿¡(&])", "", l["ws"][0]["f"])
    while l["ws"] and (ruido(l["ws"][0], l, 0) or re.fullmatch(r"[,.;:)]+", l["ws"][0]["f"])): l["ws"].pop(0)
    while l["ws"] and ruido(l["ws"][-1], l, -1): l["ws"].pop()
corpo = [l for l in corpo if l["ws"]]; fluxo = [l for l in fluxo if l["ws"] or "tit" in l]
for l in corpo:          # nota de margem colada ao hífen do fim da linha («co-DE»)
    if l["ws"]:
        m = re.match(r"^([A-Za-zÀ-ÿ¿¡]+-)(D[Ee]\w?|D|S|SE\w*|Det|Dom)[.,]*$", l["ws"][-1]["f"])
        if m: l["ws"][-1]["f"] = m[1]
for q, a in enumerate(corpo[:-1]):
    b = corpo[q + 1]
    if not a["ws"]: continue
    w = a["ws"][-1]
    if b["ws"] and re.search(r"[^\W\d]$", w["f"]) and b["ws"][0]["f"][:1].islower() and a["n"] == b["n"]:
        c2 = partes(b["ws"][0]["f"])[1]
        if conhece(c2) < .35 and conhece(w["f"] + c2) >= .9: w["f"] += "-"
    if w["f"].endswith("-") and len(w["f"]) > 1 and b["ws"]:
        p = b["ws"][0]
        if a["n"] != b["n"] and p["f"][:1].islower() and not (w.get("lat") or p.get("lat")): w["corte"] = True; continue
        j = w["f"] if p["f"][:1].isupper() else w["f"][:-1]
        w.update(f=j + p["f"], ok=min(w["ok"], p["ok"]) if not (w.get("hif") or w.get("vul")) else w["ok"], k2=p["k"]); b["ws"].pop(0)
        if not b["ws"]: b["ws"] = []
corpo = [l for l in corpo if l["ws"]]; fluxo = [l for l in fluxo if l["ws"] or "tit" in l]

# palavras partidas no meio da linha
for l in corpo:
    q = 0
    while q < len(l["ws"]) - 1:
        a, b = l["ws"][q], l["ws"][q + 1]; ca, cb = partes(a["f"]), partes(b["f"])
        if not ca[2] and not cb[0] and ca[1].isalpha() and cb[1].isalpha() and cb[1].islower() and min(conhece(ca[1]), conhece(cb[1])) < .35 and conhece(ca[1] + cb[1]) >= .9:
            a.update(f=a["f"] + b["f"], ok=1, k2=b["k"]); l["ws"].pop(q + 1)
        else: q += 1

# ---------- epístolas e evangelhos: alinhamento com o capítulo da Vulgata
def capitulos(livro, caps):
    out = []
    for c in caps:
        for v in V[livro]["chaptersData"][c][1:]:
            for t in re.findall(r"[^\W\d_]+\s*[^\w\s]?", v or ""):
                m = re.match(r"([^\W\d_]+)\s*(.?)", t); out.append((m[1], m[2]))
    return out
pode = lambda x: dobra(x).replace("j", "i").replace("v", "u").replace("&", "et")
sim = lambda a, b: 1.0 if a == b else SequenceMatcher(None, a, b, autojunk=False).ratio()
rel = []
def leitura(ls, livro, caps):
    ws = [w for l in ls for w in l["ws"]]
    R = capitulos(livro, caps)
    A = [grafia(dobra(partes(w["f"])[1]).replace("&", "et")) for w in ws]; B = [grafia(dobra(x)) for x, _ in R]
    n, m = len(A), len(B); NEG = -1e9
    import numpy as np
    D = np.zeros((n + 1, m + 1)); T = np.zeros((n + 1, m + 1), int)
    cache = {}
    for i in range(1, n + 1):
        D[i, 0] = D[i-1, 0] - .12
        for j in range(1, m + 1):
            k = (A[i-1], B[j-1]); s = cache.get(k)
            if s is None: s = cache[k] = sim(*k)
            op = (D[i-1, j-1] + (s * 2 - .9), D[i-1, j] - .3, D[i, j-1] - .3)
            t = max(range(3), key=lambda q: op[q]); D[i, j], T[i, j] = op[t], t
    j = int(D[n].argmax()); i = n; par = {}
    while i > 0 and j > 0:
        t = T[i, j]
        if t == 0: par[i-1] = j - 1; i -= 1; j -= 1
        elif t == 1: i -= 1
        else: j -= 1
    firmes = [(a, b) for a, b in sorted(par.items()) if sim(A[a], B[b]) >= .75]
    if len(firmes) < 8: print("  leitura sem alinhamento:", ls[0]["n"], livro, caps); return
    nt = 0
    def novo(w, q, junto=None):
        nonlocal nt
        a, c, b = partes(w["f"]); v, pt = R[q]
        t = "&" if v == "et" else acentuar(v, c)
        if v == "Et": t = "Et"
        if not re.fullmatch(r"[.,;:?!]*", b): b = pt
        w.update(f=t + b, ok=1, vul=True); nt += 1
    for (a1, b1), (a2, b2) in zip(firmes, firmes[1:]):
        na, nb = a2 - a1 - 1, b2 - b1 - 1
        if na == nb == 0 or nb > 14: continue
        if nb == 0:            # sobras de uma palavra já completada
            e, d = A[a1], A[a2]
            for w in ws[a1+1:a2]:
                c = grafia(dobra(partes(w["f"])[1]))
                if len(c) >= 2 and (B[b1].endswith(c) or B[b2].startswith(c)) and len(B[b1]) > len(c) or not c or w["ok"] < .35: w["f"] = ""
            continue
        meio = ws[a1+1:a2]; alvo = list(range(b1 + 1, b2))
        ruim = [w for w in meio if w["ok"] < .7 or LA.get(dobra(partes(w["f"])[1]), 0) < 3 and partes(w["f"])[1] != "&"]
        if na == nb:
            for w, q in zip(meio, alvo):
                o = A[ws.index(w)] if False else grafia(dobra(partes(w["f"])[1]).replace("&", "et"))
                if o == B[q]: continue
                if w in ruim or sim(o, B[q]) >= .5 or len(o) < 3: novo(w, q)
        else:
            la, lb = sum(len(partes(w["f"])[1]) for w in meio), sum(len(R[q][0]) for q in alvo)
            if na and nb and .55 <= la / lb <= 1.8 and len(ruim) >= max(1, na * .34):
                rel.append((ls[0]["n"], " ".join(w["f"] for w in meio), "→", " ".join(R[q][0] + R[q][1] for q in alvo)))
                # distribui as palavras da Vulgata pelas leituras existentes
                for k, w in enumerate(meio):
                    q0, q1 = round(k * nb / na), round((k + 1) * nb / na)
                    if q1 <= q0: w["f"] = ""; continue
                    w["f"] = " ".join(("&" if R[alvo[q]][0] == "et" else R[alvo[q]][0]) + R[alvo[q]][1] for q in range(q0, q1)); w.update(ok=1, vul=True); nt += 1
            elif na == 0 and nb <= 2 or na and nb:
                rel.append((ls[0]["n"], "mantido:", " ".join(w["f"] for w in ws[a1:a2+1]), "|", " ".join(R[q][0] for q in range(b1, b2 + 1))))
    # letras erradas nas palavras firmes
    for a, b in firmes:
        o = grafia(dobra(partes(ws[a]["f"])[1]).replace("&", "et"))
        if o != B[b]:
            c = dobra(partes(ws[a]["f"])[1])
            if not (LA.get(c, 0) >= 20 and ws[a]["ok"] >= .9 and sim(o, B[b]) < .9 and len(ws[a]["t"]) == 1 and dobra(partes(ws[a]["t"][0])[1]) == c): novo(ws[a], b)
    for l in ls: l["ws"] = [w for w in l["ws"] if w["f"]]; l["latim"] = True
    return nt
sec = None; grupos = []
for l in fluxo:
    if "tit" in l:
        if l["tit"].startswith("## La ") or l["tit"].startswith("## El E"):
            n = l["n"]; x = EPI[n][3:5] if "Epístola" in l["tit"] else (EVA[n][2], EVA[n][3] if isinstance(EVA[n][3], tuple) else (EVA[n][3],))
            sec = (x, []); grupos.append(sec)
        else: sec = None
    elif sec: sec[1].append(l)
tot = 0
for (livro, caps), ls in grupos: tot += leitura(ls, livro, caps) or 0
for l in fluxo:
    if "tit" in l: secao = l["tit"]
    l["sec"] = secao

# ---------- erros de uma letra ou de acento, pelo vocabulário do próprio livro
FORMAS, GRUPO, POR = Counter(), defaultdict(Counter), defaultdict(set)
for l in corpo:
    for w in l["ws"]:
        c = partes(w["f"])[1]
        if c.isalpha(): FORMAS[c.lower()] += 1
for c, k in FORMAS.items(): GRUPO[dobra(c)][c] += k
BOAS = [c for c, k in FORMAS.items() if k >= 6 and len(c) >= 5 and conhece(c) >= .9]
for c in BOAS:
    for q in range(len(c)): POR[c[:q] + "*" + c[q+1:]].add(c); POR[c[:q] + "*" + c[q:]].add(c)
acertos = Counter()
NAO = set("trabajó baxó ayunó descansó llenó caminó usó esté estás éste ésta éstos éstas ésto cómo quándo quiénes allí aquí más día sér publicó médio exclame recibidlo lesias estamo recaia ayunen mieran llamaros ponien rabias díos dán dés vós nós énemigos proposito maximas castígo".split())
for l in corpo:
    for w in l["ws"]:
        a, c, b = partes(w["f"]); x = c.lower()
        if x in NAO or w.get("lat") or l.get("latim") or not c.isalpha() or w.get("fixo") or w.get("corte"): continue
        novo = None; g = GRUPO[dobra(c)]; m, k = g.most_common(1)[0]
        if m != x and k >= 12 * g[x] and len(x) > 2: novo = m
        elif conhece(c) < .35 and len(x) >= 6 and FORMAS[x] <= 2 and LA.get(dobra(c), 0) < 2:
            viz = set()
            for q in range(len(x)): viz |= POR.get(x[:q] + "*" + x[q+1:], set()) | POR.get(x[:q] + "*" + x[q:], set())
            viz = {v for v in viz if abs(len(v) - len(x)) <= 1}
            viz |= {x[:q] + x[q+1:] for q in range(len(x)) if x[:q] + x[q+1:] in FORMAS and FORMAS[x[:q] + x[q+1:]] >= 6}
            if len({dobra(v) for v in viz}) == 1: novo = max(viz, key=lambda v: FORMAS[v]); w["ok"] = .35
        if novo:
            acertos[c + "→" + novo] += 1
            w["f"] = a + (novo.capitalize() if c[0].isupper() else novo) + b
(W / "acertos.txt").write_text(" | ".join(f"{a} {k}" for a, k in acertos.most_common()))

# ---------- parágrafos
paginas, novo_par, medidas = {}, set(), {}
TIL = {}
for w in list(Counter(dobra(partes(w["f"])[1]) for l in corpo for w in l["ws"])):
    for m in re.finditer("n", w):
        v = w[:m.start()] + "N" + w[m.end():]
        if ES.get(v, 0) > 4 * ES.get(w, 0) + 2 and LA.get(w, 0) < 30: TIL[w] = m.start()
SIS = [(re.compile(a), b) for a, b in [(r": :", ":"), (r"!;(?=[A-ZÁÉÍ])", "! ¡"), (r"(?<=[\wáéíóú.,;:?!)]);(?=(Qué|Quán|Buen|Ah|O|Ay)\b)", " ¡"), (r"(^| );(?=[A-ZÁÉÍa-z])", r"\1¡"),
       (r"([?!.;:,])([¿¡])", r"\1 \2"), (r"([¿¡])\s+", r"\1"), (r"([,;:.!?)])(?=[A-Za-zÀ-ÿ]{2})", r"\1 "), (r"\b(Jesu|Jesus)[ .]Christo", "Jesu-Christo"),
       (r"; ;", ";"), (r"&\.(?= [A-Za-zÀ-ÿ])", "&"), (r"&°|&\.\b|&\*", "&"), (r"\bOc\.|\b[Cc6]c\.(?=$|\s)", "&c."), (r"&\s*&c", "&c"), (r"&c(?![\w.])", "&c.")]]
def acerta(t, l, w):
    if "latim" not in l and not w.get("lat"):
        a, c, b = partes(t); d = dobra(c)
        if d in TIL and len(d) == len(c): c = c[:TIL[d]] + ("Ñ" if c.isupper() else "ñ") + c[TIL[d]+1:]; t = a + c + b
        if t in ("a", "à", "4", "â", "å", "d", "4."): t = "á"
    return t
for l in fluxo:
    n = l["n"]; P0 = paginas.setdefault(n, [])
    if "tit" in l: P0.append({"tit": l["tit"]}); continue
    jac = "Jaculat" in l["sec"]; rec = l["x"] - l["ini"] if l["col"] < 2 else 0
    ant = next((b for b in reversed(P0) if True), None)
    l0 = ant["ls"][-1] if ant and "ls" in ant else None
    num = re.match(r"^([123])\.? ", " ".join(w["f"] for w in l["ws"][:2]) + " ") and ("Prop" in l["sec"])
    if l0 is None: ab = "tit" in (ant or {}) or (rec > 38 if not jac else rec < 40) or bool(num)
    elif l["col"]: ab = l["col"] != l0["col"] and (l["col"] == 1) or l["ws"][0].get("cap", False)
    elif l0["col"]: ab = True
    elif jac: ab = rec < 42
    else: ab = 38 < rec < 130 and not (l0["ws"][0].get("cap") and rec > 70) or num and rec > 20
    if not jac and l0 and l["y"] - l0["y"] > 95 and not l["col"]: ab = ab or bool(re.search(r"[.!?]$", l0["ws"][-1]["f"]))
    if not num and not jac and not l["col"] and "tit" not in (ant or {}) and re.match(r"[a-zà-ÿ]", l["ws"][0]["f"]): ab = False
    if jac and l0 and re.match(r"[a-zà-ÿ]", l["ws"][0]["f"]) and not re.search(r"\d\.?$|[.]$", l0["ws"][-1]["f"]): ab = False
    if ab or l0 is None:
        if l0 is None and "tit" not in (ant or {}) and ab: novo_par.add(n)
        P0.append({"ls": [l]})
    else: ant["ls"].append(l)
def forma():
    textos, res = {}, {}
    for n, P0 in paginas.items():
        bl = []; ws = []; notas = NOTAS.get(n, []); usadas = 0
        W0, H0 = DIM[n]
        for b in P0:
            if "tit" in b: bl.append(b["tit"]); continue
            linhas = []
            for l in b["ls"]:
                t = " ".join(acerta(w["f"], l, w) for w in l["ws"])
                for r, v in SIS: t = r.sub(v, t)
                linhas.append(t)
                for w in l["ws"]:
                    f = acerta(w["f"], l, w); k = dobra(partes(w["k"].replace("¬", "-"))[1])
                    viz = [dobra(partes("".join(w[q]))[1]) for q in "tg" if w[q]]
                    junto = any(v == dobra(partes(f)[1]) for v in viz) or "k2" in w
                    c = 100 if w.get("vul") or w.get("fixo") or not re.search(r"[^\W\d]", f) else (95 if junto else 64) if w["ok"] >= .7 else (64 if junto else 30)
                    x, y, la, al = w["b"]
                    for q in f.split(): ws.append((q, c, round(1000 * x / W0), round(1000 * y / H0), max(5, round(1000 * la / W0)), round(1000 * al / H0)))
            t = "\n".join(linhas)
            def poe(m):
                nonlocal usadas
                if usadas < len(notas): usadas += 1; return "^[" + notas[usadas - 1] + "]"
                return m[0]
            if notas: t = re.sub(r" ?\([\dla]\W{0,2}\)?\)", poe, t)
            bl.append(t)
        if usadas < len(notas): print("  notas:", n, usadas, "de", len(notas))
        t = unicodedata.normalize("NFC", "\n\n".join(bl).strip())
        t = re.sub(r"[\u0300-\u036f]", "", t)
        t = re.sub(r"(&|[OÓ6])[°»]", "&", t); t = re.sub(r"([?!]) ?[:?!;,](?=\s)", r"\1", t); t = re.sub(r"([,;:.]) \? ?(?=[a-zà-ÿ])", r"\1 ¿", t)
        t = re.sub(r"(?<=[^\s]) +([,;:.!?])", r"\1", t); t = re.sub(r" (['’])(?=\s)", "", t)
        t = re.sub(r"^(M|EXERCICIOS|EXIRCHNIOS)\n+", "", t)
        for a, v in TROCAS.get(n, []):
            if a not in t: print("  troca sem efeito:", n, repr(a))
            t = t.replace(a, v)
        textos[n] = re.sub(r"\n{3,}", "\n\n", re.sub(r" +\n", "\n", t)).strip() + "\n"; res[n] = ws
    return textos, res
from montar import linhas as _l
DIM = {n: _l(n)[:2] for n in range(1, 515)}
if __name__ == "__main__":
    textos, res = forma()
    if PAGINAS: novo_par -= set(PAGINAS); novo_par |= {n for n in PAGINAS if n in (7,)}
    for n, t in PAGINAS.items(): textos[n] = t.strip() + "\n"; res[n] = []
    print(tot, "palavras acertadas nas leituras;", len(TIL), "com til;", len(textos), "páginas")
    (W / "rel.txt").write_text("\n".join(map(str, rel)))
    d = LIVRO / "paginas"; d.mkdir(parents=True, exist_ok=True)
    for n in range(1, 515): (d / f"{n:04d}.txt").write_text(textos.get(n, "\n"), encoding="utf-8")
    freq = Counter(confianca.miolo(p).lower() for t in textos.values() for p in t.split())
    r = {n: (sum(w[1] for w in res.get(n, [])) / max(1, len(res.get(n, []))), res.get(n, [])) for n in range(1, 515)}
    confianca.salvar(LIVRO, confianca.calcular(r, {n: textos.get(n, "") for n in r}, freq))
    print("duvidosas:", sum(len(p["d"]) for p in confianca.carregar(LIVRO).values()))
    (W / "novo_par.txt").write_text(", ".join(map(str, sorted(novo_par))))
