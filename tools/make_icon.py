"""xMix uygulama ikonunu üretir: assets/xmix.png ve assets/xmix.ico

Kullanım:  python tools/make_icon.py
"""
import os

from PIL import Image, ImageDraw, ImageFilter

S = 1024
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make():
    # Arka plan: köşegen degrade (mavi -> mor), yuvarlak köşeli kare
    grad = Image.new("RGB", (S, S))
    top, bottom = (24, 120, 255), (124, 44, 230)
    px = grad.load()
    for y in range(S):
        for x in range(S):
            t = (x * 0.35 + y * 0.65) / S
            px[x, y] = lerp(top, bottom, min(1, t))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((40, 40, S - 40, S - 40), radius=220, fill=255)
    icon = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # hafif gölge
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((52, 70, S - 28, S - 16), radius=220, fill=(0, 0, 0, 110))
    icon = Image.alpha_composite(icon, shadow.filter(ImageFilter.GaussianBlur(18)))
    bg = grad.convert("RGBA"); bg.putalpha(mask)
    icon = Image.alpha_composite(icon, bg)
    # üstte parlama
    gloss = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).ellipse((-200, -620, S + 200, 430), fill=(255, 255, 255, 38))
    gm = Image.new("L", (S, S), 0); gm.paste(mask, (0, 0))
    gloss.putalpha(Image.composite(gloss.getchannel("A"), Image.new("L", (S, S), 0), gm))
    icon = Image.alpha_composite(icon, gloss)

    d = ImageDraw.Draw(icon)
    # Ekran (monitör) çerçevesi
    W = (255, 255, 255, 255)
    d.rounded_rectangle((190, 250, 834, 690), radius=56, outline=W, width=54)
    # Ayak
    d.rounded_rectangle((470, 690, 554, 790), radius=10, fill=W)
    d.rounded_rectangle((350, 770, 674, 824), radius=27, fill=W)
    # Oynat üçgeni
    cx, cy = 512, 470
    d.polygon([(cx - 95, cy - 120), (cx - 95, cy + 120), (cx + 125, cy)], fill=W)
    # Canlı yayın noktası
    d.ellipse((706, 160, 866, 320), fill=(255, 255, 255, 255))
    d.ellipse((726, 180, 846, 300), fill=(235, 45, 60, 255))

    os.makedirs(OUT, exist_ok=True)
    icon.save(os.path.join(OUT, "xmix.png"))
    sizes = [(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128), (256, 256)]
    icon.save(os.path.join(OUT, "xmix.ico"), sizes=sizes)
    print("ok")


if __name__ == "__main__":
    make()
