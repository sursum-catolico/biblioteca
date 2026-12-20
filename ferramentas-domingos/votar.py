"""Escolhe a melhor leitura de cada palavra entre as três e corrige o latim bíblico pela Vulgata.
Grava /home/claude/w/fase2.json."""
import json, re, sys, unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from conferir import dobra, partes, W
F = {int(k): v for k, v in json.load(open(W / "fase1.json")).items()}
ES, LA, VUL = json.load(open(W / "vocab.json"))
HIF = "¬-"

def trata(t):
    """vícios constantes do Kraken neste livro"""
    t = t.replace("¬", "-").replace("‘", "").replace("ſ", "s")
    t = re.sub(r"(?<![xX])[âã]", "á", t); t = re.sub(r"(?<![xX])ê", "é", t); t = re.sub(r"(?<![xX])î", "í", t)
    t = re.sub(r"(?<![xX])[ôõ]", "ó", t); return re.sub(r"(?<![xX])û", "ú", t)

# palavras do próprio livro em que duas leituras concordam
LIVRO, FORMA = Counter(), Counter()
for n, (ls, _, _) in F.items():
    for l in ls:
        for w in l["ws"]:
            k = partes(trata(w["k"]))[1]
            if len(w["t"]) == 1 and partes(w["t"][0])[1] == k or len(w["g"]) == 1 and partes(w["g"][0])[1] == k:
                LIVRO[dobra(k)] += 1; FORMA[k.lower()] += 1
def conhece(w):
    """0 a 1: quão conhecida é a palavra"""
    d = dobra(w)
    if not d: return 0
    if re.fullmatch(r"\d+", d): return .5
    if len(d) == 1: return 1 if d in "aeoyuió&" else .1
    if LIVRO[d] >= 3: return 1
    v = ES.get(d, 0) + 2 * LA.get(d, 0)
    return .9 if v >= 4 else .7 if v >= 1 else .35 if LIVRO[d] else 0
def ok(w): return conhece(w) >= .7

def candidatos(w):
    """[(núcleo, peso)]: cada leitura com o seu voto"""
    v = Counter(); k = partes(trata(w["k"]))[1]
    v[k] += .75 + .6 * max(0, w["c"] - .5) * 2
    for q, p in (("t", .6), ("g", .5)):
        if w[q]:
            c = partes("".join(w[q]).replace("ſ", "s"))[1] if len(w[q]) == 1 else " ".join(partes(x)[1] for x in w[q])
            if c: v[c] += p
    return v

def escolher(w, antes="", depois=""):
    """antes/depois: o pedaço da palavra na linha vizinha, quando está cortada por hífen"""
    v = candidatos(w); k = partes(trata(w["k"]))[1]
    melhor, nota = k, -9
    for c, p in v.items():
        if " " in c:
            ps = c.split(" ")
            kn = min(conhece(x) for x in ps) if all(ps) else 0
            if dobra(c.replace(" ", "")) == dobra(k) and not ok(antes + k + depois): s = p + 1.1 * kn + .3
            elif re.sub(r"\W", "", dobra(c)) == re.sub(r"\W", "", dobra(k)): s = p + .5 * kn
            else: s = p + .9 * kn - .6
            if len(ps) == 2 and min(map(len, ps)) == 1 and ps[0] not in "aáyóoeé&" : s -= .6
        else:
            s = p + 1.2 * conhece(antes + c + depois)
            if re.search(r"[a-zà-ÿ][A-Z]|[^\W\d]\d|\d[^\W\d]|[^\w'’&-]", c): s -= .8
            # a mesma palavra com outros acentos: junta os votos
            s += sum(q * .5 for o, q in v.items() if o != c and dobra(o) == dobra(c))
        if len(k) >= 4 and len(dobra(c)) < .6 * len(dobra(k)): s -= 1.5
        if s > nota: melhor, nota = c, s
    return melhor, nota

toks = []           # fluxo único
for n in sorted(F):
    for li, l in enumerate(F[n][0]):
        for i, w in enumerate(l["ws"]):
            toks.append({**w, "n": n, "li": li, "ult": i == len(l["ws"]) - 1, "pri": i == 0})
