#!/usr/bin/env python3
"""Génère les médias des deux versions du site HexaLog (entreprise fictive).

Même contenu visuel, deux traitements :
  - site-classique : JPEG qualité 95 en pleine résolution (export « appareil photo »), vidéo 1080p
                     à débit fixe élevé en lecture automatique, avatars et logo PNG surdimensionnés
  - site-ecoconcu  : WebP redimensionnés (srcset), vidéo 720p compressée chargée à la demande

Prérequis : Python 3.10+, Pillow, numpy, ffmpeg (avec libx264).
Usage (depuis la racine du projet) :
    python3 sources/generer_medias.py
"""
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CL = os.path.join(ROOT, "site-classique", "public")
EC = os.path.join(ROOT, "site-ecoconcu", "public")

SCENES = [
    ("hero", (17, 64, 58), (214, 168, 120), 101),
    ("entrepot-lille", (40, 90, 120), (200, 210, 220), 1),
    ("plateforme-lyon", (60, 70, 110), (230, 180, 140), 2),
    ("hub-marseille", (20, 110, 140), (240, 220, 170), 3),
    ("quai-chargement", (70, 60, 50), (210, 190, 160), 4),
    ("preparation-commandes", (35, 80, 70), (190, 215, 200), 5),
    ("flotte-electrique", (30, 50, 90), (170, 210, 235), 6),
]
GALERIE = [s[0] for s in SCENES[1:]]


def scene(w, h, top, bottom, seed, grain=3.0):
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, h)[:, None, None]
    base = (np.array(top)[None, None, :] * (1 - t) + np.array(bottom)[None, None, :] * t)
    img = np.repeat(base, w, axis=1).astype(np.float32)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    horizon = int(h * 0.62)
    d.rectangle([0, horizon, w, h], fill=(58, 62, 66))
    # bâtiments / entrepôts
    x = 0
    while x < w:
        bw = int(rng.integers(w // 8, w // 4))
        bh = int(rng.integers(h // 6, h // 3))
        col = tuple(int(c) for c in rng.integers(150, 230, 3))
        d.rectangle([x, horizon - bh, x + bw, horizon], fill=col)
        for k in range(1, 5):
            yy = horizon - bh + k * bh // 5
            d.line([x, yy, x + bw, yy], fill=tuple(max(0, c - 40) for c in col), width=max(2, h // 300))
        x += bw + int(rng.integers(10, w // 20))
    # conteneurs
    palette = [(200, 95, 34), (30, 122, 99), (43, 111, 140), (168, 50, 62), (220, 180, 60)]
    for row in range(3):
        y0 = horizon + int(h * 0.05) + row * int(h * 0.09)
        x = int(rng.integers(0, w // 10))
        while x < w:
            cw = int(w * 0.11)
            col = palette[int(rng.integers(0, len(palette)))]
            d.rectangle([x, y0, x + cw, y0 + int(h * 0.075)], fill=col, outline=(30, 30, 30), width=max(1, h // 500))
            x += cw + int(rng.integers(4, w // 30))
    # camion
    tx = int(rng.integers(w // 10, w // 2))
    ty = h - int(h * 0.12)
    d.rectangle([tx, ty - int(h * 0.12), tx + int(w * 0.28), ty], fill=(245, 245, 245))
    d.rectangle([tx + int(w * 0.28), ty - int(h * 0.08), tx + int(w * 0.35), ty], fill=(15, 90, 74))
    for k in (0.05, 0.22, 0.31):
        cx = tx + int(w * k)
        r = int(h * 0.03)
        d.ellipse([cx - r, ty - r, cx + r, ty + r], fill=(20, 20, 20))
    arr = np.asarray(im).astype(np.float32)
    arr += rng.normal(0, grain, arr.shape)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def avatar(initiales, col, size):
    im = Image.new("RGB", (size, size), col)
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("DejaVuSans-Bold.ttf", size // 3)
    except OSError:
        f = ImageFont.load_default()
    bb = d.textbbox((0, 0), initiales, font=f)
    d.text(((size - bb[2]) / 2, (size - bb[3]) / 2), initiales, fill="white", font=f)
    arr = np.asarray(im).astype(np.float32) + np.random.default_rng(size).normal(0, 2, (size, size, 3))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def main():
    for d in [f"{CL}/img", f"{CL}/video", f"{EC}/img", f"{EC}/video"]:
        os.makedirs(d, exist_ok=True)

    for name, top, bottom, seed in SCENES:
        # Une seule image source par scène : les deux versions partent du même original
        src = scene(2560, 1440, top, bottom, seed) if name == "hero" else scene(1920, 1280, top, bottom, seed)
        src.save(f"{CL}/img/{name}.jpg", quality=95, subsampling=0)
        widths = (800, 1400) if name == "hero" else (480, 960)
        for wdt in widths:
            hgt = round(src.height * wdt / src.width)
            src.resize((wdt, hgt), Image.LANCZOS).save(f"{EC}/img/{name}-{wdt}.webp", quality=60, method=6)

    for ini, col, fn in [("CL", (200, 95, 34), "client-1"), ("MB", (30, 122, 99), "client-2"), ("SA", (43, 111, 140), "client-3")]:
        avatar(ini, col, 800).save(f"{CL}/img/{fn}.png", compress_level=1)
        for sz in (64, 128):  # 1x et 2x pour un affichage à 64 px
            avatar(ini, col, sz).save(f"{EC}/img/{fn}-{sz}.webp", quality=70)

    logo = Image.new("RGB", (1200, 400), (15, 90, 74))
    d = ImageDraw.Draw(logo)
    try:
        f = ImageFont.truetype("DejaVuSans-Bold.ttf", 190)
    except OSError:
        f = ImageFont.load_default()
    d.text((60, 90), "HexaLog", fill="white", font=f)
    logo.save(f"{CL}/img/logo.png", compress_level=1)

    hero = f"{CL}/img/hero.jpg"
    # Même source et même grain pour les deux vidéos ; seuls la définition et l'encodage changent
    # Version classique : 1080p, débit fixe élevé (3 Mbit/s), 12 s
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", hero, "-t", "12",
                    "-vf", "scale=1920:1080,zoompan=z='min(zoom+0.0008,1.15)':d=1:s=1920x1080:fps=30,noise=alls=4:allf=t",
                    "-c:v", "libx264", "-preset", "veryfast", "-b:v", "3M", "-maxrate", "3M", "-bufsize", "6M",
                    "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", f"{CL}/video/presentation-1080p.mp4"], check=True)
    # Version écoconçue : 720p, sans bruit, CRF élevé, 12 s, chargée uniquement sur action de l'utilisateur
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", hero, "-t", "12",
                    "-vf", "scale=1920:1080,zoompan=z='min(zoom+0.0008,1.15)':d=1:s=1280x720:fps=24,noise=alls=4:allf=t",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "32",
                    "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", f"{EC}/video/presentation-720p.mp4"], check=True)
    print("Médias générés.")


if __name__ == "__main__":
    main()
