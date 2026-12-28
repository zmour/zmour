"""Génère une vidéo de présentation simulée (MP4 1280x720, ~22 s) d'une app Splunkbase
à partir du texte de son post LinkedIn.

Usage : python3 make_video.py post.txt out.mp4
Le texte du post doit suivre le modèle de la file d'attente LinkedIn :
  ligne 1 « App #N · <emoji> <accroche> », un paragraphe « <Nom> is now live on Splunkbase: ... »,
  étapes 1⃣ 2⃣ 3⃣, puces 🔹, ligne ✅ de compatibilité, lien 👉 https://splunkbase.splunk.com/app/<id>.
"""
import math, random, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 24
BG, PANEL, BORDER = (11, 18, 32), (20, 29, 46), (38, 52, 76)
ACC, ACC2, TXT, MUTED = (255, 106, 0), (34, 197, 94), (241, 245, 249), (148, 163, 184)
SERIES = [(56, 189, 248), (255, 106, 0), (34, 197, 94), (168, 85, 247)]
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}


def F(w, s):
    if (w, s) not in _fc:
        _fc[(w, s)] = ImageFont.truetype(f"{FD}Inter-{w}.otf", s)
    return _fc[(w, s)]


def clean(s):
    # retire emojis et symboles que la police ne sait pas dessiner
    s = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u20E3\u2B50\u2B06\u2194-\u21FF]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def parse(text):
    lines = [l.rstrip() for l in text.splitlines()]
    first = next((l for l in lines if l.strip()), "")
    m = re.match(r"\s*App\s*#(\d+)\s*[·\-:]?\s*(.*)", first)
    num, hook = (m.group(1), clean(m.group(2))) if m else ("", clean(first))
    name, intro = "", ""
    for l in lines:
        mm = re.match(r"\s*(?:Meet |Introducing |Say hello to |New on Splunkbase: )?(.+?)(?:,)? (?:is now live|is now available|is out|just landed|now on) .*?Splunkbase[:,]\s*(.*)", l)
        if mm:
            name, intro = clean(mm.group(1)), clean(mm.group(2))
            break
    steps = [clean(re.sub(r"^\s*\d\uFE0F?\u20E3", "", l)) for l in lines if re.match(r"^\s*\d\uFE0F?\u20E3", l)]
    bullets = [clean(l) for l in lines if l.strip().startswith(("🔹", "🔒", "🔍", "💰", "📦"))]
    compat = next((clean(l) for l in lines if l.strip().startswith("✅")), "Splunk Enterprise & Splunk Cloud")
    link = next((re.search(r"https://splunkbase\.splunk\.com/app/\d+", l).group(0) for l in lines
                 if "splunkbase.splunk.com/app/" in l), "")
    if not name:
        mm = re.search(r"\]\(|^#+\s*\d+\s*·\s*(.+)$", text, re.M)
        name = clean(mm.group(1)) if mm and mm.group(1) else "Splunk App"
    assert link, "lien Splunkbase introuvable dans le post"
    return dict(num=num, hook=hook, name=name, intro=intro, steps=steps[:4] or [intro],
                bullets=bullets[:4], compat=compat, link=link)


def wrap(d, text, font, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= width:
            cur = t
        else:
            out.append(cur); cur = w
    return out + ([cur] if cur else [])


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def base():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 6], fill=ACC)
    d.text((W - 24, H - 10), "Simulated preview", font=F("Medium", 13), fill=(90, 104, 128), anchor="rm")
    return img, d


def scene_title(s, t):
    img, d = base()
    a = ease(t / 0.8)
    y = 250 - 30 * (1 - a)
    if s["num"]:
        d.text((90, y - 70), f"APP #{s['num']}  ·  NEW ON SPLUNKBASE", font=F("SemiBold", 24), fill=ACC)
    for i, l in enumerate(wrap(d, s["name"], F("Bold", 62), W - 180)[:2]):
        d.text((90, y + i * 74), l, font=F("Bold", 62), fill=TXT)
    hk = wrap(d, s["hook"], F("Regular", 30), W - 180)
    for i, l in enumerate(hk[:2]):
        d.text((90, y + 180 + i * 42), l, font=F("Regular", 30), fill=MUTED)
    d.rectangle([90, y + 160, 90 + int(260 * ease(t / 1.5)), y + 164], fill=ACC)
    return img


def chart_line(d, box, t, seed, color):
    x0, y0, x1, y1 = box
    rnd = random.Random(seed)
    pts, v = [], 0.5
    for i in range(40):
        v = min(0.95, max(0.08, v + rnd.uniform(-0.12, 0.12)))
        pts.append((x0 + (x1 - x0) * i / 39, y1 - (y1 - y0) * v))
    n = max(2, int(len(pts) * ease(t)))
    for gy in range(4):
        yy = y0 + (y1 - y0) * gy / 3
        d.line([x0, yy, x1, yy], fill=BORDER, width=1)
    d.line(pts[:n], fill=color, width=3)


def panel(d, box, title):
    d.rounded_rectangle(box, 10, fill=PANEL, outline=BORDER, width=1)
    d.text((box[0] + 16, box[1] + 12), title, font=F("SemiBold", 16), fill=MUTED)


