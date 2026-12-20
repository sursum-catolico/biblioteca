"""OCR com Kraken (CATMuS-Print), dividido em partes: python ocr_kraken.py PARTE TOTAL PDF"""
import json, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
parte, total, pdf = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
img, sai = Path("/tmp/m"), Path("saida"); img.mkdir(); sai.mkdir()
N = 514
for n in range(1, N + 1):
    if n % total != parte: continue
    subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-singlefile", "-f", str(n), "-l", str(n), pdf, str(img / f"{n:04d}")], check=True)
    f = img / f"{n:04d}.png"
    im = Image.open(f); w, h = im.size
    im.paste(255, (0, int(h * .935), w, h)); im.save(f)      # marca do Google
modelo = next((Path.home() / ".local/share").rglob("catmus-print*.mlmodel"))
subprocess.run(["kraken", "-a", "-I", str(img / "*.png"), "-o", ".xml", "segment", "-bl", "ocr", "-m", str(modelo)], check=True)
for p in sorted(img.glob("*.png")):
    n = p.stem
    x = img / f"{n}.xml"
    if not x.exists(): x = img / f"{n}.png.xml"
    if not x.exists(): print("sem xml", n); continue
    r = ET.parse(x).getroot(); ls = []
    for el in r.iter(): el.tag = el.tag.split("}")[-1]
    for tl in r.iter("TextLine"):
        ws = [[s.get("CONTENT", ""), round(float(s.get("WC", 0)), 2)] + [round(float(s.get(k))) for k in ("HPOS", "VPOS", "WIDTH", "HEIGHT")]
              for s in tl.iter("String") if s.get("HPOS") and s.get("CONTENT", "").strip()]
        if ws:
            ls.append({"x": round(float(tl.get("HPOS") or 0)), "y": round(float(tl.get("VPOS") or 0)), "l": round(float(tl.get("WIDTH") or 0)),
                       "a": round(float(tl.get("HEIGHT") or 0)), "b": tl.get("BASELINE", ""), "p": ws})
    w, h = Image.open(p).size
    (sai / f"{n}.json").write_text(json.dumps({"w": w, "h": h, "linhas": ls}, ensure_ascii=False, separators=(",", ":")))
print(len(list(sai.iterdir())))
