"""Compara três leituras (Kraken, Tesseract e o OCR do Google) palavra por palavra e corrige o latim das
leituras bíblicas pela Vulgata. Grava /home/claude/w/fase1.json: {página: [linha, …]}."""
import json, re, sys, unicodedata, csv
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from multiprocessing import Pool
from pathlib import Path
import montar
W = Path("/home/claude/w")

def dobra(t):
    t = t.lower().replace("æ", "ae").replace("œ", "oe").replace("ñ", "ñ".upper())
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn" or c == "\u0303" and False)
    return t.replace("Ñ", "ñ")
LIMPA = re.compile(r"^([^\w&]*)(.*?)([^\w&]*)$", re.S)
def partes(t):
    m = LIMPA.match(t); return m[1], m[2], m[3]

# ---------- vocabulário
def vocab():
    es, la = Counter(), Counter()
    for f in list(Path("/home/claude/ano-cristiano/fiel").glob("*.txt")) + list(Path("/home/claude/ano-cristiano/fontes").glob("*/*.txt")):
        peso = 5 if "fiel" in str(f) else 1
        for w in re.findall(r"[^\W\d_]+", f.read_text(encoding="utf-8")): es[dobra(w)] += peso
    es = Counter({w: n for w, n in es.items() if n >= 4})
    for w in (W / "dw/spa_old.txt").read_text().split():
        if w.isalpha() and len(w) > 3 and w[1:].islower(): es[dobra(w.replace("ſ", "s"))] += 1
    from wordfreq import top_n_list
    for w in top_n_list("es", 60000): es[dobra(w)] += 1
    V = json.loads((W / "vg/package/vulgate.json").read_text())
    vul = []
    for L, b in V["booksData"].items():
        for c, cap in enumerate(b["chaptersData"]):
            for v, t in enumerate(cap or []):
                for w in re.findall(r"[^\W\d_]+", t or ""): vul.append(w); la[dobra(w)] += 1
    for w in (W / "dw/lat.txt").read_text().split():
        if w.isalpha() and len(w) > 4 and w[1:].islower(): la[dobra(w.replace("ſ", "s"))] += 0.5
    return es, la, vul

def tess(n):
    out = []
    for r in (W / f"ts/{n}.tsv").read_text().splitlines()[1:]:
        c = r.split("\t")
        if c[0] == "5" and c[11].strip(): out.append((c[11], *map(int, c[6:10])))
    return out
