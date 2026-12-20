"""Monta o corpo de cada página a partir das linhas do Kraken: separa as notas de margem, tira cabeçalho,
assinatura de caderno e palavra de chamada, e lê cada coluna por inteiro nos trechos em duas colunas.
Precisa das imagens das páginas a 300 dpi em IMG (pdftoppm -r 300 -gray)."""
import json, re, statistics as st, sys, unicodedata
from pathlib import Path
import cv2, numpy as np
AQUI = Path(__file__).parent
IMG = Path("/home/claude/w/im")

def base(l):
    n = [float(v) for v in l["b"].replace(",", " ").split()]
    return st.mean(n[1::2]) if n else l["y"] + l["a"] * .7

def txt(l): return " ".join(w[0] for w in l["ws"])

def linhas(n):
    d = json.loads((AQUI / "linhas" / f"{n:04d}.json").read_text())
    ls = []
    for l in d["linhas"]:
        ws = [[unicodedata.normalize("NFC", w[0]), *w[1:]] for w in l["p"] if w[0].strip()]
        if ws: ls.append({"ws": ws, "y": base(l), "x": ws[0][2], "x2": ws[-1][2] + ws[-1][4], "a": l["a"]})
    return d["w"], d["h"], ls

def pagina(n):
    W, H, ls = linhas(n)
    im = cv2.imread(str(IMG / f"{n}.png"), 0)
    longas = [l for l in ls if l["x2"] - l["x"] > 950 and l["x2"] - l["x"] < 1230]
    if len(longas) < 4: longas = [l for l in ls if l["x2"] - l["x"] > 950]
    if not longas: return [], [], (0, W)
    impar = (n - 6) % 2 == 1            # página ímpar: margem à direita
    # limites locais (a página entorta): reta ajustada
    def reta(f):
        ys, vs = [l["y"] for l in longas], [f(l) for l in longas]
        m = st.median(vs)
        p = [(y, v) for y, v in zip(ys, vs) if abs(v - m) < 45]
        if len(p) < 6 or max(a for a, _ in p) - min(a for a, _ in p) < 500: return lambda y: m
        a, b = np.polyfit(*zip(*p), 1)
        if abs(a) > .06: return lambda y: m
        return lambda y: a * y + b
    ini, fim = reta(lambda l: l["x"]), reta(lambda l: l["x2"])
    if not 1105 < fim(1100) - ini(1100) < 1175:      # página quase toda em colunas: confia no lado sem notas de margem
        i0, f0 = ini, fim
        if impar: fim = lambda y: i0(y) + 1138
        else: ini = lambda y: f0(y) - 1138
    corpo, margem = [], []
    for l in ls:
        i, f = ini(l["y"]), fim(l["y"])
        dentro, fora = [], []
        for w in l["ws"]:
            cx = w[2] + w[4] / 2
            (dentro if n < 7 else fora if (cx > f + 14 if impar else cx < i - 14) else dentro).append(w)
        for p, dest in ((dentro, corpo), (fora, margem)):
            if p: dest.append({"ws": p, "y": l["y"], "a": l["a"], "x": p[0][2], "x2": p[-1][2] + p[-1][4]})
    corpo.sort(key=lambda l: l["y"])
    # cabeçalho e número
    topo = min((l["y"] for l in longas), default=0)
    cab = [l for l in corpo if l["y"] < 260 and re.search(r"(?i)^\W*\d{0,3}\W*(e?x[eé]r[a-z]?[cg]|d[eé][vb][oóô]|\w{0,3}voto)", txt(l))]
    ycab = cab[0]["y"] if cab else 0
    corpo = [l for l in corpo if l not in cab and not (l["y"] < ycab + 30 and len(txt(l)) < 14)]
    if not cab:
        corpo = [l for l in corpo if not (l["y"] < topo - 25 and len(txt(l)) < 6)]
        while corpo and corpo[0]["x"] > ini(corpo[0]["y"]) + 250 and corpo[0]["x2"] - corpo[0]["x"] < 420 and corpo[0]["y"] < 230 \
                and not re.search(r"DOM|MED|NOT|PUN|PRO|JAC|REF|SAB|PRIM|MIE|JUE|VIE", txt(corpo[0])): corpo.pop(0)
    # ciscos
    corpo = [l for l in corpo if sum(c.isalnum() for c in txt(l)) >= 2 or (l["x2"] - l["x"] > 12 and re.search(r"[\w,.-]", txt(l)) and any(abs(l["y"] - o["y"]) < 25 and o is not l for o in corpo) and txt(l) not in ('"',))]
    # rodapé: assinatura e palavra de chamada
    cheias = [l for l in corpo if l["x2"] - l["x"] > 330 or l["x"] < ini(l["y"]) + 140]
    pe = []
    if corpo:
        ult = max((l["y"] for l in corpo if l["x2"] - l["x"] > 420), default=0)
        for l in list(corpo):
            if l["y"] > 1850 and (l["y"] > ult + 22) and l["x2"] - l["x"] < 330 and (l["x"] > ini(l["y"]) + 380 or len(txt(l)) < 3):
                pe.append(l); corpo.remove(l)
    # juntar pedaços da mesma linha
    i = 1
    while i < len(corpo):
        a, b = corpo[i - 1], corpo[i]
        if abs(a["y"] - b["y"]) < 24 and (a["x2"] <= b["x"] + 20 or b["x2"] <= a["x"] + 20):
            a["ws"] = sorted(a["ws"] + b["ws"], key=lambda w: w[2]); a["y"] = (a["y"] + b["y"]) / 2
            a["x"], a["x2"] = min(a["x"], b["x"]), max(a["x2"], b["x2"]); del corpo[i]
        else: i += 1
    # duas colunas: faixa branca vertical no meio, em 3 ou mais linhas seguidas
    esc = im < 140
    def vao(l):
        y, c = int(l["y"]), int((ini(l["y"]) + fim(l["y"])) / 2)
        f = esc[max(0, y - 34):y + 8, c - 75:c + 75].sum(0) > 1
        return c - 75, f
    vs = [vao(l) for l in corpo]
    meio = [None] * len(corpo)
    def largura(q):
        a, f = vs[q]; y = corpo[q]["y"]; c = (ini(y) + fim(y)) / 2; m = p = at = 0
        for k, v in enumerate(list(~f) + [False]):
            if v: at += 1
            else:
                if at > m: m, p = at, k - at / 2
                at = 0
        return m if abs(a + p - c) < 48 else 0
    def livre(i, j):
        """x do centro da faixa branca comum às linhas i..j (largura >= 24), ou None"""
        if any(re.match(r"^\W*\(\d\)\s*\S", txt(l)) and l["y"] > 1900 for l in corpo[i:j + 1]): return None
        x0 = min(v[0] for v in vs[i:j + 1]); ac = np.zeros(400, bool)
        for a, f in vs[i:j + 1]:
            ac[a - x0:a - x0 + 150] |= f
        ok = ~ac[:max(v[0] for v in vs[i:j+1]) - x0 + 150]
        m, c, atual = 0, 0, 0
        for k, v in enumerate(list(ok) + [False]):
            if v: atual += 1
            else:
                if atual > m: m, c = atual, k - atual / 2
                atual = 0
        return x0 + c if m >= 22 else None
    i = 0
    while i < len(corpo):
        # cresce em janelas de 3 linhas para acompanhar a página torta
        j = i
        if i + 1 < len(corpo) and livre(i, min(i + 1, len(corpo) - 1)) is not None:
            j = i + 1
            while j + 1 < len(corpo) and livre(max(i, j - 1), j + 1) is not None: j += 1
            lados = sum(1 for l in corpo[i:j + 1] if l["x2"] - l["x"] > 700)
            esqs = sum(1 for l in corpo[i:j + 1] if l["x"] <= ini(l["y"]) + 160 or l["x"] > ini(l["y"]) + 500)
            ambos = sum(1 for q in range(i, j + 1) if not txt(corpo[q]).isupper() and (c := livre(q, q)) is not None and any(w[2] + w[4] / 2 < c for w in corpo[q]["ws"]) and any(w[2] + w[4] / 2 > c for w in corpo[q]["ws"]))
            if st.median(largura(q) for q in range(i, j + 1)) >= 38 and ambos >= 3 and ambos >= (j - i + 1) * .55 and lados >= (j - i + 1) * .5 and esqs >= (j - i + 1) * .7:
                for k in range(i, j + 1): meio[k] = livre(max(i, k - 1), min(j, k + 1)) or livre(k, k)
                for k, viz in ((i - 1, i), (j + 1, j)):      # primeira e última linhas, com vão mais estreito
                    if 0 <= k < len(corpo) and meio[k] is None and abs(corpo[k]["y"] - corpo[viz]["y"]) < 80 and not txt(corpo[k]).isupper():
                        y, c = int(corpo[k]["y"]), int(meio[viz])
                        f = esc[max(0, y - 34):y + 8, c - 42:c + 42].sum(0) > 1
                        m, p, at = 0, 0, 0
                        for q, v in enumerate(list(~f) + [False]):
                            if v: at += 1
                            else:
                                if at > m: m, p = at, q - at / 2
                                at = 0
                        if m >= 11: meio[k] = c - 42 + p
                i = max(j + 1, i + 1)
                if i < len(corpo) and meio[i] is not None: i += 1
                continue
        i += 1
    out, k = [], 0
    while k < len(corpo):
        if meio[k] is None:
            corpo[k]["col"] = 0; out.append(corpo[k]); k += 1; continue
        e = k
        while e < len(corpo) and meio[e] is not None and (e == k or corpo[e]["y"] - corpo[e - 1]["y"] < 88): e += 1
        esq, dir_ = [], []
        for q in range(k, e):
            l = corpo[q]
            ws = []
            for w in l["ws"]:          # «la,,que»: fim de uma coluna colado ao começo da outra
                m = re.match(r'^([^\W\d]+[-,.;]?)(,,|"|»|„)(\S*)$', w[0])
                if m and w[2] - 30 < meio[q] < w[2] + w[4] + 60 and abs(w[2] + w[4] / 2 - meio[q]) < 130:
                    ws.append([m[1], w[1], w[2], w[3], max(5, int(meio[q] - w[2] - 10)), w[5]])
                    if m[3]: ws.append([m[3], w[1], int(meio[q] + 10), w[3], max(5, int(w[2] + w[4] - meio[q] - 10)), w[5]])
                else: ws.append(w)
            A = [w for w in ws if w[2] + w[4] / 2 < meio[q]]; B = [w for w in ws if w[2] + w[4] / 2 >= meio[q]]
            for z, w in enumerate(A[:-1]):      # depois de palavra cortada, é da outra coluna
                if re.search(r"[¬-]$", w[0]) and w[2] + w[4] > meio[q] - 190: A, B = A[:z + 1], A[z + 1:] + B; break
            for z, w in enumerate(A):           # aspas de começo de linha: idem
                if z and re.match(r'^(,,|"|»|„)', w[0]) and w[2] > meio[q] - 150: A, B = A[:z], A[z:] + B; break
            for P, D, c in ((A, esq, 1), (B, dir_, 2)):
                if P: D.append({"ws": P, "y": l["y"], "a": l["a"], "x": P[0][2], "x2": P[-1][2] + P[-1][4], "col": c, "meio": meio[q]})
        out += esq + dir_; k = e
    return out, margem, (ini, fim), pe

if __name__ == "__main__":
    for n in map(int, sys.argv[1:]):
        c, m, (i, f), pe = pagina(n)
        print("=====", n, round(i(1000)), round(f(1000)))
        for l in c: print(f"{l['col']}{l['x']-i(l['y']):6.0f}{l['x2']-f(l['y']):6.0f}{l['y']:6.0f}", txt(l))
        print("  margem:", " | ".join(txt(l) for l in m), "  pé:", " | ".join(txt(l) for l in pe))
