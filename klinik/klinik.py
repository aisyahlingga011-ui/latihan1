# -*- coding: utf-8 -*-
"""MediCare Clinic - Sistem Informasi Klinik (Desktop, Python OOP, Tkinter + SQLite)"""
import os, re, sqlite3, hashlib, traceback, datetime as dt
from functools import lru_cache
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageFilter, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
PHOTO_DIR = os.path.join(BASE, "foto_profil")
MED_DIR = os.path.join(BASE, "foto_obat")
os.makedirs(PHOTO_DIR, exist_ok=True)
os.makedirs(MED_DIR, exist_ok=True)

P1, P2, DARK = "#0FA3B1", "#1B6CA8", "#0B3C5D"
BG, TEXT, MUTED = "#F1F7FA", "#1F2D3D", "#6B7C8F"
OK, WARN, BAD = "#2EB67D", "#F4A261", "#E5484D"
FONT = "Segoe UI"
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]
STATUS_COLOR = {"Menunggu": WARN, "Dijawab": OK, "Terkonfirmasi": P2,
                "Selesai": OK, "Dibatalkan": BAD}

# Kategori obat yang boleh diresepkan oleh tiap spesialis dokter
SPECIALTY_CATS = {
    "Dokter Umum": ["Demam & Nyeri", "Batuk & Flu", "Lambung", "Alergi", "Diare",
                    "Vitamin", "Antibiotik"],
    "Penyakit Dalam": ["Diabetes", "Hipertensi", "Kolesterol", "Lambung", "Demam & Nyeri",
                       "Antibiotik", "Diare", "Vitamin"],
    "Spesialis Anak": ["Anak", "Batuk & Flu", "Alergi", "Diare", "Vitamin", "Antibiotik"],
    "Jantung & Pembuluh Darah": ["Jantung", "Hipertensi", "Kolesterol"],
    "Kulit & Kelamin": ["Kulit", "Alergi", "Antibiotik"],
    "Gigi & Mulut": ["Gigi", "Demam & Nyeri", "Antibiotik"],
    "Spesialis Mata": ["Mata"],
    "Telinga Hidung Tenggorok": ["THT", "Alergi", "Batuk & Flu", "Antibiotik"],
    "Saraf (Neurologi)": ["Saraf", "Demam & Nyeri", "Vitamin"],
    "Kandungan & Kebidanan": ["Kandungan", "Vitamin", "Demam & Nyeri", "Antibiotik"],
}
SPECIALTIES = list(SPECIALTY_CATS)
DEFAULT_CATS = ["Demam & Nyeri", "Vitamin"]
CATEGORIES = ["Demam & Nyeri", "Anak", "Antibiotik", "Alergi", "Lambung", "Batuk & Flu",
              "Vitamin", "Diare", "Diabetes", "Hipertensi", "Jantung", "Kolesterol",
              "Kulit", "Mata", "Saraf", "Kandungan", "Gigi", "THT"]
KINDS = ["tablet", "capsule", "bottle", "syrup", "tube"]


# ======================= UTILITAS =======================
def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def _rgb(c):
    return hex2rgb(c) if isinstance(c, str) else tuple(c)[:3]

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def lighten(c, f):
    return mix(_rgb(c), (255, 255, 255), f)

def rp(n):
    return "Rp " + f"{int(n):,}".replace(",", ".")

def now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")

def tgl_id(d):
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"

def hash_pw(p):
    return hashlib.sha256(("klinik$" + p).encode()).hexdigest()

def I(*v):
    return [int(x) for x in v]

@lru_cache(maxsize=64)
def get_font(size, bold=False):
    if bold:
        names = ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
    else:
        names = ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default()

@lru_cache(maxsize=96)
def gradient(w, h, c1, c2, mode="diag"):
    a, b = _rgb(c1), _rgb(c2)
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    if mode == "v":
        for y in range(h):
            d.line([(0, y), (w, y)], fill=mix(a, b, y / max(h - 1, 1)))
    elif mode == "h":
        for x in range(w):
            d.line([(x, 0), (x, h)], fill=mix(a, b, x / max(w - 1, 1)))
    else:
        n = w + h
        for i in range(n):
            d.line([(i, 0), (i - h, h)], fill=mix(a, b, i / max(n - 1, 1)))
    return img

def round_mask(w, h, r, S=4):
    m = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=r * S, fill=255)
    return m.resize((w, h), Image.LANCZOS)

def grad_round(w, h, c1, c2, r, mode="h"):
    im = gradient(w, h, c1, c2, mode).convert("RGBA")
    im.putalpha(round_mask(w, h, r))
    return im

def circle(im, size):
    im = im.convert("RGBA").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, size * 4 - 1, size * 4 - 1], fill=255)
    im.putalpha(m.resize((size, size), Image.LANCZOS))
    return im

def put_image(lbl, pil):
    ph = ImageTk.PhotoImage(pil)
    lbl.configure(image=ph)
    lbl.image = ph

def text_center(d, W, H, text, font, fill):
    bb = d.textbbox((0, 0), text, font=font)
    x = (W - (bb[2] - bb[0])) / 2 - bb[0]
    y = (H - (bb[3] - bb[1])) / 2 - bb[1]
    d.text((x, y), text, font=font, fill=fill)

def load_rgb(src):
    im = ImageOps.exif_transpose(Image.open(src))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, "white")
        bg.alpha_composite(im)
        im = bg
    return im.convert("RGB")


# ======================= GAMBAR (DIBUAT DENGAN KODE) =======================
def _windows(d, l, t, r, b, rows, cols, seed):
    cw, rh = (r - l) / cols, (b - t) / rows
    for i in range(rows):
        for j in range(cols):
            x, y = l + j * cw + cw * .18, t + i * rh + rh * .18
            lit = (i * cols + j + seed) % 4 == 1
            d.rounded_rectangle(I(x, y, x + cw * .64, y + rh * .62), radius=3,
                                fill=(255, 229, 150, 255) if lit else (146, 200, 222, 255))