def scene_app(s, t, dur):
    """Interface simulée de l'app + étapes « How it works » à droite."""
    img, d = base()
    # barre de navigation
    d.rectangle([0, 6, W, 58], fill=(15, 23, 38))
    d.text((24, 32), s["name"][:48], font=F("Bold", 20), fill=TXT, anchor="lm")
    tabs = ["Overview", "Analysis", "Alerts", "Settings"]
    x = 24 + d.textlength(s["name"][:48], font=F("Bold", 20)) + 40
    for i, tb in enumerate(tabs):
        on = i == int(t / dur * 2) % 2
        d.text((x, 32), tb, font=F("Medium", 17), fill=ACC if on else MUTED, anchor="lm")
        if on:
            d.rectangle([x, 52, x + d.textlength(tb, font=F("Medium", 17)), 55], fill=ACC)
        x += d.textlength(tb, font=F("Medium", 17)) + 30
    # KPI
    rnd = random.Random(s["link"])
    kpis = [("Sources", rnd.randint(12, 90)), ("Events / day", rnd.randint(1, 40) * 1000 + rnd.randint(0, 999)),
            ("Findings", rnd.randint(3, 60))]
    for i, (lab, val) in enumerate(kpis):
        bx = [24 + i * 252, 76, 24 + i * 252 + 238, 176]
        panel(d, bx, lab)
        d.text((bx[0] + 16, bx[1] + 52), f"{int(val * ease(t / 2.5)):,}", font=F("Bold", 38), fill=SERIES[i])
    # graphiques
    panel(d, [24, 192, 766, 440], "Trend (last 24 h)")
    chart_line(d, [44, 232, 746, 420], t / 4, s["name"], SERIES[0])
    chart_line(d, [44, 232, 746, 420], (t - 0.6) / 4, s["name"] + "2", SERIES[1])
    panel(d, [24, 456, 390, 680], "Top categories")
    for i in range(5):
        w = int(rnd.uniform(0.3, 1.0) * 300 * ease((t - 0.3 * i) / 2))
        d.rounded_rectangle([44, 496 + i * 38, 44 + max(w, 4), 520 + i * 38], 4, fill=SERIES[i % 4])
    panel(d, [406, 456, 766, 680], "Latest results")
    for i in range(5):
        if t > 1 + i * 0.5:
            yy = 492 + i * 38
            d.ellipse([424, yy + 6, 434, yy + 16], fill=[ACC2, ACC, ACC2, SERIES[0], ACC][i])
            d.rounded_rectangle([446, yy + 6, 446 + rnd.randint(140, 290), yy + 16], 4, fill=BORDER)
    # étapes
    d.rounded_rectangle([786, 76, 1256, 680], 12, fill=(16, 24, 40), outline=ACC, width=2)
    d.text((808, 98), "HOW IT WORKS", font=F("SemiBold", 20), fill=ACC)
    y, per = 140, dur / max(1, len(s["steps"]))
    for i, st in enumerate(s["steps"]):
        if t < i * per * 0.8:
            break
        a = ease((t - i * per * 0.8) / 0.6)
        col = tuple(int(c * a + b * (1 - a)) for c, b in zip(TXT, (16, 24, 40)))
        d.ellipse([808, y, 840, y + 32], fill=ACC)
        d.text((824, y + 16), str(i + 1), font=F("Bold", 18), fill=(11, 18, 32), anchor="mm")
        for j, l in enumerate(wrap(d, st, F("Medium", 21), 380)[:4]):
            d.text((856, y + 2 + j * 28), l, font=F("Medium", 21), fill=col)
        y += 36 + 28 * min(4, len(wrap(d, st, F("Medium", 21), 380)))
    return img


def scene_features(s, t):
    img, d = base()
    d.text((90, 90), "WHAT YOU GET", font=F("SemiBold", 26), fill=ACC)
    items = s["bullets"] or s["steps"]
    y = 160
    for i, b in enumerate(items[:4]):
        if t < i * 0.7:
            break
        a = ease((t - i * 0.7) / 0.5)
        x = 90 + int(40 * (1 - a))
        d.rounded_rectangle([x, y, x + 10, y + 10 + 0], 3, fill=ACC2)
        for j, l in enumerate(wrap(d, b, F("Medium", 28), W - 260)[:3]):
            d.text((x + 30, y - 8 + j * 38), l, font=F("Medium", 28), fill=TXT)
        y += 40 + 38 * min(3, len(wrap(d, b, F("Medium", 28), W - 260)))
    return img


def scene_cta(s, t):
    img, d = base()
    a = ease(t / 0.8)
    d.text((W / 2, 230), s["name"], font=F("Bold", 46), fill=TXT, anchor="mm")
    d.text((W / 2, 300), "Available now on Splunkbase", font=F("Medium", 30), fill=MUTED, anchor="mm")
    bw = d.textlength(s["link"], font=F("SemiBold", 32)) + 60
    d.rounded_rectangle([W / 2 - bw / 2, 360, W / 2 + bw / 2, 430], 35, fill=ACC if a > 0.5 else PANEL)
    d.text((W / 2, 395), s["link"], font=F("SemiBold", 32), fill=(11, 18, 32) if a > 0.5 else TXT, anchor="mm")
    d.text((W / 2, 480), s["compat"][:90], font=F("Regular", 24), fill=MUTED, anchor="mm")
    d.text((W / 2, 600), "Ali Zemour · SIEM/SOC Architect", font=F("Medium", 22), fill=MUTED, anchor="mm")
    return img


def render(s, out):
    scenes = [(scene_title, 3.5), (lambda s, t: scene_app(s, t, 10.0), 10.0),
              (scene_features, 4.5 if s["bullets"] else 0), (scene_cta, 4.0)]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                         stdin=subprocess.PIPE)
    for fn, dur in scenes:
        for k in range(int(dur * FPS)):
            p.stdin.write(fn(s, k / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0, "ffmpeg a échoué"


if __name__ == "__main__":
    spec = parse(open(sys.argv[1], encoding="utf-8").read())
    print(spec)
    render(spec, sys.argv[2])
