"""Render 1080x1350 black/white posts from posts.csv  (columns: id,label,headline,support)
Headline words inside [brackets] get the white highlight box.
Usage: python3 make_posts.py posts.csv out_folder"""
import csv, re, sys, os
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
FD = "/usr/share/fonts/truetype/google-fonts/"
BOLD = FD + "Poppins-Bold.ttf"
HANDLE = "@1percentdaily"
GREY = (138, 138, 138)
MAXW = 900

def f(size): return ImageFont.truetype(BOLD, size)

def tokens(text):
    out, hl = [], False
    for part in re.findall(r"\[|\]|[^\s\[\]]+", text):
        if part == "[": hl = True
        elif part == "]": hl = False
        else: out.append((part, hl))
    return out

def wrap(toks, font, d, maxw):
    lines, cur = [], []
    for w, hl in toks:
        trial = cur + [(w, hl)]
        if d.textlength(" ".join(x[0] for x in trial), font=font) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur); cur = [(w, hl)]
    if cur: lines.append(cur)
    return lines

def render(label, headline, support, path):
    img = Image.new("RGB", (W, H), "black"); d = ImageDraw.Draw(img)
    d.text((W/2, 172), label, font=f(40), fill=GREY, anchor="mm")
    toks = tokens(headline)
    for size in range(132, 60, -4):
        font = f(size); lines = wrap(toks, font, d, MAXW)
        if len(lines) <= 4 and all(d.textlength(" ".join(x[0] for x in l), font=font) <= MAXW for l in lines): break
    lh = int(size * 1.2); total = lh * len(lines)
    top = 640 - total / 2
    for i, line in enumerate(lines):
        base = top + i * lh + size * 0.88
        # split into runs of same highlight flag
        runs, cur = [], [line[0]]
        for t in line[1:]:
            if t[1] == cur[-1][1]: cur.append(t)
            else: runs.append(cur); cur = [t]
        runs.append(cur)
        sp = d.textlength(" ", font=font)
        widths = [d.textlength(" ".join(x[0] for x in r), font=font) for r in runs]
        tw = sum(widths) + sp * (len(runs) - 1)
        x = (W - tw) / 2
        for r, rw in zip(runs, widths):
            txt = " ".join(x_[0] for x_ in r)
            if r[0][1]:
                capt = base - size * 0.70
                d.rectangle([x - 16, capt - 22, x + rw + 16, base + 22], fill="white")
                d.text((x, base), txt, font=font, fill="black", anchor="ls")
            else:
                d.text((x, base), txt, font=font, fill="white", anchor="ls")
            x += rw + sp
    d.line([(490, 1012), (590, 1012)], fill=GREY, width=4)
    ss = 52; sf = f(ss)
    while d.textlength(support, font=sf) > MAXW and " " in support and len(wrap(tokens(support), sf, d, MAXW)) > 2: ss -= 2; sf = f(ss)
    sl = wrap(tokens(support), sf, d, MAXW); y = 1088 - (len(sl) - 1) * 32
    for l in sl:
        d.text((W/2, y), " ".join(x[0] for x in l), font=sf, fill="white", anchor="mm"); y += 64
    d.text((W/2, 1282), HANDLE, font=f(34), fill=GREY, anchor="mm")
    img.save(path)

if __name__ == "__main__":
    src, outdir = sys.argv[1], sys.argv[2]; os.makedirs(outdir, exist_ok=True)
    for r in csv.DictReader(open(src, newline="", encoding="utf-8")):
        render(r["label"], r["headline"], r["support"], f"{outdir}/post_{int(r['id']):03d}.png")