def google():
    pags, at = {}, 0
    for l in (W / "g.html").read_text().splitlines():
        if "<page" in l: at += 1; pags[at] = []
        m = re.search(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', l)
        if m:
            x, y, X, Y = [float(v) * 300 / 72 for v in m.groups()[:4]]
            import html
            pags[at].append((html.unescape(m[5]), x, y, X - x, Y - y))
    return pags

def na_linha(ws, l):
    p = [w for w in ws if l["y"] - 46 < w[2] + w[4] / 2 < l["y"] + 10 and l["x"] - 12 < w[1] + w[3] / 2 < l["x2"] + 12]
    p.sort(key=lambda w: w[1])
    out = []
    for w in p:                               # sinais soltos colam na palavra anterior
        if out and not re.search(r"[\w&]", w[0]) and not re.match(r"[¿¡(„\"«]", w[0]): out[-1] += w[0]
        else: out.append(w[0])
    return out

def alinhar(a, b):
    """para cada palavra de a, as palavras de b (0, 1 ou 2) que lhe correspondem"""
    A, B = [dobra(partes(x)[1]) or x for x in a], [dobra(partes(x)[1]) or x for x in b]
    n, m = len(A), len(B)
    sim = lambda x, y: SequenceMatcher(None, x, y, autojunk=False).ratio()
    D = [[(0, None)] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        for j in range(m + 1):
            if not i and not j: continue
            op = []
            if i: op.append((D[i-1][j][0] - .25, (1, 0)))
            if j: op.append((D[i][j-1][0] - .25, (0, 1)))
            if i and j: op.append((D[i-1][j-1][0] + sim(A[i-1], B[j-1]) * 1.2 - .2, (1, 1)))
            if i and j > 1: op.append((D[i-1][j-2][0] + sim(A[i-1], B[j-2] + B[j-1]) * 1.2 - .25, (1, 2)))
            D[i][j] = max(op)
    r, i, j = [[] for _ in a], n, m
    while i or j:
        di, dj = D[i][j][1]
        if di: r[i-1] = b[j-dj:j] if dj else []
        i -= di; j -= dj
    return r

def fase(n):
    corpo, margem, limites, pe = montar.pagina(n); NOVAS = []
    T, G = TT[n], GG[n]
    out = []
    # linhas inteiras que o Kraken pulou: espaço de duas linhas com texto nas outras duas leituras
    for a, b in zip(list(corpo), list(corpo)[1:]):
        if a["col"] == b["col"] and 100 < b["y"] - a["y"] < 260:
            for q in range(1, round((b["y"] - a["y"]) / 58)):
                y = a["y"] + 58 * q + (b["y"] - a["y"] - 58 * round((b["y"] - a["y"]) / 58)) * q / round((b["y"] - a["y"]) / 58)
                i, f = (limites[0](y), limites[1](y)) if a["col"] == 0 else (min(a["x"], b["x"]), max(a["x2"], b["x2"]))
                L = {"y": y, "x": i, "x2": f}
                t, g = na_linha(T, L), na_linha(G, L)
                junto = SequenceMatcher(None, dobra("".join(t)), dobra("".join(g)), autojunk=False).ratio()
                if len("".join(g)) > 12 and junto > .55:
                    ws = [w for w in T if y - 46 < w[2] + w[4] / 2 < y + 10 and i - 12 < w[1] + w[3] / 2 < f + 12]
                    ws.sort(key=lambda w: w[1])
                    NOVAS.append((n, " ".join(t), " ".join(g)))
                    corpo.insert(corpo.index(b), {"ws": [[w[0], .5, *w[1:]] for w in ws], "y": y, "a": 60, "x": ws[0][1], "x2": ws[-1][1] + ws[-1][3], "col": a["col"], **({"meio": a["meio"]} if "meio" in a else {})})
    # pontas de linha que o Kraken perdeu
    for q, l in enumerate(corpo):
        f = limites[1](l["y"]) if l["col"] != 1 else l["meio"] - 8
        seg = corpo[q + 1] if q + 1 < len(corpo) else None
        if f - l["x2"] > 42:
            L = {"y": l["y"], "x": l["x2"] + 14, "x2": f}
            t, g = na_linha(T, L), na_linha(G, L)
            junto = SequenceMatcher(None, dobra("".join(t)), dobra("".join(g)), autojunk=False).ratio() if t and g else 0
            if junto > .5 and re.search(r"[^\W\d]{2}", "".join(g)):
                ws = sorted([w for w in T if l["y"] - 46 < w[2] + w[4] / 2 < l["y"] + 10 and L["x"] - 12 < w[1] + w[3] / 2 < f + 12], key=lambda w: w[1])
                NOVAS.append((n, "ponta", montar.txt(l)[-20:], " ".join(t), " ".join(g)))
                l["ws"] += [[w[0], .5, *w[1:]] for w in ws]; l["x2"] = ws[-1][1] + ws[-1][3]
    for l in corpo:
        k = [w[0] for w in l["ws"]]
        t, g = alinhar(k, na_linha(T, l)), alinhar(k, na_linha(G, l))
        out.append({"y": round(l["y"]), "x": l["x"], "x2": l["x2"], "col": l["col"], "a": l["a"],
                    "ws": [{"k": w[0], "c": w[1], "b": w[2:], "t": t[i], "g": g[i]} for i, w in enumerate(l["ws"])]})
    return n, out, [montar.txt(l) for l in margem], [montar.txt(l) for l in pe], NOVAS

if __name__ == "__main__":
    GG = google(); TT = {n: tess(n) for n in range(1, 515)}
    with Pool(2) as p: res = p.map(fase, range(3, 508), chunksize=8)
    json.dump({n: [c, m, pe] for n, c, m, pe, _ in res}, open(W / "fase1.json", "w"), ensure_ascii=False)
    print(len(res), Counter(" ".join(pe) for _, _, _, pe, _ in res).most_common(5))
    for *_, nv in res:
        for x in nv: print(x)
    E, L, V = vocab(); print(len(E), len(L), len(V))
    json.dump([E, L, V], open(W / "vocab.json", "w"), ensure_ascii=False)
