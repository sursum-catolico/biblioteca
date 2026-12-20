"""Capitulares: linhas logo depois de um título (a letra grande sai errada no OCR)."""
import re
from conferir import dobra, partes
def inicios(gerar):
    """[(n, índice da linha, índice da 2ª linha)] das linhas com capitular"""
    out = []
    for n, (ls, fora, tit, _) in sorted(gerar.pag.items()):
        ids = [i for i, l in enumerate(ls) if id(l) not in fora]
        alvo = set()
        for i in tit:
            if any(re.search("Jacul", t) for t in tit[i]): continue
            s = [k for k in ids if k > i or n == 7]
            if s: alvo.add(s[0]); 
            if "Oracion" in tit[i][-1]: 
                # o castelhano começa depois do espaço
                y0 = ls[s[0]]["y"]
                for a, b in zip(s, s[1:]):
                    if ls[b]["col"] == 1 and (ls[b]["y"] - ls[a]["y"] > 88 or ls[a]["col"] == 2) and ls[b]["y"] - y0 < 900: alvo.add(b); break
        for i in sorted(alvo):
            seg = next((k for k in ids if k > i and ls[k]["col"] == ls[i]["col"]), None)
            out.append((n, i, seg))
    return out
AUTO = [(r"Onsid", "Considera"), (r"CO?[nm]sid", "Considera"), (r"[A-Z]{0,3}\W?R?[aA]t?re[srn]|HRates|Rates", "Fratres"), (r"[EeOV]{1,3}[ñn]or", "Señor"), (r"P?[Rr]eces", "Preces"),
        (r"[MO]{0,2}[Mm]nipotens|Muipotens", "Omnipotens")]
def auto(ws):
    """(nº de palavras trocadas, texto) ou None"""
    a, c, b = partes(ws[0]["f"])
    for r, t in AUTO:
        if re.match(r"^[^\w]*[\dIVA]?\W*" + r, c) or re.search(r + r"\w*$", c) and len(c) < len(t) + 4: return 1, t + b
    if re.fullmatch(r"[A-Z/]{0,2}N?(illo|ilio|ello|ilto)", c): return 1, "In illo" + b
    if len(ws) > 1 and re.fullmatch(r"[A-Z]{0,2}[NU]", c) and re.match("illo|di", ws[1]["f"]): return 1, "In"
    return None