mud = Counter()
i = 0
while i < len(toks):
    w = toks[i]; kt = trata(w["k"]); a, k, b = partes(kt)
    hif = w["ult"] and (kt.endswith("-") or any(x and x[-1].endswith("-") for x in (w["t"], w["g"])) and not re.search(r"[.,;:?!]$", kt)
                        and i + 1 < len(toks) and not ok(k)) and i + 1 < len(toks)
    if hif:
        p = toks[i + 1]; best = None
        for c1, p1 in candidatos(w).items():
            for c2, p2 in candidatos(p).items():
                if " " in c1 + c2 or not c1 or not c2: continue
                s = p1 + p2 + 1.8 * conhece(c1 + c2) - .8 * bool(re.search(r"[a-zà-ÿ][A-Z]|\d|[^\w'’-]", c1 + c2))
                if best is None or s > best[0]: best = (s, c1, c2)
        if best:
            w["f"] = a + best[1] + "-"; p["f"] = partes(trata(p["k"]))[0] + best[2] + partes(trata(p["k"]))[2]
            w["ok"] = p["ok"] = conhece(best[1] + best[2]); w["hif"] = True
            i += 1 if toks[i + 1]["ult"] and p["f"].endswith("-") else 2
            continue
    if "f" in w: i += 1; continue
    c, s = escolher(w)
    w["ok"] = min(conhece(x) for x in c.split()) if c.split() else 0
    w["f"] = a + c + b
    i += 1
# pontuação: a do Kraken, salvo quando as outras duas concordam em outra
for w in toks:
    if len(w["t"]) == 1 and len(w["g"]) == 1 and not w.get("hif"):
        pt, pg = partes(w["t"][0])[2].strip(), partes(w["g"][0])[2].strip()
        a, c, b = partes(w["f"])
        if pt == pg and pt != b and pt in (",", ".", ";", ":", "?", "!"): w["f"] = a + c + pt

# ---------- latim bíblico pela Vulgata
VD = [dobra(x) for x in VUL]
IDX = defaultdict(list)
for i in range(len(VD) - 2): IDX[VD[i], VD[i+1], VD[i+2]].append(i)
fluxo = []          # palavras inteiras: (núcleo, [índices em toks])
for i, w in enumerate(toks):
    c = partes(w["f"])[1]
    if fluxo and fluxo[-1][2]: fluxo[-1] = (fluxo[-1][0] + c, fluxo[-1][1] + [i], w.get("hif", False)); continue
    for q in c.split(" "): fluxo.append((q, [i], w.get("hif", False)))
FD = [dobra(x[0]) for x in fluxo]
latina = lambda d: LA.get(d, 0) > 8 * ES.get(d, 0) + 1 or d in ("et", "in", "est", "non", "ad", "&")
def acentuar(v, orig):
    """palavra da Vulgata com o acento e a maiúscula da impressão"""
    o = unicodedata.normalize("NFC", orig)
    s = v.lower()
    ai = [j for j, c in enumerate(o.lower()) if c in "áéíóúàèìòùâêîôû"]
    if ai:
        j = ai[0] + (len(s) - len(o) if ai[0] > len(o) / 2 else 0)
        if 0 <= j < len(s) and s[j] in "aeiou": s = s[:j] + "áéíóú"["aeiou".index(s[j])] + s[j+1:]
    return s[:1].upper() + s[1:] if o[:1].isupper() or v[:1].isupper() else s
trocas = []; lat = [False] * len(fluxo); i = 0
pode = lambda x: x.replace("j", "i").replace("v", "u")
def grafia(x):
    """variantes de ortografia do Missal (charitas, cœlum, exultet, lacryma): ficam como na impressão"""
    x = pode(x).replace("oe", "ae").replace("ch", "c").replace("th", "t").replace("exs", "ex").replace("y", "i").replace("ph", "f").replace("xp", "p").replace("ss", "s")
    x = re.sub(r"^(ad|as|ac|af|al|am|an|ap|at)(?=[bcdfglmnpqrst])", "a", x); return re.sub(r"(.)\1", r"\1", x).replace("ci", "ti")