def _tree(d, x, gy, u):
    d.rectangle(I(x - u // 6, gy - u, x + u // 6, gy), fill=(110, 78, 52, 255))
    for dx, dy, r in ((0, -u * 1.5, u * .9), (-u * .55, -u * 1.1, u * .65), (u * .55, -u * 1.1, u * .65)):
        d.ellipse(I(x + dx - r, gy + dy - r, x + dx + r, gy + dy + r), fill=(38, 150, 110, 255))

@lru_cache(maxsize=16)
def hospital_banner(w, h, bx=0.5):
    S = 2
    W, H = w * S, h * S
    img = gradient(W, H, "#0B3C5D", "#17A2B8", "diag").convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    for cx, cy, r, a in ((.88, .1, .38, 34), (.05, .95, .45, 26), (.5, .5, .3, 14)):
        R = r * min(W, H) * 1.3
        d.ellipse(I(cx * W - R, cy * H - R, cx * W + R, cy * H + R), fill=(255, 255, 255, a))
    u = min(W, H) * .05
    for cx, cy, s in ((.2, .2, 1), (.62, .12, 1.2), (.92, .3, .8)):
        x, y = cx * W, cy * H
        for dx, dy, rr in ((0, 0, 1.3), (1.4, .3, 1.0), (-1.4, .3, 1.0), (.4, -.6, 1.0)):
            r = u * rr * s
            d.ellipse(I(x + dx * u * s - r, y + dy * u * s - r * .6,
                        x + dx * u * s + r, y + dy * u * s + r * .6), fill=(255, 255, 255, 46))
    for px, py, s in ((.1, .08, .02), (.9, .55, .018), (.35, .3, .015), (.75, .22, .02)):
        sz = min(W, H) * s
        x, y = px * W, py * H
        d.rectangle(I(x - sz / 3, y - sz, x + sz / 3, y + sz), fill=(255, 255, 255, 70))
        d.rectangle(I(x - sz, y - sz / 3, x + sz, y + sz / 3), fill=(255, 255, 255, 70))
    gy = int(H * (0.88 if W > H else 0.74))
    d.rectangle([0, gy, W, H], fill=(8, 50, 78, 255))
    d.rectangle(I(0, gy, W, gy + (H - gy) * .22), fill=(16, 82, 116, 255))
    bh = int(min(gy * .62, W * .30))
    bw = int(bh * 1.55)
    cx = int(bx * W)
    x0 = cx - bw // 2
    y0 = gy - bh
    ww, wh = int(bw * .38), int(bh * .66)
    d.rounded_rectangle(I(x0 - ww, gy - wh, x0 + 10, gy), radius=8, fill=(214, 234, 242, 255))
    d.rounded_rectangle(I(x0 + bw - 10, gy - wh, x0 + bw + ww, gy), radius=8, fill=(214, 234, 242, 255))
    _windows(d, x0 - ww + ww * .12, gy - wh + wh * .14, x0 - 4, gy - wh * .3, 2, 2, 0)
    _windows(d, x0 + bw + 4, gy - wh + wh * .14, x0 + bw + ww - ww * .12, gy - wh * .3, 2, 2, 1)
    d.rounded_rectangle(I(x0, y0, x0 + bw, gy), radius=int(bh * .05), fill=(246, 251, 253, 255))
    d.rectangle(I(x0, y0, x0 + bw, y0 + bh * .07), fill=(190, 220, 232, 255))
    _windows(d, x0 + bw * .08, y0 + bh * .16, x0 + bw * .92, y0 + bh * .70, 3, 6, 2)
    dw, dh = int(bw * .16), int(bh * .26)
    d.polygon(I(cx - dw // 2, gy, cx + dw // 2, gy, cx + dw, H, cx - dw, H), fill=(232, 242, 247, 255))
    d.rounded_rectangle(I(cx - dw // 2, gy - dh, cx + dw // 2, gy), radius=6, fill=(120, 190, 212, 255))
    d.line(I(cx, gy - dh, cx, gy), fill=(246, 251, 253, 255), width=3)
    sz = int(bh * .26)
    top = y0 - sz - int(bh * .03)
    d.rounded_rectangle(I(cx - sz // 2, top, cx + sz // 2, top + sz), radius=sz // 5, fill=(229, 72, 77, 255))
    t = sz // 6
    d.rectangle(I(cx - t // 2, top + sz * .2, cx + t // 2, top + sz * .8), fill=(255, 255, 255, 255))
    d.rectangle(I(cx - sz * .3, top + sz / 2 - t // 2, cx + sz * .3, top + sz / 2 + t // 2),
                fill=(255, 255, 255, 255))
    ut = int(bh * .12)
    for tx in (x0 - ww - int(bw * .2), x0 + bw + ww + int(bw * .2), int(W * .07), int(W * .93)):
        if 0 < tx < W:
            _tree(d, tx, gy, ut)
    return img.resize((w, h), Image.LANCZOS).convert("RGB")

@lru_cache(maxsize=64)
def medicine_icon(kind, color, size=104):
    S = 4
    W = size * S
    c = W // 2
    base = gradient(W, W, lighten(color, .88), lighten(color, .62), "diag").convert("RGBA")
    col = hex2rgb(color) + (255,)
    white = (255, 255, 255, 255)
    dark = mix(hex2rgb(color), (0, 0, 0), .25) + (255,)
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rot = 0
    if kind == "tablet":
        r = W * .25
        cx, cy = c - W * .07, c + W * .04
        d.ellipse(I(cx - r, cy - r, cx + r, cy + r), fill=white)
        d.pieslice(I(cx - r, cy - r, cx + r, cy + r), 0, 180, fill=col)
        r2 = W * .17
        x2, y2 = c + W * .17, c - W * .13
        d.ellipse(I(x2 - r2, y2 - r2, x2 + r2, y2 + r2), fill=dark)
        d.arc(I(x2 - r2 * .65, y2 - r2 * .65, x2 + r2 * .65, y2 + r2 * .65), 200, 280,
              fill=white, width=S * 2)
    elif kind == "capsule":
        w0, h0 = W * .64, W * .27
        x0, y0 = c - w0 / 2, c - h0 / 2
        d.rounded_rectangle(I(x0, y0, x0 + w0 / 2 + 2, y0 + h0), radius=int(h0 / 2), fill=col,
                            corners=(True, False, False, True))
        d.rounded_rectangle(I(x0 + w0 / 2, y0, x0 + w0, y0 + h0), radius=int(h0 / 2), fill=white,
                            corners=(False, True, True, False))
        d.rounded_rectangle(I(x0 + w0 * .06, y0 + h0 * .15, x0 + w0 * .4, y0 + h0 * .3),
                            radius=S * 2, fill=(255, 255, 255, 110))
        rot = 35
    elif kind == "bottle":
        d.rounded_rectangle(I(c - W * .2, c - W * .12, c + W * .2, c + W * .34), radius=S * 7, fill=col)
        d.rounded_rectangle(I(c - W * .22, c - W * .28, c + W * .22, c - W * .12), radius=S * 5, fill=dark)
        d.rectangle(I(c - W * .2, c, c + W * .2, c + W * .24), fill=white)
        t = W * .035
        d.rectangle(I(c - t, c + W * .04, c + t, c + W * .2), fill=col)
        d.rectangle(I(c - W * .08, c + W * .12 - t, c + W * .08, c + W * .12 + t), fill=col)
    elif kind == "syrup":
        d.rounded_rectangle(I(c - W * .17, c - W * .05, c + W * .17, c + W * .36), radius=S * 8, fill=col)
        d.rectangle(I(c - W * .07, c - W * .2, c + W * .07, c - W * .04), fill=col)
        d.rounded_rectangle(I(c - W * .1, c - W * .31, c + W * .1, c - W * .19), radius=S * 3, fill=dark)
        d.rectangle(I(c - W * .17, c + W * .06, c + W * .17, c + W * .28), fill=white)
        t = W * .03
        d.rectangle(I(c - t, c + W * .09, c + t, c + W * .25), fill=col)
        d.rectangle(I(c - W * .07, c + W * .17 - t, c + W * .07, c + W * .17 + t), fill=col)
    else:  # tube
        d.rectangle(I(c - W * .15, c - W * .12, c + W * .15, c + W * .3), fill=col)
        d.polygon(I(c - W * .15, c - W * .12, c + W * .15, c - W * .12,
                    c + W * .06, c - W * .2, c - W * .06, c - W * .2), fill=col)
        d.rounded_rectangle(I(c - W * .06, c - W * .31, c + W * .06, c - W * .2), radius=S * 3, fill=white)
        d.rectangle(I(c - W * .15, c + W * .28, c + W * .15, c + W * .34), fill=dark)
        d.rectangle(I(c - W * .15, c, c + W * .15, c + W * .15), fill=white)
        rot = 20
    if rot:
        layer = layer.rotate(rot, resample=Image.BICUBIC)
    sh = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sh.paste((20, 40, 60, 80), mask=layer.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(S * 3))
    sh2 = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sh2.paste(sh, (S * 3, S * 4))
    base = Image.alpha_composite(Image.alpha_composite(base, sh2), layer)
    out = base.resize((size, size), Image.LANCZOS)
    out.putalpha(round_mask(size, size, 16))
    return out

@lru_cache(maxsize=32)
def placeholder(size, text="Foto"):
    S = 3
    big = gradient(size * S, size * S, "#EAF3F7", "#D5E6EE", "diag").convert("RGBA")
    d = ImageDraw.Draw(big)
    text_center(d, size * S, size * S, text, get_font(int(size * S * .22), True), (107, 124, 143, 255))
    im = big.resize((size, size), Image.LANCZOS)
    im.putalpha(round_mask(size, size, 12))
    return im

@lru_cache(maxsize=128)
def med_photo(filename, size):
    p = os.path.join(MED_DIR, filename)
    if not os.path.exists(p):
        return None
    try:
        im = Image.open(p).convert("RGB").resize((size, size), Image.LANCZOS).convert("RGBA")
        im.putalpha(round_mask(size, size, 16))
        return im
    except Exception:
        return None

def med_image(m, size):
    """Foto asli obat jika ada, kalau tidak pakai ilustrasi."""
    try:
        fn = m["photo"] or ""
        if fn:
            im = med_photo(fn, size)
            if im is not None:
                return im
        return medicine_icon(m["kind"], m["color"], size)
    except Exception:
        traceback.print_exc()
        return placeholder(size, "Obat")

def save_med_photo(src):
    im = ImageOps.pad(load_rgb(src), (480, 480), color="white")
    name = f"obat_{int(dt.datetime.now().timestamp() * 1000)}.jpg"
    im.save(os.path.join(MED_DIR, name), quality=90)
    return name

def remove_med_file(name):
    if not name:
        return
    p = os.path.join(MED_DIR, name)
    if os.path.exists(p):
        try:
            os.remove(p)
        except OSError:
            pass

@lru_cache(maxsize=64)
def doctor_avatar(name, female, size=96):
    S = 3
    W = size * S
    seed = sum(map(ord, name))
    skin = [(246, 208, 177), (232, 184, 148), (205, 150, 110), (180, 125, 90)][seed % 4] + (255,)
    hair = [(35, 30, 30), (60, 40, 30), (90, 60, 40)][seed % 3] + (255,)
    c = ["#0FA3B1", "#1B6CA8", "#2E9E83", "#6C63B5", "#E07A5F"][seed % 5]
    img = gradient(W, W, lighten(c, .75), lighten(c, .35), "diag").convert("RGBA")
    d = ImageDraw.Draw(img)
    cx = W / 2
    if female:
        d.ellipse(I(cx - W * .25, W * .2, cx + W * .25, W * .74), fill=hair)
    d.ellipse(I(cx - W * .38, W * .64, cx + W * .38, W * 1.25), fill=(255, 255, 255, 255))
    d.rectangle(I(cx - W * .06, W * .5, cx + W * .06, W * .68), fill=skin)
    d.polygon(I(cx - W * .1, W * .66, cx + W * .1, W * .66, cx, W * .86), fill=skin)
    d.polygon(I(cx - W * .1, W * .66, cx, W * .86, cx - W * .17, W * .95, cx - W * .2, W * .7),
              fill=hex2rgb(c) + (255,))
    d.polygon(I(cx + W * .1, W * .66, cx, W * .86, cx + W * .17, W * .95, cx + W * .2, W * .7),
              fill=hex2rgb(c) + (255,))
    d.ellipse(I(cx - W * .17, W * .24, cx + W * .17, W * .58), fill=skin)
    d.pieslice(I(cx - W * .19, W * .2, cx + W * .19, W * .5), 180, 360, fill=hair)
    for dx in (-.065, .065):
        d.ellipse(I(cx + W * dx - S * 2, W * .41, cx + W * dx + S * 2, W * .41 + S * 4),
                  fill=(40, 40, 50, 255))
    d.arc(I(cx - W * .06, W * .44, cx + W * .06, W * .53), 20, 160, fill=(150, 70, 70, 255), width=S)
    return circle(img, size)

def initial_avatar(text, size):
    S = 3
    im = gradient(size * S, size * S, P1, P2, "diag").convert("RGBA")
    d = ImageDraw.Draw(im)
    text_center(d, size * S, size * S, (text or "?")[:1].upper(),
                get_font(int(size * S * .45), True), (255, 255, 255, 255))
    return circle(im, size)

def avatar_for(user, size):
    p = os.path.join(PHOTO_DIR, user["photo"]) if user.get("photo") else ""
    if p and os.path.exists(p):
        try:
            im = Image.open(p).convert("RGB")
            w, h = im.size
            s = min(w, h)
            box = ((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)
            return circle(im.crop(box), size)
        except Exception:
            pass
    return initial_avatar(user["fullname"], size)


# ======================= DATABASE =======================
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL, fullname TEXT, email TEXT, phone TEXT, role TEXT DEFAULT 'user',
  photo TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS doctors(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, specialty TEXT,
  schedule TEXT, experience INTEGER, phone TEXT, fee INTEGER, gender TEXT);
CREATE TABLE IF NOT EXISTS medicines(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, category TEXT,
  info TEXT, price INTEGER, stock INTEGER, kind TEXT, color TEXT, photo TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS consultations(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
  doctor_id INTEGER, complaint TEXT, answer TEXT DEFAULT '', status TEXT DEFAULT 'Menunggu',
  created TEXT, answered TEXT);
CREATE TABLE IF NOT EXISTS checkups(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
  doctor_id INTEGER, kind TEXT, date TEXT, time TEXT, status TEXT DEFAULT 'Menunggu',
  result TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS med_history(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
  medicine_id INTEGER, qty INTEGER, total INTEGER, source TEXT, note TEXT, created TEXT);
"""
DOCTORS = [
    ("dr. Rina Kartika", "Dokter Umum", "Senin - Jumat, 08.00 - 16.00", 8, "0812-1000-0001", 100000, "P"),
    ("dr. Budi Santoso, Sp.PD", "Penyakit Dalam", "Senin, Rabu, Jumat, 09.00 - 14.00", 15, "0812-1000-0002", 250000, "L"),
    ("dr. Maya Anggraini, Sp.A", "Spesialis Anak", "Selasa - Sabtu, 10.00 - 17.00", 12, "0812-1000-0003", 220000, "P"),
    ("dr. Hendra Gunawan, Sp.JP", "Jantung & Pembuluh Darah", "Senin - Kamis, 08.00 - 13.00", 18, "0812-1000-0004", 350000, "L"),
    ("dr. Salsabila Nasution, Sp.KK", "Kulit & Kelamin", "Selasa, Kamis, Sabtu, 13.00 - 19.00", 9, "0812-1000-0005", 240000, "P"),
    ("drg. Fajar Ramadhan", "Gigi & Mulut", "Senin - Sabtu, 09.00 - 17.00", 10, "0812-1000-0006", 180000, "L"),
    ("dr. Lestari Handayani, Sp.M", "Spesialis Mata", "Senin, Rabu, Jumat, 10.00 - 16.00", 11, "0812-1000-0007", 260000, "P"),
    ("dr. Rizky Hakim, Sp.THT", "Telinga Hidung Tenggorok", "Selasa - Jumat, 08.00 - 14.00", 13, "0812-1000-0008", 240000, "L"),
    ("dr. Dimas Saputra, Sp.S", "Saraf (Neurologi)", "Senin, Kamis, 13.00 - 18.00", 14, "0812-1000-0009", 300000, "L"),
    ("dr. Putri Ayu Lubis, Sp.OG", "Kandungan & Kebidanan", "Senin - Sabtu, 08.00 - 15.00", 16, "0812-1000-0010", 320000, "P"),
]
MEDS = [
    ("Paracetamol 500 mg", "Demam & Nyeri", "Meredakan demam dan nyeri ringan.", 6500, "tablet", "#0FA3B1"),
    ("Ibuprofen 400 mg", "Demam & Nyeri", "Antiradang untuk nyeri sendi dan sakit gigi.", 12000, "tablet", "#E07A5F"),
    ("Asam Mefenamat 500 mg", "Demam & Nyeri", "Nyeri haid dan sakit kepala.", 9000, "tablet", "#F4A261"),
    ("Sirup Paracetamol Anak", "Anak", "Penurun demam dan pereda nyeri untuk anak.", 18000, "syrup", "#F4A261"),
    ("Zinc 20 mg", "Anak", "Membantu pemulihan diare pada anak.", 30000, "tablet", "#1B6CA8"),
    ("Amoxicillin 500 mg", "Antibiotik", "Infeksi bakteri, wajib resep dokter.", 18000, "capsule", "#1B6CA8"),
    ("Azithromycin 500 mg", "Antibiotik", "Infeksi saluran napas dan telinga.", 45000, "tablet", "#2E9E83"),
    ("Cetirizine 10 mg", "Alergi", "Meredakan bersin, gatal dan alergi.", 8000, "tablet", "#6C63B5"),
    ("Omeprazole 20 mg", "Lambung", "Mengurangi asam lambung dan maag.", 15000, "capsule", "#E07A5F"),
    ("Antasida Doen", "Lambung", "Menetralkan asam lambung.", 5000, "tablet", "#0FA3B1"),
    ("Ambroxol 30 mg", "Batuk & Flu", "Pengencer dahak.", 7000, "tablet", "#1B6CA8"),
    ("Sirup Batuk OBH", "Batuk & Flu", "Meredakan batuk berdahak.", 18000, "syrup", "#E07A5F"),
    ("Vitamin C 500 mg", "Vitamin", "Menjaga daya tahan tubuh.", 25000, "bottle", "#F4A261"),
    ("Multivitamin Dewasa", "Vitamin", "Kebutuhan vitamin dan mineral harian.", 55000, "bottle", "#6C63B5"),
    ("Cairan Rehidrasi Oral", "Diare", "Mengganti cairan saat diare.", 7000, "syrup", "#2E9E83"),
    ("Metformin 500 mg", "Diabetes", "Mengontrol gula darah diabetes tipe 2.", 8500, "tablet", "#0FA3B1"),
    ("Glimepiride 2 mg", "Diabetes", "Menurunkan gula darah pada diabetes tipe 2.", 12000, "tablet", "#6C63B5"),
    ("Amlodipine 5 mg", "Hipertensi", "Menurunkan tekanan darah tinggi.", 9000, "tablet", "#E07A5F"),
    ("Captopril 25 mg", "Hipertensi", "Hipertensi dan gagal jantung.", 7500, "tablet", "#6C63B5"),
    ("Bisoprolol 5 mg", "Jantung", "Menjaga irama jantung dan terapi gagal jantung.", 15000, "tablet", "#E5484D"),
    ("Aspirin 80 mg", "Jantung", "Mencegah penggumpalan darah dan serangan jantung.", 6000, "tablet", "#F4A261"),
    ("Isosorbide Dinitrate 5 mg", "Jantung", "Meredakan nyeri dada (angina).", 8000, "tablet", "#1B6CA8"),
    ("Simvastatin 20 mg", "Kolesterol", "Menurunkan kolesterol jahat.", 14000, "tablet", "#2E9E83"),
    ("Salep Hidrokortison 1%", "Kulit", "Gatal, ruam dan radang kulit.", 16000, "tube", "#1B6CA8"),
    ("Salep Antibiotik Kulit", "Kulit", "Luka dan infeksi kulit ringan.", 21000, "tube", "#F4A261"),
    ("Tetes Mata Pelumas", "Mata", "Mata kering dan lelah.", 28000, "syrup", "#0FA3B1"),
    ("Mecobalamin 500 mcg", "Saraf", "Vitamin saraf untuk nyeri saraf dan kesemutan.", 35000, "capsule", "#6C63B5"),
    ("Asam Folat 400 mcg", "Kandungan", "Mendukung kehamilan sehat dan perkembangan janin.", 20000, "tablet", "#E07A5F"),
    ("Obat Kumur Chlorhexidine", "Gigi", "Antiseptik untuk radang gusi dan sariawan.", 22000, "bottle", "#2E9E83"),
    ("Tetes Telinga Antibiotik", "THT", "Infeksi telinga bagian luar.", 32000, "syrup", "#1B6CA8"),
]


class Database:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        cols = [r[1] for r in self.q("PRAGMA table_info(medicines)")]
        if "photo" not in cols:
            self.x("ALTER TABLE medicines ADD COLUMN photo TEXT DEFAULT ''")
        self.seed()

    def q(self, sql, a=()):
        return self.conn.execute(sql, a).fetchall()

    def one(self, sql, a=()):
        r = self.q(sql, a)
        return r[0] if r else None

    def x(self, sql, a=()):
        cur = self.conn.execute(sql, a)
        self.conn.commit()
        return cur.lastrowid

    def seed(self):
        ins_user = ("INSERT INTO users(username,password,fullname,email,phone,role,created) "
                    "VALUES(?,?,?,?,?,?,?)")
        if not self.one("SELECT id FROM users LIMIT 1"):
            self.x(ins_user, ("admin", hash_pw("admin123"), "Administrator Klinik",
                              "admin@medicare.id", "0811-0000-000", "admin", now()))
            self.x(ins_user, ("pasien", hash_pw("pasien123"), "Pasien Demo",
                              "pasien@mail.com", "0812-3456-7890", "user", now()))
        if not self.one("SELECT id FROM doctors LIMIT 1"):
            for d in DOCTORS:
                self.x("INSERT INTO doctors(name,specialty,schedule,experience,phone,fee,gender) "
                       "VALUES(?,?,?,?,?,?,?)", d)
        if self.one("PRAGMA user_version")[0] < 2:
            self.x("DELETE FROM medicines")
            self.x("DELETE FROM med_history")
            for i, m in enumerate(MEDS):
                self.x("INSERT INTO medicines(name,category,info,price,stock,kind,color,photo) "
                       "VALUES(?,?,?,?,?,?,?,'')",
                       (m[0], m[1], m[2], m[3], 40 + (i * 7) % 120, m[4], m[5]))
            self.x("PRAGMA user_version=2")


# ======================= KOMPONEN UI =======================
def label(parent, text, size=11, bold=False, fg=TEXT, bg="white", **kw):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                    fg=fg, bg=bg, **kw)

def card(parent, **kw):
    return tk.Frame(parent, bg="white", highlightthickness=1, highlightbackground="#DCE9F0", **kw)

def mk_text(parent, height):
    return tk.Text(parent, height=height, font=(FONT, 11), relief="flat", bg="#F4F8FA",
                   highlightthickness=1, highlightbackground="#D5E3EA", highlightcolor=P1,
                   padx=10, pady=8, wrap="word")

def setup_style(root):
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure("Treeview", background="white", fieldbackground="white", rowheight=32,
                font=(FONT, 10), borderwidth=0, foreground=TEXT)
    s.configure("Treeview.Heading", background="#0B5C7A", foreground="white",
                font=(FONT, 10, "bold"), relief="flat", padding=8)
    s.map("Treeview.Heading", background=[("active", P2)])
    s.map("Treeview", background=[("selected", "#CFEFF2")], foreground=[("selected", TEXT)])
    s.configure("TCombobox", padding=6, fieldbackground="#F4F8FA", background="white")
    s.configure("Vertical.TScrollbar", background="#C9DCE6", troughcolor=BG,
                borderwidth=0, arrowsize=12)
    root.option_add("*TCombobox*Listbox.font", (FONT, 10))

def make_table(parent, cols, widths, height=10):
    wrap = tk.Frame(parent, bg="white", highlightthickness=1, highlightbackground="#DCE9F0")
    tree = ttk.Treeview(wrap, columns=cols, show="headings", height=height, selectmode="browse")
    for c, w in zip(cols, widths):
        tree.heading(c, text=c)
        tree.column(c, width=w, anchor="w", minwidth=40)
    sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    tree.tag_configure("odd", background="#F5FAFC")
    tree.tag_configure("even", background="white")
    return wrap, tree

def fill(tree, rows, ids=None):
    tree.delete(*tree.get_children())
    for i, r in enumerate(rows):
        tree.insert("", "end", iid=str(ids[i]) if ids else None, values=r,
                    tags=("odd" if i % 2 else "even",))

def badge(parent, symbol, c1, c2, size=54, bg="white"):
    cv = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0)
    ph = ImageTk.PhotoImage(grad_round(size, size, c1, c2, 14, "diag"))
    cv.create_image(0, 0, anchor="nw", image=ph)
    cv.create_text(size / 2, size / 2, text=symbol, fill="white", font=(FONT, 16))
    cv.image = ph
    return cv

def center_dialog(win, app):
    win.update_idletasks()
    x = app.winfo_rootx() + (app.winfo_width() - win.winfo_width()) // 2
    y = app.winfo_rooty() + max(10, (app.winfo_height() - win.winfo_height()) // 2)
    win.geometry(f"+{max(x, 0)}+{y}")
    try:
        win.wait_visibility()
        win.grab_set()
    except tk.TclError:
        pass


class GButton(tk.Label):
    """Tombol gradasi modern dengan efek hover."""
    def __init__(self, master, text, command, w=160, h=40, c1=P1, c2=P2, fg="white", size=11, bg=None):
        super().__init__(master, bd=0, bg=bg or master.cget("bg"), cursor="hand2", highlightthickness=0)
        self.cmd = command
        self.n = ImageTk.PhotoImage(self._make(text, w, h, c1, c2, fg, size, 0))
        self.h = ImageTk.PhotoImage(self._make(text, w, h, c1, c2, fg, size, .18))
        self.configure(image=self.n)
        self.bind("<Enter>", lambda e: self.configure(image=self.h))
        self.bind("<Leave>", lambda e: self.configure(image=self.n))
        self.bind("<Button-1>", lambda e: self.cmd())

    @staticmethod
    def _make(text, w, h, c1, c2, fg, size, lift):
        S = 3
        a = lighten(c1, lift) if lift else _rgb(c1)
        b = lighten(c2, lift) if lift else _rgb(c2)
        img = gradient(w * S, h * S, a, b, "h").convert("RGBA")
        img.putalpha(round_mask(w * S, h * S, min(14, h // 2) * S))
        d = ImageDraw.Draw(img)
        text_center(d, w * S, h * S, text, get_font(size * S, True), fg)
        return img.resize((w, h), Image.LANCZOS)


class Field(tk.Frame):
    def __init__(self, master, text, show="", bg="white", width=30):
        super().__init__(master, bg=bg)
        tk.Label(self, text=text.upper(), bg=bg, fg=MUTED, font=(FONT, 8, "bold")).pack(anchor="w")
        box = tk.Frame(self, bg="#F4F8FA", highlightthickness=1,
                       highlightbackground="#D5E3EA", highlightcolor=P1)
        box.pack(fill="x", pady=(3, 0))
        self.e = tk.Entry(box, show=show, width=width, relief="flat", bg="#F4F8FA", fg=TEXT,
                          font=(FONT, 11), insertbackground=TEXT)
        self.e.pack(fill="x", padx=10, pady=8)

    def get(self):
        return self.e.get().strip()

    def set(self, v):
        self.e.delete(0, "end")
        self.e.insert(0, v or "")

    def clear(self):
        self.e.delete(0, "end")


class BannerCanvas(tk.Canvas):
    def __init__(self, master, bx=.5, overlay=None, **kw):
        super().__init__(master, highlightthickness=0, bd=0, **kw)
        self.bx, self.overlay, self._job = bx, overlay, None
        self.bind("<Configure>", self._cfg)

    def _cfg(self, e):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(80, self.paint)

    def paint(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20:
            return
        self.delete("all")
        self.photo = ImageTk.PhotoImage(hospital_banner(w, h, self.bx))
        self.create_image(0, 0, anchor="nw", image=self.photo)
        if self.overlay:
            self.overlay(self, w, h)


class GradCanvas(tk.Canvas):
    def __init__(self, master, c1, c2, mode="v", **kw):
        super().__init__(master, highlightthickness=0, bd=0, **kw)
        self.c1, self.c2, self.mode, self._keep = c1, c2, mode, []
        self.bind("<Configure>", lambda e: self.paint())

    def paint(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 5 or h < 2:
            return
        self.delete("all")
        self._keep = []
        self.bgp = ImageTk.PhotoImage(gradient(w, h, self.c1, self.c2, self.mode))
        self.create_image(0, 0, anchor="nw", image=self.bgp)
        self.decorate(w, h)

    def decorate(self, w, h):
        pass

    def keep(self, pil):
        p = ImageTk.PhotoImage(pil)
        self._keep.append(p)
        return p


class ScrollFrame(tk.Frame):
    def __init__(self, master, bg=BG):
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.winfo_toplevel().scroll_target = self


class PhotoPicker(tk.Frame):
    """Pemilih foto obat. path: None = tidak berubah, '' = dihapus, lainnya = file baru."""
    def __init__(self, master, current=""):
        super().__init__(master, bg="white")
        self.path = None
        self.img = tk.Label(self, bg="white")
        self.img.pack(side="left")
        col = tk.Frame(self, bg="white")
        col.pack(side="left", padx=14)
        GButton(col, "Pilih Foto...", self.choose, w=140, h=34, size=10).pack(anchor="w")
        GButton(col, "Hapus Foto", self.remove, w=140, h=34, size=10,
                c1="#E6EEF2", c2="#E6EEF2", fg=TEXT).pack(anchor="w", pady=(6, 0))
        self.note = label(col, "", 9, fg=MUTED, wraplength=260, justify="left")
        self.note.pack(anchor="w", pady=(6, 0))
        pil = med_photo(current, 80) if current else None
        self.show(pil)
        self.note.config(text="Foto saat ini tersimpan." if pil else "Belum ada foto.")

    def show(self, pil):
        put_image(self.img, pil if pil is not None else placeholder(80, "Foto"))

    def choose(self):
        p = filedialog.askopenfilename(
            parent=self.winfo_toplevel(), title="Pilih foto obat",
            filetypes=[("Gambar", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")])
        if not p:
            return
        try:
            im = ImageOps.pad(load_rgb(p), (80, 80), color="white").convert("RGBA")
            im.putalpha(round_mask(80, 80, 12))
        except Exception as e:
            return messagebox.showerror("Gagal", f"File gambar tidak valid.\n{e}",
                                        parent=self.winfo_toplevel())
        self.path = p
        self.show(im)
        self.note.config(text=os.path.basename(p))

    def remove(self):
        self.path = ""
        self.show(None)
        self.note.config(text="Foto akan dihapus saat disimpan.")

    def get(self):
        return self.path


class FormDialog(tk.Toplevel):
    """fields: (key, label, 'entry'|'text'|'combo'|'photo', [opsi])"""
    def __init__(self, app, title, fields, on_save, data=None, cols=2):
        super().__init__(app)
        self.title(title)
        self.configure(bg="white")
        self.transient(app)
        self.resizable(False, False)
        self.on_save, self.widgets = on_save, {}
        data = data or {}
        body = tk.Frame(self, bg="white")
        body.pack(padx=26, pady=20)
        label(body, title, 15, True).pack(anchor="w", pady=(0, 8))
        grid = tk.Frame(body, bg="white")
        grid.pack(fill="x")
        for i in range(cols):
            grid.grid_columnconfigure(i, weight=1, uniform="f")
        r = c = 0
        for f in fields:
            key, lab, typ = f[:3]
            span = typ in ("text", "photo")
            if span and c != 0:
                r += 1
                c = 0
            cell = tk.Frame(grid, bg="white")
            cell.grid(row=r, column=c, columnspan=cols if span else 1, sticky="ew", padx=6, pady=5)
            label(cell, lab.upper(), 8, True, MUTED).pack(anchor="w", pady=(0, 2))
            if typ == "combo":
                w = ttk.Combobox(cell, values=f[3], state="readonly", width=25)
                w.set(data.get(key) or f[3][0])
                w.pack(fill="x", ipady=3)
            elif typ == "text":
                w = mk_text(cell, 5)
                w.configure(width=56)
                w.insert("1.0", data.get(key, ""))
                w.pack(fill="x")
            elif typ == "photo":
                w = PhotoPicker(cell, data.get(key) or "")
                w.pack(anchor="w")
            else:
                w = tk.Entry(cell, width=26, font=(FONT, 11), relief="flat", bg="#F4F8FA",
                             highlightthickness=1, highlightbackground="#D5E3EA", highlightcolor=P1)
                w.insert(0, str(data.get(key, "")))
                w.pack(fill="x", ipady=5)
            self.widgets[key] = (typ, w)
            if span:
                r += 1
                c = 0
            else:
                c += 1
                if c == cols:
                    r += 1
                    c = 0
        btn = tk.Frame(body, bg="white")
        btn.pack(anchor="e", pady=(16, 0))
        GButton(btn, "Batal", self.destroy, w=100, h=38, c1="#E6EEF2", c2="#E6EEF2",
                fg=TEXT).pack(side="left", padx=6)
        GButton(btn, "Simpan", self.save, w=120, h=38).pack(side="left")
        center_dialog(self, app)

    def save(self):
        v = {}
        for k, (typ, w) in self.widgets.items():
            if typ == "photo":
                v[k] = w.get()
                continue
            v[k] = w.get("1.0", "end").strip() if typ == "text" else w.get().strip()
            if not v[k]:
                return messagebox.showwarning("Perhatian", "Semua kolom wajib diisi.", parent=self)
        err = self.on_save(v)
        if err:
            messagebox.showwarning("Perhatian", err, parent=self)
        else:
            self.destroy()


class MedDetail(tk.Toplevel):
    """Detail obat dengan foto besar."""
    def __init__(self, app, m):
        super().__init__(app)
        self.title(m["name"])
        self.configure(bg="white")
        self.transient(app)
        self.resizable(False, False)
        body = tk.Frame(self, bg="white")
        body.pack(padx=34, pady=24)
        im = tk.Label(body, bg="white")
        put_image(im, med_image(m, 260))
        im.pack()
        real = bool(m["photo"])
        label(body, "Foto asli obat" if real else "Ilustrasi (belum ada foto asli)", 9,
              fg=MUTED).pack(pady=(4, 10))
        label(body, m["name"], 15, True).pack()
        label(body, m["category"], 10, True, m["color"]).pack(pady=(2, 8))
        label(body, m["info"], 10, fg=MUTED, wraplength=320, justify="center").pack()
        label(body, rp(m["price"]), 14, True, P2).pack(pady=(10, 2))
        label(body, f"Stok tersedia: {m['stock']}", 10, True,
              BAD if m["stock"] < 60 else OK).pack()
        GButton(body, "Tutup", self.destroy, w=120, h=38).pack(pady=(16, 0))
        center_dialog(self, app)


# ======================= HALAMAN =======================
class Page(tk.Frame):
    def __init__(self, parent, app, **kw):
        super().__init__(parent, bg=BG)
        self.app, self.db, self.kw = app, app.db, kw
        self.is_admin = app.user["role"] == "admin"
        self.build()

    @property
    def user(self):
        return self.app.user

    def build(self):
        pass

    def go(self, key, **kw):
        self.app.shell.navigate(key, **kw)


def stat_card(parent, symbol, value, text, c1, c2):
    f = card(parent)
    b = badge(f, symbol, c1, c2)
    b.pack(side="left", padx=16, pady=16)
    t = tk.Frame(f, bg="white")
    t.pack(side="left", pady=10)
    label(t, str(value), 22, True).pack(anchor="w")
    label(t, text, 10, fg=MUTED).pack(anchor="w")
    return f

def list_card(parent, title, items):
    f = card(parent)
    label(f, title, 12, True).pack(anchor="w", padx=18, pady=(14, 6))
    if not items:
        label(f, "Belum ada data.", 10, fg=MUTED).pack(anchor="w", padx=18, pady=10)
    for main, sub, status in items:
        r = tk.Frame(f, bg="white")
        r.pack(fill="x", padx=18, pady=5)
        c = tk.Frame(r, bg="white")
        c.pack(side="left")
        label(c, main, 10, True).pack(anchor="w")
        label(c, sub, 9, fg=MUTED).pack(anchor="w")
        label(r, status, 9, True, STATUS_COLOR.get(status, MUTED)).pack(side="right")
        tk.Frame(f, bg="#EEF4F7", height=1).pack(fill="x", padx=18)
    return f


class DashboardPage(Page):
    def build(self):
        u, db = self.user, self.db
        adm = self.is_admin
        first_name = u["fullname"].split()[0]
        if adm:
            subtitle = "Pantau aktivitas klinik hari ini."
        else:
            subtitle = "Semoga sehat selalu. Kelola konsultasi & check up Anda dengan mudah."

        def ov(c, w, h):
            f_big = (FONT, 22, "bold")
            f_mid = (FONT, 11)
            f_small = (FONT, 10, "bold")
            c.create_text(36, 58, anchor="w", text="Halo, " + first_name + "!",
                          fill="white", font=f_big)
            c.create_text(36, 98, anchor="w", text=subtitle, fill="#DDF4F7", font=f_mid)
            c.create_text(36, 130, anchor="w", text=tgl_id(dt.date.today()),
                          fill="white", font=f_small)

        BannerCanvas(self, bx=.82, overlay=ov, height=190).pack(fill="x")
        st = tk.Frame(self, bg=BG)
        st.pack(fill="x", pady=14)
        g = [("#12B5B0", "#1B6CA8"), ("#F4A261", "#E76F51"),
             ("#6C63B5", "#8E7CF0"), ("#2EB67D", "#1E9E8A")]

        def cnt(sql, a=()):
            return db.one(sql, a)[0] or 0

        if adm:
            data = [
                ("👥", cnt("SELECT COUNT(*) FROM users WHERE role='user'"), "Total Pasien"),
                ("💬", cnt("SELECT COUNT(*) FROM consultations WHERE status='Menunggu'"), "Konsultasi Menunggu"),
                ("📅", cnt("SELECT COUNT(*) FROM checkups WHERE status='Menunggu'"), "Check Up Menunggu"),
                ("💊", cnt("SELECT COUNT(*) FROM medicines WHERE stock<60"), "Stok Obat Menipis"),
            ]
        else:
            i = u["id"]
            data = [
                ("💬", cnt("SELECT COUNT(*) FROM consultations WHERE user_id=?", (i,)), "Total Konsultasi"),
                ("📅", cnt("SELECT COUNT(*) FROM checkups WHERE user_id=? "
                           "AND status IN ('Menunggu','Terkonfirmasi')", (i,)), "Jadwal Aktif"),
                ("💊", cnt("SELECT SUM(qty) FROM med_history WHERE user_id=?", (i,)), "Obat Diterima"),
                ("🔬", cnt("SELECT COUNT(*) FROM checkups WHERE user_id=? AND status='Selesai'", (i,)),
                 "Pemeriksaan Selesai"),
            ]
        for k, (s, v, t) in enumerate(data):
            st.grid_columnconfigure(k, weight=1, uniform="s")
            stat_card(st, s, v, t, *g[k]).grid(row=0, column=k, padx=5, sticky="nsew")
        low = tk.Frame(self, bg=BG)
        low.pack(fill="both", expand=True)
        low.grid_columnconfigure(0, weight=1, uniform="l")
        low.grid_columnconfigure(1, weight=1, uniform="l")
        if adm:
            a = [(r["fullname"], r["complaint"][:48], r["status"]) for r in db.q(
                "SELECT u.fullname,c.complaint,c.status FROM consultations c "
                "JOIN users u ON u.id=c.user_id WHERE c.status='Menunggu' ORDER BY c.id DESC LIMIT 4")]
            b = [(r["fullname"], f"{r['kind']} • {r['date']} {r['time']}", r["status"]) for r in db.q(
                "SELECT u.fullname,c.kind,c.date,c.time,c.status FROM checkups c "
                "JOIN users u ON u.id=c.user_id WHERE c.status='Menunggu' ORDER BY c.id DESC LIMIT 4")]
            list_card(low, "Konsultasi Menunggu Balasan", a).grid(row=0, column=0, sticky="nsew", padx=(0, 6))
            list_card(low, "Check Up Menunggu Konfirmasi", b).grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        else:
            a = [(r["kind"], f"{r['date']} • {r['time']}", r["status"]) for r in db.q(
                "SELECT kind,date,time,status FROM checkups WHERE user_id=? "
                "AND status IN ('Menunggu','Terkonfirmasi') ORDER BY date LIMIT 4", (u["id"],))]
            b = [(r["name"], r["complaint"][:48], r["status"]) for r in db.q(
                "SELECT d.name,c.complaint,c.status FROM consultations c "
                "JOIN doctors d ON d.id=c.doctor_id WHERE c.user_id=? ORDER BY c.id DESC LIMIT 4", (u["id"],))]
            list_card(low, "Jadwal Check Up Mendatang", a).grid(row=0, column=0, sticky="nsew", padx=(0, 6))
            list_card(low, "Konsultasi Terbaru", b).grid(row=0, column=1, sticky="nsew", padx=(6, 0))


class DoctorsPage(Page):
    FIELDS = [("name", "Nama Dokter", "entry"), ("specialty", "Spesialisasi", "combo", SPECIALTIES),
              ("schedule", "Jadwal Praktik", "entry"), ("experience", "Pengalaman (tahun)", "entry"),
              ("phone", "No. Telepon", "entry"), ("fee", "Biaya Konsultasi (Rp)", "entry"),
              ("gender", "Jenis Kelamin (L/P)", "combo", ["L", "P"])]

    def build(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        label(top, "Tim dokter spesialis berpengalaman kami", 11, fg=MUTED, bg=BG).pack(side="left")
        if self.is_admin:
            GButton(top, "+ Tambah Dokter", self.add, w=170, h=38).pack(side="right")
        self.sf = ScrollFrame(self)
        self.sf.pack(fill="both", expand=True)
        self.render()

    def render(self):
        inner = self.sf.inner
        for w in inner.winfo_children():
            w.destroy()
        for c in range(3):
            inner.grid_columnconfigure(c, weight=1, uniform="d")
        for i, r in enumerate(self.db.q("SELECT * FROM doctors ORDER BY id")):
            f = card(inner)
            f.grid(row=i // 3, column=i % 3, padx=6, pady=6, sticky="nsew")
            top = tk.Frame(f, bg="white")
            top.pack(fill="x", padx=14, pady=(14, 4))
            av = tk.Label(top, bg="white")
            put_image(av, doctor_avatar(r["name"], r["gender"] == "P", 84))
            av.pack(side="left")
            t = tk.Frame(top, bg="white")
            t.pack(side="left", padx=12, fill="x")
            label(t, r["name"], 11, True, wraplength=170, justify="left").pack(anchor="w")
            label(t, r["specialty"], 10, True, P1, wraplength=170, justify="left").pack(anchor="w")
            label(f, "🕒 " + r["schedule"], 9, fg=MUTED, wraplength=270,
                  justify="left").pack(anchor="w", padx=16, pady=(6, 0))
            label(f, f"🎓 {r['experience']} tahun pengalaman   📞 {r['phone']}", 9,
                  fg=MUTED).pack(anchor="w", padx=16)
            label(f, "Biaya konsultasi " + rp(r["fee"]), 10, True, P2).pack(anchor="w", padx=16, pady=(4, 8))
            b = tk.Frame(f, bg="white")
            b.pack(anchor="w", padx=14, pady=(0, 14))
            if self.is_admin:
                GButton(b, "Edit", lambda r=r: self.edit(r), w=90, h=34).pack(side="left", padx=2)
                GButton(b, "Hapus", lambda r=r: self.delete(r), w=90, h=34,
                        c1="#F26D6D", c2=BAD).pack(side="left", padx=2)
            else:
                GButton(b, "Konsultasi", lambda r=r: self.go("consult", doctor_id=r["id"]),
                        w=115, h=34).pack(side="left", padx=2)
                GButton(b, "Check Up", lambda r=r: self.go("checkup", doctor_id=r["id"]),
                        w=105, h=34, c1="#6C63B5", c2="#8E7CF0").pack(side="left", padx=2)

    def add(self):
        FormDialog(self.app, "Tambah Dokter", self.FIELDS, self.save)

    def edit(self, r):
        FormDialog(self.app, "Edit Dokter", self.FIELDS, lambda v: self.save(v, r["id"]), data=dict(r))

    def save(self, v, did=None):
        try:
            v["experience"] = int(v["experience"])
            v["fee"] = int(v["fee"])
        except ValueError:
            return "Pengalaman dan biaya harus berupa angka."
        if v["gender"] not in ("L", "P"):
            return "Jenis kelamin harus L atau P."
        args = (v["name"], v["specialty"], v["schedule"], v["experience"], v["phone"], v["fee"], v["gender"])
        if did is None:
            self.db.x("INSERT INTO doctors(name,specialty,schedule,experience,phone,fee,gender) "
                      "VALUES(?,?,?,?,?,?,?)", args)
        else:
            self.db.x("UPDATE doctors SET name=?,specialty=?,schedule=?,experience=?,phone=?,fee=?,gender=? "
                      "WHERE id=?", args + (did,))
        self.render()

    def delete(self, r):
        used = self.db.one("SELECT (SELECT COUNT(*) FROM consultations WHERE doctor_id=?)"
                           "+(SELECT COUNT(*) FROM checkups WHERE doctor_id=?)", (r["id"], r["id"]))[0]
        if used:
            return messagebox.showwarning("Tidak bisa dihapus",
                                          "Dokter ini memiliki riwayat konsultasi/check up.")
        if messagebox.askyesno("Hapus", f"Hapus {r['name']}?"):
            self.db.x("DELETE FROM doctors WHERE id=?", (r["id"],))
            self.render()


class MedsPage(Page):
    FIELDS = [("name", "Nama Obat", "entry"), ("category", "Kategori", "combo", CATEGORIES),
              ("info", "Deskripsi", "entry"), ("price", "Harga (Rp)", "entry"),
              ("stock", "Stok", "entry"), ("kind", "Bentuk Ikon (jika tanpa foto)", "combo", KINDS),
              ("color", "Warna Ikon (hex)", "entry"),
              ("photo", "Foto Obat (opsional)", "photo")]

    def build(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *a: self.render())
        box = tk.Frame(top, bg="white", highlightthickness=1, highlightbackground="#D5E3EA")
        box.pack(side="left")
        tk.Entry(box, textvariable=self.q, width=28, relief="flat", font=(FONT, 11)).pack(padx=10, pady=7)
        cats = ["Semua"] + [r[0] for r in self.db.q("SELECT DISTINCT category FROM medicines ORDER BY category")]
        self.cat = ttk.Combobox(top, values=cats, state="readonly", width=18)
        self.cat.set("Semua")
        self.cat.pack(side="left", padx=10, ipady=3)
        self.cat.bind("<<ComboboxSelected>>", lambda e: self.render())
        if self.is_admin:
            GButton(top, "+ Tambah Obat", self.add, w=160, h=38).pack(side="right")
        self.sf = ScrollFrame(self)
        self.sf.pack(fill="both", expand=True)
        self.render()

    def render(self):
        inner = self.sf.inner
        for w in inner.winfo_children():
            w.destroy()
        try:
            self.draw(inner)
        except Exception:
            err = traceback.format_exc()
            print(err)
            tk.Label(inner, text="Terjadi error saat menampilkan obat:\n\n" + err, bg=BG, fg=BAD,
                     font=("Consolas", 9), justify="left", anchor="w").grid(row=0, column=0, sticky="w")

    def draw(self, inner):
        for c in range(4):
            inner.grid_columnconfigure(c, weight=1, uniform="m")
        q, cat = self.q.get().lower(), self.cat.get()
        rows = [r for r in self.db.q("SELECT * FROM medicines ORDER BY name")
                if q in r["name"].lower() and (cat == "Semua" or r["category"] == cat)]
        if not rows:
            label(inner, "Obat tidak ditemukan.", 11, fg=MUTED, bg=BG).grid(
                row=0, column=0, columnspan=4, pady=30)
            return
        for i, m in enumerate(rows):
            f = card(inner)
            f.grid(row=i // 4, column=i % 4, padx=6, pady=6, sticky="nsew")
            b = tk.Frame(f, bg="white")
            b.pack(side="bottom", pady=(4, 12))
            if self.is_admin:
                GButton(b, "Edit", lambda m=m: self.edit(m), w=78, h=32, size=10).pack(side="left", padx=2)
                GButton(b, "Hapus", lambda m=m: self.delete(m), w=78, h=32, size=10,
                        c1="#F26D6D", c2=BAD).pack(side="left", padx=2)
            else:
                GButton(b, "Pesan Obat", lambda m=m: self.order(m), w=160, h=34, size=10).pack()
            im = tk.Label(f, bg="white", cursor="hand2")
            put_image(im, med_image(m, 112))
            im.pack(pady=(14, 6))
            im.bind("<Button-1>", lambda e, m=m: self.detail(m))
            label(f, m["name"], 11, True, wraplength=190).pack()
            label(f, m["category"], 9, True, m["color"]).pack()
            label(f, m["info"], 9, fg=MUTED, wraplength=190, height=3).pack(pady=2)
            label(f, rp(m["price"]), 12, True, P2).pack()
            label(f, f"Stok: {m['stock']}", 9, True, BAD if m["stock"] < 60 else OK).pack()
            lk = label(f, "🔍 Lihat detail & foto", 9, True, P1, cursor="hand2")
            lk.pack(pady=(2, 0))
            lk.bind("<Button-1>", lambda e, m=m: self.detail(m))

    def detail(self, m):
        MedDetail(self.app, m)

    def order(self, m):
        m = self.db.one("SELECT * FROM medicines WHERE id=?", (m["id"],))
        if m["stock"] <= 0:
            return messagebox.showwarning("Stok habis", "Maaf, stok obat ini sedang habis.")
        n = simpledialog.askinteger("Pesan Obat", f"Jumlah {m['name']}:\n(stok tersedia {m['stock']})",
                                    parent=self.app, minvalue=1, maxvalue=m["stock"])
        if not n:
            return
        self.db.x("UPDATE medicines SET stock=stock-? WHERE id=?", (n, m["id"]))
        self.db.x("INSERT INTO med_history(user_id,medicine_id,qty,total,source,note,created) "
                  "VALUES(?,?,?,?,?,?,?)",
                  (self.user["id"], m["id"], n, n * m["price"], "Pembelian Mandiri", "", now()))
        messagebox.showinfo("Berhasil", f"{n} x {m['name']} berhasil dipesan.\n"
                                        f"Total: {rp(n * m['price'])}\nLihat di Riwayat Obat.")
        self.render()

    def add(self):
        FormDialog(self.app, "Tambah Obat", self.FIELDS, self.save,
                   data={"color": "#0FA3B1", "stock": 100, "category": CATEGORIES[0], "kind": "tablet"})

    def edit(self, m):
        FormDialog(self.app, "Edit Obat", self.FIELDS,
                   lambda v: self.save(v, m["id"], m["photo"] or ""), data=dict(m))

    def save(self, v, mid=None, old=""):
        try:
            v["price"] = int(v["price"])
            v["stock"] = int(v["stock"])
        except ValueError:
            return "Harga dan stok harus berupa angka."
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", v["color"]):
            return "Warna harus format hex, contoh #0FA3B1."
        sel = v.pop("photo", None)
        photo = old
        if sel is not None:
            if sel == "":
                photo = ""
            else:
                try:
                    photo = save_med_photo(sel)
                except Exception as e:
                    return f"Foto tidak dapat dibaca.\n{e}"
        a = (v["name"], v["category"], v["info"], v["price"], v["stock"], v["kind"], v["color"], photo)
        if mid is None:
            self.db.x("INSERT INTO medicines(name,category,info,price,stock,kind,color,photo) "
                      "VALUES(?,?,?,?,?,?,?,?)", a)
        else:
            self.db.x("UPDATE medicines SET name=?,category=?,info=?,price=?,stock=?,kind=?,color=?,photo=? "
                      "WHERE id=?", a + (mid,))
        if old and photo != old:
            remove_med_file(old)
        self.render()

    def delete(self, m):
        used = self.db.one("SELECT COUNT(*) FROM med_history WHERE medicine_id=?", (m["id"],))[0]
        if used:
            return messagebox.showwarning(
                "Tidak bisa dihapus",
                "Obat ini sudah ada di riwayat pasien.\nUbah stoknya menjadi 0 jika tidak dijual lagi.")
        if messagebox.askyesno("Hapus", f"Hapus {m['name']}?"):
            self.db.x("DELETE FROM medicines WHERE id=?", (m["id"],))
            remove_med_file(m["photo"] or "")
            self.render()


class ConsultPage(Page):
    def build(self):
        self.docs = self.db.q("SELECT * FROM doctors ORDER BY id")
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True)
        wrap.grid_columnconfigure(0, weight=3)
        wrap.grid_columnconfigure(1, weight=2)
        wrap.grid_rowconfigure(0, weight=1)
        form = card(wrap)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        inn = tk.Frame(form, bg="white")
        inn.pack(fill="both", expand=True, padx=26, pady=22)
        label(inn, "Konsultasi Online", 16, True).pack(anchor="w")
        label(inn, "Ceritakan keluhan Anda, dokter kami akan membalas secepatnya.", 10,
              fg=MUTED).pack(anchor="w", pady=(2, 16))
        label(inn, "PILIH DOKTER", 8, True, MUTED).pack(anchor="w")
        self.cb = ttk.Combobox(inn, state="readonly", font=(FONT, 11),
                               values=[f"{d['name']} — {d['specialty']}" for d in self.docs])
        self.cb.pack(fill="x", pady=(4, 14), ipady=4)
        label(inn, "KELUHAN / PERTANYAAN", 8, True, MUTED).pack(anchor="w")
        self.txt = mk_text(inn, 9)
        self.txt.pack(fill="x", pady=(4, 0))
        GButton(inn, "Kirim Konsultasi", self.send, w=220, h=44).pack(anchor="w", pady=18)
        prev = card(wrap)
        prev.grid(row=0, column=1, sticky="nsew")
        self.pv = tk.Frame(prev, bg="white")
        self.pv.pack(fill="both", expand=True, padx=20, pady=22)
        self.cb.bind("<<ComboboxSelected>>", lambda e: self.preview())
        did = self.kw.get("doctor_id")
        for i, d in enumerate(self.docs):
            if d["id"] == did:
                self.cb.current(i)
        self.preview()

    def preview(self):
        for w in self.pv.winfo_children():
            w.destroy()
        i = self.cb.current()
        if i < 0:
            return label(self.pv, "Pilih dokter untuk melihat profilnya.", 10, fg=MUTED).pack(pady=40)
        d = self.docs[i]
        av = tk.Label(self.pv, bg="white")
        put_image(av, doctor_avatar(d["name"], d["gender"] == "P", 120))
        av.pack(pady=(10, 8))
        label(self.pv, d["name"], 13, True, wraplength=300).pack()
        label(self.pv, d["specialty"], 11, True, P1).pack(pady=(2, 10))
        label(self.pv, "🕒 " + d["schedule"], 10, fg=MUTED, wraplength=300).pack()
        label(self.pv, f"🎓 {d['experience']} tahun pengalaman", 10, fg=MUTED).pack(pady=2)
        label(self.pv, "Biaya " + rp(d["fee"]), 12, True, P2).pack(pady=8)

    def send(self):
        i, t = self.cb.current(), self.txt.get("1.0", "end").strip()
        if i < 0:
            return messagebox.showwarning("Perhatian", "Pilih dokter terlebih dahulu.")
        if len(t) < 10:
            return messagebox.showwarning("Perhatian", "Tuliskan keluhan minimal 10 karakter.")
        self.db.x("INSERT INTO consultations(user_id,doctor_id,complaint,created) VALUES(?,?,?,?)",
                  (self.user["id"], self.docs[i]["id"], t, now()))
        messagebox.showinfo("Terkirim",
                            "Konsultasi berhasil dikirim. Jawaban dokter dapat dilihat di Riwayat Konsultasi.")
        self.go("h_consult")


class AdminConsultPage(Page):
    def build(self):
        self.cur, self.items, self.meds, self.cats = None, [], [], []
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", pady=(0, 8))
        label(bar, "Filter status:", 10, fg=MUTED, bg=BG).pack(side="left")
        self.flt = ttk.Combobox(bar, values=["Semua", "Menunggu", "Dijawab"], state="readonly", width=14)
        self.flt.set("Semua")
        self.flt.pack(side="left", padx=8)
        self.flt.bind("<<ComboboxSelected>>", lambda e: self.load())
        wrap, self.tree = make_table(self, ("ID", "Tanggal", "Pasien", "Dokter", "Keluhan", "Status"),
                                     (50, 130, 150, 190, 360, 90), 5)
        wrap.pack(fill="x")
        self.tree.bind("<<TreeviewSelect>>", self.pick)
        det = card(self)
        det.pack(fill="both", expand=True, pady=(12, 0))
        det.grid_columnconfigure(0, weight=1, uniform="c")
        det.grid_columnconfigure(1, weight=1, uniform="c")
        det.grid_rowconfigure(0, weight=1)
        L = tk.Frame(det, bg="white")
        L.grid(row=0, column=0, sticky="nsew", padx=(18, 9), pady=12)
        R = tk.Frame(det, bg="white")
        R.grid(row=0, column=1, sticky="nsew", padx=(9, 18), pady=12)

        label(L, "KELUHAN PASIEN", 8, True, MUTED).pack(anchor="w")
        self.tc = mk_text(L, 3)
        self.tc.pack(fill="x", pady=(2, 8))
        label(L, "JAWABAN / DIAGNOSIS DOKTER", 8, True, MUTED).pack(anchor="w")
        self.ta = mk_text(L, 5)
        self.ta.pack(fill="x", pady=2)
        GButton(L, "Kirim Jawaban", self.send, w=200, h=42).pack(anchor="w", pady=10)

        label(R, "RESEP OBAT (OPSIONAL)", 8, True, MUTED).pack(anchor="w")
        self.lbl_spec = label(R, "", 10, True, P1, wraplength=330, justify="left")
        self.lbl_spec.pack(anchor="w", pady=(2, 0))
        self.lbl_cats = label(R, "", 9, fg=MUTED, wraplength=330, justify="left")
        self.lbl_cats.pack(anchor="w", pady=(0, 4))
        self.cb_cat = ttk.Combobox(R, state="disabled")
        self.cb_cat.pack(fill="x", pady=2, ipady=2)
        self.cb_cat.bind("<<ComboboxSelected>>", lambda e: self.load_meds())
        self.cb_med = ttk.Combobox(R, state="disabled")
        self.cb_med.pack(fill="x", pady=2, ipady=2)
        self.cb_med.bind("<<ComboboxSelected>>", lambda e: self.pick_med())
        mid = tk.Frame(R, bg="white")
        mid.pack(fill="x", pady=4)
        self.pv_img = tk.Label(mid, bg="white")
        self.pv_img.pack(side="left")
        rt = tk.Frame(mid, bg="white")
        rt.pack(side="left", padx=10, fill="x")
        self.pv_txt = label(rt, "", 9, True, TEXT, wraplength=250, justify="left")
        self.pv_txt.pack(anchor="w")
        row = tk.Frame(rt, bg="white")
        row.pack(anchor="w", pady=(4, 0))
        label(row, "Jumlah:", 9, fg=MUTED).pack(side="left")
        self.qty = tk.Spinbox(row, from_=1, to=30, width=4, font=(FONT, 11))
        self.qty.pack(side="left", padx=6)
        GButton(row, "+ Tambah ke Resep", self.add_item, w=150, h=32, size=9).pack(side="left")
        self.lst = tk.Listbox(R, height=3, font=(FONT, 10), relief="flat", bg="#F4F8FA",
                              highlightthickness=1, highlightbackground="#D5E3EA",
                              activestyle="none", selectbackground="#CFEFF2", selectforeground=TEXT)
        self.lst.pack(fill="x", pady=(4, 2))
        lk = label(R, "✕ Hapus obat terpilih dari resep", 9, True, BAD, cursor="hand2")
        lk.pack(anchor="w")
        lk.bind("<Button-1>", lambda e: self.remove_item())
        self.reset_detail()
        self.load()

    # ---------- data konsultasi ----------
    def load(self):
        f = self.flt.get()
        sql = ("SELECT c.id,c.created,u.fullname,d.name,c.complaint,c.status FROM consultations c "
               "JOIN users u ON u.id=c.user_id JOIN doctors d ON d.id=c.doctor_id"
               + ("" if f == "Semua" else " WHERE c.status=?") + " ORDER BY c.id DESC")
        rows = self.db.q(sql, () if f == "Semua" else (f,))
        fill(self.tree, [(r[0], r[1], r[2], r[3], r[4].replace("\n", " "), r[5]) for r in rows],
             [r[0] for r in rows])

    def reset_detail(self):
        self.cur, self.items, self.meds, self.cats = None, [], [], []
        self.tc.configure(state="normal")
        self.tc.delete("1.0", "end")
        self.tc.configure(state="disabled")
        self.ta.delete("1.0", "end")
        self.lbl_spec.config(text="Pilih konsultasi pada tabel terlebih dahulu.")
        self.lbl_cats.config(text="")
        self.cb_cat.configure(state="disabled", values=[])
        self.cb_cat.set("")
        self.cb_med.configure(state="disabled", values=[])
        self.cb_med.set("")
        self.refresh_items()
        self.show_med(None)

    def pick(self, e):
        s = self.tree.selection()
        if not s:
            return
        self.cur = int(s[0])
        r = self.db.one("SELECT c.*, d.specialty FROM consultations c "
                        "JOIN doctors d ON d.id=c.doctor_id WHERE c.id=?", (self.cur,))
        self.tc.configure(state="normal")
        self.tc.delete("1.0", "end")
        self.tc.insert("1.0", r["complaint"])
        self.tc.configure(state="disabled")
        self.ta.delete("1.0", "end")
        self.ta.insert("1.0", r["answer"] or "")
        self.items = []
        self.refresh_items()
        self.set_specialty(r["specialty"])

    # ---------- resep: hanya obat yang sesuai spesialis ----------
    def set_specialty(self, spec):
        self.cats = SPECIALTY_CATS.get(spec, DEFAULT_CATS)
        self.lbl_spec.config(text="Dokter: " + spec)
        self.lbl_cats.config(text="Obat yang tersedia untuk resep: " + ", ".join(self.cats))
        self.cb_cat.configure(state="readonly", values=["Semua kategori terkait"] + self.cats)
        self.cb_cat.current(0)
        self.load_meds()

    def load_meds(self):
        idx = self.cb_cat.current()
        cats = self.cats if idx <= 0 else [self.cats[idx - 1]]
        ph = ",".join("?" * len(cats))
        self.meds = self.db.q(f"SELECT * FROM medicines WHERE category IN ({ph}) AND stock>0 "
                              "ORDER BY category, name", tuple(cats))
        self.cb_med.configure(state="readonly",
                              values=[f"{m['name']}  •  {m['category']}" for m in self.meds])
        self.cb_med.set("")
        self.show_med(None)

    def pick_med(self):
        i = self.cb_med.current()
        self.show_med(self.meds[i] if i >= 0 else None)

    def show_med(self, m):
        if m is None:
            put_image(self.pv_img, placeholder(56, "Obat"))
            self.pv_txt.config(text="Pilih obat untuk melihat gambar dan stok.")
        else:
            put_image(self.pv_img, med_image(m, 56))
            self.pv_txt.config(text=f"{m['name']}\n{rp(m['price'])}  •  stok {m['stock']}")

    def add_item(self):
        if not self.cur:
            return messagebox.showwarning("Perhatian", "Pilih konsultasi pada tabel terlebih dahulu.")
        i = self.cb_med.current()
        if i < 0:
            return messagebox.showwarning("Perhatian", "Pilih obat terlebih dahulu.")
        m = self.meds[i]
        try:
            n = int(self.qty.get())
        except ValueError:
            return messagebox.showwarning("Perhatian", "Jumlah obat tidak valid.")
        taken = sum(q for mm, q in self.items if mm["id"] == m["id"])
        if n < 1 or n + taken > m["stock"]:
            return messagebox.showwarning("Perhatian",
                                          f"Jumlah tidak valid atau melebihi stok ({m['stock']}).")
        for it in self.items:
            if it[0]["id"] == m["id"]:
                it[1] += n
                break
        else:
            self.items.append([m, n])
        self.refresh_items()

    def remove_item(self):
        s = self.lst.curselection()
        if s:
            del self.items[s[0]]
            self.refresh_items()

    def refresh_items(self):
        self.lst.delete(0, "end")
        for m, n in self.items:
            self.lst.insert("end", f"{n} x {m['name']}")

    def send(self):
        if not self.cur:
            return messagebox.showwarning("Perhatian", "Pilih konsultasi pada tabel terlebih dahulu.")
        ans = self.ta.get("1.0", "end").strip()
        if len(ans) < 5:
            return messagebox.showwarning("Perhatian", "Isi jawaban dokter terlebih dahulu.")
        c = self.db.one("SELECT * FROM consultations WHERE id=?", (self.cur,))
        if self.items and c["status"] == "Dijawab":
            return messagebox.showwarning("Perhatian",
                                          "Konsultasi ini sudah dijawab, resep tidak bisa ditambah lagi.")
        for m, n in self.items:
            stock = self.db.one("SELECT stock FROM medicines WHERE id=?", (m["id"],))["stock"]
            if n > stock:
                return messagebox.showwarning("Perhatian",
                                              f"Stok {m['name']} tidak cukup (tersedia {stock}).")
        for m, n in self.items:
            self.db.x("UPDATE medicines SET stock=stock-? WHERE id=?", (n, m["id"]))
            self.db.x("INSERT INTO med_history(user_id,medicine_id,qty,total,source,note,created) "
                      "VALUES(?,?,?,?,?,?,?)",
                      (c["user_id"], m["id"], n, n * m["price"], "Resep Dokter",
                       f"Konsultasi #{c['id']}", now()))
        if self.items:
            ans += "\n\nResep obat: " + ", ".join(f"{n} x {m['name']}" for m, n in self.items)
        self.db.x("UPDATE consultations SET answer=?,status='Dijawab',answered=? WHERE id=?",
                  (ans, now(), self.cur))
        messagebox.showinfo("Berhasil", "Jawaban berhasil dikirim ke pasien.")
        self.reset_detail()
        self.load()


class CheckupPage(Page):
    KINDS = ["Medical Check Up Umum", "Cek Darah Lengkap", "Gula Darah & Kolesterol", "EKG Jantung",
             "Rontgen Thorax", "USG", "Pemeriksaan Mata", "Pemeriksaan Gigi", "Tes Fungsi Paru"]
    TIMES = ["08:00", "09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"]

    def build(self):
        self.docs = self.db.q("SELECT * FROM doctors ORDER BY id")
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True)
        wrap.grid_columnconfigure(0, weight=2)
        wrap.grid_columnconfigure(1, weight=3)
        wrap.grid_rowconfigure(0, weight=1)
        f = card(wrap)
        f.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        inn = tk.Frame(f, bg="white")
        inn.pack(fill="both", expand=True, padx=24, pady=20)
        label(inn, "Buat Jadwal Check Up", 15, True).pack(anchor="w", pady=(0, 10))

        def combo(t, vals):
            label(inn, t, 8, True, MUTED).pack(anchor="w", pady=(8, 2))
            c = ttk.Combobox(inn, values=vals, state="readonly", font=(FONT, 10))
            c.pack(fill="x", ipady=3)
            return c

        self.kind = combo("JENIS PEMERIKSAAN", self.KINDS)
        self.kind.current(0)
        self.doc = combo("DOKTER", [f"{d['name']} — {d['specialty']}" for d in self.docs])
        today = dt.date.today()
        dates = []
        for i in range(1, 15):
            day = today + dt.timedelta(i)
            dates.append(f"{day.isoformat()} ({HARI[day.weekday()][:3]})")
        self.date = combo("TANGGAL", dates)
        self.date.current(0)
        self.time = combo("JAM", self.TIMES)
        self.time.current(0)
        did = self.kw.get("doctor_id")
        for i, d in enumerate(self.docs):
            if d["id"] == did:
                self.doc.current(i)
        GButton(inn, "Buat Jadwal", self.book, w=200, h=42).pack(anchor="w", pady=18)
        r = tk.Frame(wrap, bg=BG)
        r.grid(row=0, column=1, sticky="nsew")
        label(r, "Jadwal Saya", 13, True, bg=BG).pack(anchor="w", pady=(0, 6))
        w, self.tree = make_table(r, ("Tanggal", "Jam", "Pemeriksaan", "Dokter", "Status"),
                                  (95, 60, 160, 180, 90), 12)
        w.pack(fill="both", expand=True)
        GButton(r, "Batalkan Jadwal", self.cancel, w=170, h=38, c1="#F26D6D", c2=BAD).pack(anchor="w", pady=10)
        self.load()

    def load(self):
        rows = self.db.q("SELECT c.id,c.date,c.time,c.kind,d.name,c.status FROM checkups c "
                         "JOIN doctors d ON d.id=c.doctor_id WHERE c.user_id=? "
                         "ORDER BY c.date DESC,c.time", (self.user["id"],))
        fill(self.tree, [tuple(r)[1:] for r in rows], [r[0] for r in rows])

    def book(self):
        if self.doc.current() < 0:
            return messagebox.showwarning("Perhatian", "Pilih dokter terlebih dahulu.")
        d = self.docs[self.doc.current()]
        date, tm = self.date.get()[:10], self.time.get()
        if self.db.one("SELECT id FROM checkups WHERE doctor_id=? AND date=? AND time=? "
                       "AND status!='Dibatalkan'", (d["id"], date, tm)):
            return messagebox.showwarning("Jadwal penuh", "Jam tersebut sudah terisi, pilih jam lain.")
        self.db.x("INSERT INTO checkups(user_id,doctor_id,kind,date,time,created) VALUES(?,?,?,?,?,?)",
                  (self.user["id"], d["id"], self.kind.get(), date, tm, now()))
        messagebox.showinfo("Berhasil", "Jadwal check up dibuat. Menunggu konfirmasi admin.")
        self.load()

    def cancel(self):
        s = self.tree.selection()
        if not s:
            return messagebox.showwarning("Perhatian", "Pilih jadwal terlebih dahulu.")
        r = self.db.one("SELECT status FROM checkups WHERE id=?", (int(s[0]),))
        if r["status"] not in ("Menunggu", "Terkonfirmasi"):
            return messagebox.showinfo("Info", "Jadwal ini tidak dapat dibatalkan.")
        if messagebox.askyesno("Batalkan", "Batalkan jadwal ini?"):
            self.db.x("UPDATE checkups SET status='Dibatalkan' WHERE id=?", (int(s[0]),))
            self.load()


class AdminCheckupPage(Page):
    def build(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        GButton(bar, "Konfirmasi", lambda: self.set("Terkonfirmasi"),
                w=140, h=38).pack(side="left", padx=(0, 8))
        GButton(bar, "Selesai & Isi Hasil", lambda: self.set("Selesai"), w=180, h=38,
                c1="#2EB67D", c2="#1E9E8A").pack(side="left", padx=(0, 8))
        GButton(bar, "Batalkan", lambda: self.set("Dibatalkan"), w=120, h=38,
                c1="#F26D6D", c2=BAD).pack(side="left")
        w, self.tree = make_table(self, ("ID", "Pasien", "Tanggal", "Jam", "Pemeriksaan", "Dokter", "Status"),
                                  (50, 170, 100, 60, 200, 210, 100), 14)
        w.pack(fill="both", expand=True)
        self.load()

    def load(self):
        rows = self.db.q("SELECT c.id,u.fullname,c.date,c.time,c.kind,d.name,c.status FROM checkups c "
                         "JOIN users u ON u.id=c.user_id JOIN doctors d ON d.id=c.doctor_id "
                         "ORDER BY c.date DESC,c.time")
        fill(self.tree, [tuple(r) for r in rows], [r[0] for r in rows])

    def set(self, status):
        s = self.tree.selection()
        if not s:
            return messagebox.showwarning("Perhatian", "Pilih jadwal pada tabel terlebih dahulu.")
        cid = int(s[0])
        if status == "Selesai":
            FormDialog(self.app, "Hasil Pemeriksaan", [("result", "Hasil Pemeriksaan", "text")],
                       lambda v: self.finish(cid, v["result"]))
        else:
            self.db.x("UPDATE checkups SET status=? WHERE id=?", (status, cid))
            self.load()

    def finish(self, cid, result):
        self.db.x("UPDATE checkups SET status='Selesai',result=? WHERE id=?", (result, cid))
        self.load()


class HistoryPage(Page):
    SQL, WHERE, UID, ORDER, COLS, W = "", "", "", "", [], []

    def fmt(self, r):
        return r

    def build(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        label(top, "Cari:", 10, fg=MUTED, bg=BG).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *a: self.show())
        box = tk.Frame(top, bg="white", highlightthickness=1, highlightbackground="#D5E3EA")
        box.pack(side="left", padx=8)
        tk.Entry(box, textvariable=self.q, width=30, relief="flat", font=(FONT, 11)).pack(padx=10, pady=6)
        label(top, "Klik ganda baris untuk melihat detail lengkap.", 9, fg=MUTED, bg=BG).pack(side="right")
        cols = (["Pasien"] if self.is_admin else []) + self.COLS
        widths = ([150] if self.is_admin else []) + self.W
        w, self.tree = make_table(self, cols, widths, 14)
        w.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self.detail)
        conds = ([self.WHERE] if self.WHERE else []) + ([] if self.is_admin else [f"{self.UID}=?"])
        sql = self.SQL + (" WHERE " + " AND ".join(conds) if conds else "") + self.ORDER
        rows = self.db.q(sql, () if self.is_admin else (self.user["id"],))
        self.rows = []
        for r in rows:
            r = list(self.fmt(tuple(r)))
            r = [str(x if x is not None else "").replace("\n", " ") for x in r]
            self.rows.append(tuple([r[-1]] + r[:-1]) if self.is_admin else tuple(r[:-1]))
        self.show()

    def show(self):
        q = self.q.get().lower()
        fill(self.tree, [r for r in self.rows if q in " ".join(r).lower()])

    def detail(self, e):
        s = self.tree.selection()
        if not s:
            return
        v = self.tree.item(s[0], "values")
        cols = self.tree["columns"]
        messagebox.showinfo("Detail", "\n\n".join(f"{c}: {x}" for c, x in zip(cols, v)))


class HConsult(HistoryPage):
    SQL = ("SELECT c.created,d.name,c.complaint,c.answer,c.status,u.fullname FROM consultations c "
           "JOIN doctors d ON d.id=c.doctor_id JOIN users u ON u.id=c.user_id")
    UID, ORDER = "c.user_id", " ORDER BY c.id DESC"
    COLS, W = ["Tanggal", "Dokter", "Keluhan", "Jawaban Dokter", "Status"], [130, 180, 250, 300, 90]


class HMed(HistoryPage):
    SQL = ("SELECT h.created,m.name,h.qty,h.total,h.source,u.fullname FROM med_history h "
           "JOIN medicines m ON m.id=h.medicine_id JOIN users u ON u.id=h.user_id")
    UID, ORDER = "h.user_id", " ORDER BY h.id DESC"
    COLS, W = ["Tanggal", "Nama Obat", "Jumlah", "Total", "Sumber"], [130, 260, 80, 130, 170]

    def fmt(self, r):
        return (r[0], r[1], r[2], rp(r[3]), r[4], r[5])


class HExam(HistoryPage):
    SQL = ("SELECT c.date,c.time,c.kind,d.name,c.result,u.fullname FROM checkups c "
           "JOIN doctors d ON d.id=c.doctor_id JOIN users u ON u.id=c.user_id")
    WHERE, UID, ORDER = "c.status='Selesai'", "c.user_id", " ORDER BY c.date DESC"
    COLS, W = ["Tanggal", "Jam", "Jenis Pemeriksaan", "Dokter", "Hasil Pemeriksaan"], [100, 60, 190, 190, 330]


class UsersPage(Page):
    def build(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        GButton(bar, "Hapus Pengguna", self.delete, w=170, h=38, c1="#F26D6D", c2=BAD).pack(side="left")
        w, self.tree = make_table(self, ("ID", "Username", "Nama Lengkap", "Email", "Telepon", "Role", "Terdaftar"),
                                  (50, 120, 200, 200, 130, 70, 130), 14)
        w.pack(fill="both", expand=True)
        self.load()

    def load(self):
        rows = self.db.q("SELECT id,username,fullname,email,phone,role,created FROM users ORDER BY id")
        fill(self.tree, [tuple(r) for r in rows], [r[0] for r in rows])

    def delete(self):
        s = self.tree.selection()
        if not s:
            return messagebox.showwarning("Perhatian", "Pilih pengguna terlebih dahulu.")
        uid = int(s[0])
        u = self.db.one("SELECT * FROM users WHERE id=?", (uid,))
        if u["role"] == "admin":
            return messagebox.showwarning("Ditolak", "Akun admin tidak dapat dihapus.")
        if messagebox.askyesno("Hapus", f"Hapus {u['fullname']} beserta seluruh riwayatnya?"):
            for t in ("consultations", "checkups", "med_history"):
                self.db.x(f"DELETE FROM {t} WHERE user_id=?", (uid,))
            self.db.x("DELETE FROM users WHERE id=?", (uid,))
            self.load()


class SettingsPage(Page):
    def build(self):
        self.grid_columnconfigure(0, weight=1, uniform="s")
        self.grid_columnconfigure(1, weight=1, uniform="s")
        self.grid_rowconfigure(0, weight=1)
        L = card(self)
        L.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        li = tk.Frame(L, bg="white")
        li.pack(fill="both", expand=True, padx=28, pady=20)
        label(li, "Profil Saya", 15, True).pack(anchor="w")
        self.av = tk.Label(li, bg="white")
        self.av.pack(pady=(12, 6))
        self.show_photo()
        b = tk.Frame(li, bg="white")
        b.pack(pady=(0, 12))
        GButton(b, "Ganti Foto Profil", self.change_photo, w=160, h=36, size=10).pack(side="left", padx=4)
        GButton(b, "Hapus Foto", self.remove_photo, w=110, h=36, size=10,
                c1="#E6EEF2", c2="#E6EEF2", fg=TEXT).pack(side="left", padx=4)
        self.f_name = Field(li, "Nama Lengkap")
        self.f_name.pack(fill="x", pady=4)
        self.f_mail = Field(li, "Email")
        self.f_mail.pack(fill="x", pady=4)
        self.f_tel = Field(li, "No. Telepon")
        self.f_tel.pack(fill="x", pady=4)
        for f, k in ((self.f_name, "fullname"), (self.f_mail, "email"), (self.f_tel, "phone")):
            f.set(self.user[k])
        GButton(li, "Simpan Profil", self.save_profile, w=170, h=40).pack(anchor="w", pady=12)
        R = card(self)
        R.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ri = tk.Frame(R, bg="white")
        ri.pack(fill="both", expand=True, padx=28, pady=20)
        label(ri, "Keamanan Akun", 15, True).pack(anchor="w")
        role = "Administrator" if self.is_admin else "Pasien"
        label(ri, f"Username: {self.user['username']}   •   Role: {role}", 10,
              fg=MUTED).pack(anchor="w", pady=(2, 12))
        self.p_old = Field(ri, "Password Lama", show="•")
        self.p_old.pack(fill="x", pady=4)
        self.p_new = Field(ri, "Password Baru", show="•")
        self.p_new.pack(fill="x", pady=4)
        self.p_cf = Field(ri, "Konfirmasi Password Baru", show="•")
        self.p_cf.pack(fill="x", pady=4)
        GButton(ri, "Ubah Password", self.change_pw, w=170, h=40,
                c1="#6C63B5", c2="#8E7CF0").pack(anchor="w", pady=12)
        label(ri, "MediCare Clinic v1.1\nSistem Informasi Klinik — Python OOP", 9,
              fg=MUTED, justify="left").pack(side="bottom", anchor="w")

    def show_photo(self):
        put_image(self.av, avatar_for(self.user, 130))

    def after_photo(self):
        self.app.refresh_user()
        self.show_photo()
        self.app.shell.refresh_user()

    def change_photo(self):
        p = filedialog.askopenfilename(title="Pilih foto profil",
                                       filetypes=[("Gambar", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")])
        if not p:
            return
        try:
            im = load_rgb(p)
            w, h = im.size
            s = min(w, h)
            box = ((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)
            im = im.crop(box).resize((400, 400), Image.LANCZOS)
            name = f"user_{self.user['id']}_{int(dt.datetime.now().timestamp())}.png"
            im.save(os.path.join(PHOTO_DIR, name))
        except Exception as e:
            return messagebox.showerror("Gagal", f"File gambar tidak valid.\n{e}")
        self.remove_file()
        self.db.x("UPDATE users SET photo=? WHERE id=?", (name, self.user["id"]))
        self.after_photo()

    def remove_file(self):
        old = self.user.get("photo")
        if old and os.path.exists(os.path.join(PHOTO_DIR, old)):
            try:
                os.remove(os.path.join(PHOTO_DIR, old))
            except OSError:
                pass

    def remove_photo(self):
        self.remove_file()
        self.db.x("UPDATE users SET photo='' WHERE id=?", (self.user["id"],))
        self.after_photo()

    def save_profile(self):
        n, m, t = self.f_name.get(), self.f_mail.get(), self.f_tel.get()
        if not n:
            return messagebox.showwarning("Perhatian", "Nama tidak boleh kosong.")
        if m and "@" not in m:
            return messagebox.showwarning("Perhatian", "Format email tidak valid.")
        self.db.x("UPDATE users SET fullname=?,email=?,phone=? WHERE id=?", (n, m, t, self.user["id"]))
        self.after_photo()
        messagebox.showinfo("Berhasil", "Profil berhasil diperbarui.")

    def change_pw(self):
        o, n, c = self.p_old.get(), self.p_new.get(), self.p_cf.get()
        cur = self.db.one("SELECT password FROM users WHERE id=?", (self.user["id"],))[0]
        if hash_pw(o) != cur:
            return messagebox.showerror("Gagal", "Password lama salah.")
        if len(n) < 6:
            return messagebox.showwarning("Perhatian", "Password baru minimal 6 karakter.")
        if n != c:
            return messagebox.showwarning("Perhatian", "Konfirmasi password tidak sama.")
        self.db.x("UPDATE users SET password=? WHERE id=?", (hash_pw(n), self.user["id"]))
        for f in (self.p_old, self.p_new, self.p_cf):
            f.clear()
        messagebox.showinfo("Berhasil", "Password berhasil diubah.")


# ======================= SHELL, SIDEBAR, AUTH =======================
USER_MENU = [("dash", "Dashboard", "🏠"), ("doctors", "Daftar Dokter", "🩺"),
             ("meds", "Daftar Obat", "💊"), ("consult", "Konsultasi", "💬"),
             ("checkup", "Jadwal Check Up", "📅"), ("h_consult", "Riwayat Konsultasi", "🗂"),
             ("h_med", "Riwayat Obat", "🧾"), ("h_exam", "Riwayat Pemeriksaan", "🔬"),
             ("settings", "Pengaturan", "⚙")]
ADMIN_MENU = [("dash", "Dashboard", "🏠"), ("doctors", "Kelola Dokter", "🩺"),
              ("meds", "Kelola Obat", "💊"), ("consult", "Konsultasi Pasien", "💬"),
              ("checkup", "Jadwal Check Up", "📅"), ("h_consult", "Riwayat Konsultasi", "🗂"),
              ("h_med", "Riwayat Obat", "🧾"), ("h_exam", "Riwayat Pemeriksaan", "🔬"),
              ("users", "Data Pengguna", "👥"), ("settings", "Pengaturan", "⚙")]

def page_class(key, admin):
    return {"dash": DashboardPage, "doctors": DoctorsPage, "meds": MedsPage,
            "consult": AdminConsultPage if admin else ConsultPage,
            "checkup": AdminCheckupPage if admin else CheckupPage,
            "h_consult": HConsult, "h_med": HMed, "h_exam": HExam,
            "users": UsersPage, "settings": SettingsPage}[key]


class Sidebar(GradCanvas):
    ROW = 44

    def __init__(self, master, menu, on_select, app):
        super().__init__(master, "#0B3C5D", "#12A5B5", "diag", width=250)
        self.menu, self.on_select, self.app, self.active = menu, on_select, app, "dash"

    def decorate(self, w, h):
        self.create_oval(24, 22, 64, 62, fill="white", outline="")
        self.create_text(44, 42, text="✚", fill=BAD, font=(FONT, 18, "bold"))
        self.create_text(76, 36, text="MediCare", anchor="w", fill="white", font=(FONT, 17, "bold"))
        self.create_text(77, 56, text="CLINIC & PHARMACY", anchor="w", fill="#BDEBF0",
                         font=(FONT, 8, "bold"))
        u = self.app.user
        self.create_image(24, 88, anchor="nw", image=self.keep(avatar_for(u, 52)))
        name = u["fullname"] if len(u["fullname"]) < 18 else u["fullname"][:16] + "…"
        self.create_text(86, 104, anchor="w", text=name, fill="white", font=(FONT, 11, "bold"))
        role = "Administrator" if u["role"] == "admin" else "Pasien"
        self.create_text(86, 124, anchor="w", text=role, fill="#BDEBF0", font=(FONT, 9))
        self.create_line(24, 156, w - 24, 156, fill="#5FC3CE")
        for i, (k, t, ic) in enumerate(self.menu):
            self._row(k, t, ic, 168 + i * self.ROW, w)
        self._row("logout", "Keluar / Logout", "⏻", h - 62, w)

    def _row(self, key, text, icon, y, w):
        active = key == self.active
        size = (w - 28, self.ROW - 6)

        def img(alpha):
            im = Image.new("RGBA", size, (255, 255, 255, 0))
            im.paste(Image.new("RGBA", size, (255, 255, 255, alpha)), (0, 0),
                     round_mask(size[0], size[1], 12))
            return im

        normal = self.keep(img(70 if active else 0))
        hover = self.keep(img(70 if active else 30))
        tag = "row_" + key
        rid = self.create_image(14, y, anchor="nw", image=normal, tags=(tag,))
        self.create_text(38, y + 19, text=icon, fill="white", font=(FONT, 13), tags=(tag,))
        self.create_text(62, y + 19, anchor="w", text=text, fill="white",
                         font=(FONT, 11, "bold" if active else "normal"), tags=(tag,))
        if active:
            self.create_rectangle(0, y + 6, 4, y + 32, fill="white", outline="")
        self.tag_bind(tag, "<Button-1>",
                      lambda e, k=key: self.app.logout() if k == "logout" else self.on_select(k))
        self.tag_bind(tag, "<Enter>",
                      lambda e: (self.itemconfig(rid, image=hover), self.config(cursor="hand2")))
        self.tag_bind(tag, "<Leave>",
                      lambda e: (self.itemconfig(rid, image=normal), self.config(cursor="")))


class Shell(tk.Frame):
    def __init__(self, app):
        super().__init__(app, bg=BG)
        self.app = app
        self.admin = app.user["role"] == "admin"
        self.menu = ADMIN_MENU if self.admin else USER_MENU
        self.side = Sidebar(self, self.menu, self.navigate, app)
        self.side.pack(side="left", fill="y")
        right = tk.Frame(self, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        self.top = tk.Frame(right, bg="white", height=66)
        self.top.pack(fill="x")
        self.top.pack_propagate(False)
        self.title = label(self.top, "", 18, True)
        self.title.pack(side="left", padx=28)
        self.ubox = tk.Frame(self.top, bg="white")
        self.ubox.pack(side="right", padx=24)
        self.av = tk.Label(self.ubox, bg="white")
        self.av.pack(side="right", padx=(10, 0))
        t = tk.Frame(self.ubox, bg="white")
        t.pack(side="right")
        self.l_name = label(t, "", 10, True)
        self.l_name.pack(anchor="e")
        label(t, tgl_id(dt.date.today()), 9, fg=MUTED).pack(anchor="e")
        GradCanvas(right, P1, P2, "h", height=3).pack(fill="x")
        self.content = tk.Frame(right, bg=BG)
        self.content.pack(fill="both", expand=True, padx=26, pady=18)
        self.refresh_user()
        self.navigate("dash")

    def refresh_user(self):
        put_image(self.av, avatar_for(self.app.user, 42))
        self.l_name.config(text=self.app.user["fullname"])
        self.side.paint()

    def navigate(self, key, **kw):
        self.app.scroll_target = None
        for w in self.content.winfo_children():
            w.destroy()
        page_class(key, self.admin)(self.content, self.app, **kw).pack(fill="both", expand=True)
        self.title.config(text=next(t for k, t, _ in self.menu if k == key))
        self.side.active = key
        self.side.paint()


class AuthPage(tk.Frame):
    def __init__(self, app, mode):
        super().__init__(app, bg="white")
        self.app, self.mode = app, mode

        def ov(c, w, h):
            c.create_oval(w / 2 - 130, 52, w / 2 - 90, 92, fill="white", outline="")
            c.create_text(w / 2 - 110, 72, text="✚", fill=BAD, font=(FONT, 18, "bold"))
            c.create_text(w / 2 - 78, 72, anchor="w", text="MediCare Clinic", fill="white",
                          font=(FONT, 22, "bold"))
            c.create_text(w / 2, 150, text="Pelayanan Kesehatan\nModern, Nyaman & Terpercaya",
                          fill="white", font=(FONT, 17, "bold"), justify="center")
            c.create_text(w / 2, h - 36, text="IGD 24 Jam  •  Laboratorium  •  Farmasi  •  Check Up",
                          fill="#D9F3F6", font=(FONT, 10))

        BannerCanvas(self, bx=.5, overlay=ov, width=540).pack(side="left", fill="y")
        right = tk.Frame(self, bg="white")
        right.pack(side="left", fill="both", expand=True)
        self.box = tk.Frame(right, bg="white")
        self.box.place(relx=.5, rely=.5, anchor="center")
        if mode == "login":
            self.login_ui()
        else:
            self.register_ui()

    def login_ui(self):
        b = self.box
        label(b, "Selamat Datang 👋", 24, True).pack(anchor="w")
        label(b, "Masuk untuk melanjutkan ke sistem klinik", 11, fg=MUTED).pack(anchor="w", pady=(2, 22))
        self.u = Field(b, "Username", width=38)
        self.u.pack(fill="x", pady=6)
        self.p = Field(b, "Password", show="•", width=38)
        self.p.pack(fill="x", pady=6)
        GButton(b, "Masuk", self.do_login, w=380, h=46, size=12).pack(pady=(18, 10))
        l = label(b, "Belum punya akun?  Daftar sekarang", 10, True, P2, cursor="hand2")
        l.pack()
        l.bind("<Button-1>", lambda e: self.app.show_auth("register"))
        label(b, "Demo:  admin / admin123   •   pasien / pasien123", 9, fg=MUTED).pack(pady=(24, 0))
        self.p.e.bind("<Return>", lambda e: self.do_login())
        self.u.e.bind("<Return>", lambda e: self.do_login())
        self.u.e.focus_set()

    def do_login(self):
        r = self.app.db.one("SELECT * FROM users WHERE username=? AND password=?",
                            (self.u.get(), hash_pw(self.p.get())))
        if not r:
            return messagebox.showerror("Login gagal", "Username atau password salah.")
        self.app.login(r)

    def register_ui(self):
        b = self.box
        label(b, "Buat Akun Baru", 24, True).pack(anchor="w")
        label(b, "Daftar sebagai pasien MediCare Clinic", 11, fg=MUTED).pack(anchor="w", pady=(2, 16))
        g = tk.Frame(b, bg="white")
        g.pack(fill="x")
        names = [("Nama Lengkap", ""), ("Username", ""), ("Email", ""), ("No. Telepon", ""),
                 ("Password", "•"), ("Konfirmasi Password", "•")]
        self.f = []
        for i, (n, s) in enumerate(names):
            f = Field(g, n, show=s, width=22)
            f.grid(row=i // 2, column=i % 2, padx=6, pady=6, sticky="ew")
            self.f.append(f)
        GButton(b, "Daftar", self.do_register, w=380, h=46, size=12).pack(pady=(16, 10))
        l = label(b, "Sudah punya akun?  Masuk", 10, True, P2, cursor="hand2")
        l.pack()
        l.bind("<Button-1>", lambda e: self.app.show_auth("login"))

    def do_register(self):
        n, u, m, t, p, c = [f.get() for f in self.f]
        if not all((n, u, m, t, p, c)):
            return messagebox.showwarning("Perhatian", "Semua kolom wajib diisi.")
        if not re.fullmatch(r"[A-Za-z0-9_]{4,20}", u):
            return messagebox.showwarning("Perhatian", "Username 4-20 karakter (huruf/angka/_).")
        if "@" not in m:
            return messagebox.showwarning("Perhatian", "Format email tidak valid.")
        if len(p) < 6:
            return messagebox.showwarning("Perhatian", "Password minimal 6 karakter.")
        if p != c:
            return messagebox.showwarning("Perhatian", "Konfirmasi password tidak sama.")
        if self.app.db.one("SELECT id FROM users WHERE username=?", (u,)):
            return messagebox.showwarning("Perhatian", "Username sudah dipakai.")
        self.app.db.x("INSERT INTO users(username,password,fullname,email,phone,role,created) "
                      "VALUES(?,?,?,?,?,'user',?)", (u, hash_pw(p), n, m, t, now()))
        messagebox.showinfo("Berhasil", "Akun berhasil dibuat. Silakan login.")
        self.app.show_auth("login")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MediCare Clinic — Sistem Informasi Klinik")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1280, sw - 40), min(780, sh - 80)
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{max((sh - h) // 2 - 20, 0)}")
        self.minsize(1100, 680)
        self.configure(bg=BG)
        setup_style(self)
        self.db = Database(os.path.join(BASE, "klinik.db"))
        self.user, self.current, self.shell, self.scroll_target = None, None, None, None
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(ev, self._wheel)
        self.show_auth("login")

    def _wheel(self, e):
        t = self.scroll_target
        if t is None:
            return
        try:
            if t.winfo_exists():
                up = e.num == 4 or (e.num != 5 and e.delta > 0)
                t.canvas.yview_scroll(-2 if up else 2, "units")
        except tk.TclError:
            pass

    def _swap(self, frame):
        if self.current:
            self.current.destroy()
        self.current = frame
        frame.pack(fill="both", expand=True)

    def show_auth(self, mode):
        self.shell = None
        self.scroll_target = None
        self._swap(AuthPage(self, mode))

    def login(self, row):
        self.user = dict(row)
        self.shell = Shell(self)
        self._swap(self.shell)

    def refresh_user(self):
        self.user = dict(self.db.one("SELECT * FROM users WHERE id=?", (self.user["id"],)))

    def logout(self):
        if messagebox.askyesno("Logout", "Yakin ingin keluar dari sistem?"):
            self.user = None
            self.show_auth("login")


if __name__ == "__main__":
    App().mainloop()