while i < len(FD) - 2:
    cand = IDX.get((FD[i], FD[i+1], FD[i+2]), [])
    if FD[i+1] == "&": cand = IDX.get((FD[i], "et", FD[i+2]), [])
    if not cand or len(cand) > 60 or sum(latina(x) for x in FD[i:i+3]) < 2: i += 1; continue
    # estende cada candidato para os dois lados, e fica com o melhor
    def estende(p):
        pares, f, v, falhas = [], i, p, 0
        while f < len(FD) and v < len(VD) and falhas < 3:
            d = "et" if FD[f] in ("&",) else FD[f]
            r = SequenceMatcher(None, pode(d), pode(VD[v]), autojunk=False).ratio() if d != VD[v] else 1
            if r >= .5 or len(VD[v]) <= 3 and len(d) <= 4 and f + 1 < len(FD) and v + 1 < len(VD) and FD[f+1] == VD[v+1]:
                pares.append((f, v, r)); f += 1; v += 1; falhas = 0
            else:
                for df, dv in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2), (2, 0), (0, 2), (2, 2)):
                    if f + df + 1 < len(FD) and v + dv + 1 < len(VD) and SequenceMatcher(None, FD[f+df], VD[v+dv], autojunk=False).ratio() > .8 \
                       and SequenceMatcher(None, FD[f+df+1], VD[v+dv+1], autojunk=False).ratio() > .6:
                        if df == dv == 1: pares.append((f, v, r))
                        f += df; v += dv; falhas += 1; break
                else: break
        return pares
    m = max((estende(p) for p in cand), key=lambda ps: sum(r for _, _, r in ps))
    if len(m) < 4: i += 1; continue
    for f, v, r in m:
        lat[f] = True
        o, alvo = fluxo[f][0], VUL[v]
        if FD[f] == VD[v]: continue
        if VD[v] == "et":
            if len(FD[f]) <= 4 and not latina(FD[f]): trocas.append((f, "&", o))
            continue
        if r < .4 and len(FD[f]) > 3: continue
        # duas palavras coladas na leitura
        sim = lambda x: SequenceMatcher(None, pode(FD[f].replace("&", "et")), pode(x), autojunk=False).ratio()
        if len(FD[f]) >= len(VD[v]) + 2:
            ant, seg = VD[v-1] + VD[v], VD[v] + VD[v+1]
            viz = {x[1] for x in m}
            op = [(sim(VD[v]) + .04, alvo)] + ([(sim(ant), VUL[v-1] + " " + alvo)] if v - 1 not in viz else []) + ([(sim(seg), alvo + " " + VUL[v+1])] if v + 1 not in viz else [])
            b = max(op)
            if " " in b[1]:
                trocas.append((f, " ".join("&" if x == "et" else x for x in b[1].split()) if b[0] < 1 else b[1], o)); continue
            if b[0] < .75: continue
        if grafia(FD[f]) == grafia(VD[v]): continue
        firme = LIVRO[FD[f]] >= 2 and LA.get(FD[f], 0) >= 3       # outra palavra latina boa: variante do Missal
        if pode(FD[f]) == pode(VD[v]) or firme and r < .85: continue
        if LA.get(FD[f], 0) >= 20 and len(FD[f]) > 2 and r < .9: continue
        trocas.append((f, acentuar(alvo, o), o))
    i = m[-1][0] + 1
for f, novo, o in trocas:
    ix = fluxo[f][1]
    if len(ix) == 1:
        a, c, b = partes(toks[ix[0]]["f"]); ps = c.split(" ")
        if o in ps: ps[ps.index(o)] = novo
        toks[ix[0]].update(f=a + " ".join(ps) + b, ok=1, vul=True)
    elif len(ix) == 2:
        a, c, b = partes(toks[ix[0]]["f"]); a2, c2, b2 = partes(toks[ix[1]]["f"])
        # corte no mesmo lugar, acertado pela semelhança
        p = min(range(1, len(novo)), key=lambda p: -SequenceMatcher(None, dobra(novo[:p]), dobra(c)).ratio() - SequenceMatcher(None, dobra(novo[p:]), dobra(c2)).ratio()) if len(novo) > 1 else 1
        toks[ix[0]].update(f=a + novo[:p] + "-", ok=1, vul=True); toks[ix[1]].update(f=a2 + novo[p:] + b2, ok=1, vul=True)
for f, v in enumerate(lat):
    if v:
        for i in fluxo[f][1]: toks[i]["lat"] = True
if __name__ == "__main__":
    print(len(toks), "palavras;", sum(partes(trata(w["k"]))[1] != partes(w["f"])[1] for w in toks), "trocadas;", len(trocas), "pela Vulgata;",
          sum(w["ok"] < .7 for w in toks), "desconhecidas;", sum(lat), "de latim bíblico")
    json.dump([toks, {n: [[{q: l[q] for q in ("y", "x", "x2", "col", "a")} for l in F[n][0]], F[n][1], F[n][2]] for n in F}], open(W / "fase2.json", "w"), ensure_ascii=False)
    import random; random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    d = [w for w in toks if partes(trata(w["k"]))[1] != partes(w["f"])[1]]
    print(" | ".join(f"{w['k']}→{w['f']}" for w in random.sample(d, 130)))
    print(); print(" | ".join(w["f"] for w in random.sample([w for w in toks if w["ok"] < .7], 130)))
    print(); print(" | ".join(f"{o}→{n}" for _, n, o in random.sample(trocas, 130)))
