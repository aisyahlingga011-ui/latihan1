import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
import itertools
import csv
import glob
import os
from collections import Counter
import datetime
from tkinter import filedialog

try:
    import customtkinter as ctk
except ImportError:
    raise SystemExit("Pasang dulu pustaka tampilannya:  pip install customtkinter")

SKOR_MAKS = 5
JUMLAH_CADANGAN = 5
RI = {1: 0, 2: 0, 3: .58, 4: .90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}

NAMA = {"umr": "UMR", "pendapatan": "Pendapatan", "pekerjaan": "Pekerjaan",
        "status": "Status Perkawinan", "rumah": "Kondisi Rumah",
        "pendidikan": "Pendidikan", "disabilitas": "Disabilitas",
        "aset": "Aset", "tanggungan": "Tanggungan"}
KRIT = list(NAMA)

LEVEL = {"umr": 3, "pendapatan": 3, "rumah": 3, "tanggungan": 3,
         "pekerjaan": 2, "disabilitas": 2, "aset": 2,
         "status": 1, "pendidikan": 1}

UMR = 3500000
SKOR = {
    "pekerjaan": {"Tidak Bekerja": 5, "Buruh Harian/Serabutan": 4,
                  "Petani/Nelayan Kecil": 3, "Wiraswasta Kecil": 2, "Karyawan/PNS": 1},
    "status": {"Cerai Mati": 5, "Cerai Hidup": 4, "Kawin": 3, "Belum Kawin": 2},
    "rumah": {"Tidak Layak": 5, "Menumpang/Sewa": 4, "Semi Permanen": 3, "Permanen": 1},
    "pendidikan": {"Tidak Sekolah": 5, "SD": 4, "SMP": 3, "SMA": 2, "Perguruan Tinggi": 1},
    "disabilitas": {"Ya": 5, "Tidak": 1},
    "aset": {"Tidak Punya": 5, "Sedikit": 3, "Banyak": 1},
}
LABEL = {k: NAMA[k] for k in SKOR}

RENTANG = [("Di bawah 500.000", 0, 250000),
           ("500.000 - 1.000.000", 500000, 750000),
           ("1.000.000 - 2.000.000", 1000000, 1500000),
           ("2.000.000 - 3.000.000", 2000000, 2500000),
           ("3.000.000 - 5.000.000", 3000000, 4000000),
           ("Di atas 5.000.000", 5000000, 6000000)]
NILAI_TENGAH = {lab: mid for lab, _, mid in RENTANG}

# ---------- Tema: satu warna aksen, sisanya netral ----------
BG = "#F7F8FA"
PUTIH = "#FFFFFF"
INK = "#1F2937"
ABU = "#6B7280"
GARIS = "#E5E7EB"
AKSEN = "#2563EB"
AKSEN_GELAP = "#1D4ED8"
AKSEN_MUDA = "#EFF4FF"
MERAH = "#DC2626"
MERAH_MUDA = "#FEF2F2"

FONT = "Segoe UI"
F_ISI = (FONT, 11)
F_TEBAL = (FONT, 11, "bold")
F_KECIL = (FONT, 10)
F_JUDUL = (FONT, 22, "bold")


def label_pendapatan(p):
    return [lab for lab, bawah, _ in RENTANG if p >= bawah][-1]


def skor_umr(p):
    r = p / UMR
    return 5 if r < .5 else 4 if r < .75 else 3 if r < 1 else 2 if r < 1.5 else 1


def skor_kapita(p, t):
    k = p / (t + 1)
    return 5 if k < 500000 else 4 if k < 1000000 else 3 if k < 1500000 else 2 if k < 2500000 else 1


def skor_tanggungan(t):
    return 5 if t >= 5 else t if t >= 2 else 1


def campur(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


HINT = "Klik salah satu baris untuk melihat alasan penilaiannya."


def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


# ---------- AHP ----------
def ahp_hitung(pair):
    n = len(KRIT)
    A = [[1.0] * n for _ in range(n)]
    for (a, b), val in pair.items():
        i, j = KRIT.index(a), KRIT.index(b)
        A[i][j] = val
        A[j][i] = 1 / val
    w = [1 / n] * n
    for _ in range(200):
        v = [sum(A[i][j] * w[j] for j in range(n)) for i in range(n)]
        s = sum(v)
        w = [x / s for x in v]
    Aw = [sum(A[i][j] * w[j] for j in range(n)) for i in range(n)]
    lam = sum(Aw[i] / w[i] for i in range(n)) / n
    ci = (lam - n) / (n - 1)
    cr = ci / RI[n]
    return dict(zip(KRIT, w)), lam, ci, max(cr, 0.0)


def pair_dari_level(lv):
    hasil = {}
    for a, b in itertools.combinations(KRIT, 2):
        d = lv[a] - lv[b]
        hasil[(a, b)] = 1.0 if d == 0 else (2.0 ** d if d > 0 else 1 / 2.0 ** (-d))
    return hasil


def pair_bawaan():
    return pair_dari_level(LEVEL)


def fmt_nilai(x):
    return str(int(round(x))) if x >= 1 else "1/" + str(int(round(1 / x)))


def parse_nilai(s):
    if "/" in s:
        n, d = s.split("/")
        return int(n) / int(d)
    return float(s)


# ---------- Database ----------
db = sqlite3.connect("bansos.db")
db.execute("""CREATE TABLE IF NOT EXISTS warga(
    id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, pendapatan REAL,
    pekerjaan TEXT, status TEXT, rumah TEXT, pendidikan TEXT,
    disabilitas TEXT, aset TEXT, tanggungan INTEGER)""")
db.execute("CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, password TEXT)")
db.execute("CREATE TABLE IF NOT EXISTS ahp(a TEXT, b TEXT, nilai REAL, PRIMARY KEY(a, b))")
db.execute("""CREATE TABLE IF NOT EXISTS penerima(
    id INTEGER PRIMARY KEY AUTOINCREMENT, warga_id INTEGER, nama TEXT,
    nilai REAL, periode TEXT, status TEXT)""")
db.execute("CREATE TABLE IF NOT EXISTS level(k TEXT PRIMARY KEY, v INTEGER)")
if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
    db.execute("INSERT INTO users VALUES(?,?)", ("admin", hash_pw("admin123")))
    db.commit()

SQL_WARGA = ("SELECT id, nama, pendapatan, pekerjaan, status, rumah, pendidikan, disabilitas, "
             "aset, tanggungan FROM warga")

BOBOT = {}
AHP = {"lam": 0.0, "ci": 0.0, "cr": 0.0}


def muat_bobot():
    pair = pair_bawaan()
    for a, b, n in db.execute("SELECT a, b, nilai FROM ahp"):
        if (a, b) in pair:
            pair[(a, b)] = n
    w, lam, ci, cr = ahp_hitung(pair)
    BOBOT.update(w)
    AHP.update(lam=lam, ci=ci, cr=cr)
    return pair


muat_bobot()


def hitung_desil(nilai):
    """Desil 1 = paling membutuhkan. Nilai AHP (0,2 - 1,0) dibagi 10 tingkat sama lebar."""
    return max(1, min(10, int((1 - nilai) / 0.08) + 1))


def cek_janggal(pend, pek, rm, ast, kembar, st, tg):
    c = []
    if pend <= 750000 and ast == "Banyak":
        c.append("pendapatan rendah tetapi aset banyak")
    if pend >= 4000000 and pek == "Tidak Bekerja":
        c.append("tidak bekerja tetapi pendapatan tinggi")
    if pek == "Karyawan/PNS" and pend <= 750000:
        c.append("karyawan/PNS dengan pendapatan sangat rendah")
    if pend >= 4000000 and rm == "Tidak Layak":
        c.append("pendapatan tinggi tetapi rumah tidak layak")
    if st == "Belum Kawin" and tg >= 4:
        c.append("belum kawin tetapi tanggungan banyak")
    if kembar > 1:
        c.append("nama kembar")
    return "; ".join(c)


def alasan(m):
    pek, st, rm, pdd, dis, ast = m["raw"]
    teks = {"umr": "pendapatan jauh di bawah UMR", "pendapatan": "pendapatan per orang rendah",
            "pekerjaan": pek.lower(), "status": st.lower(), "rumah": "rumah " + rm.lower(),
            "pendidikan": "pendidikan " + pdd.lower(), "disabilitas": "penyandang disabilitas",
            "aset": "tidak punya aset", "tanggungan": f"{m['tg']} tanggungan"}
    kuat = sorted((k for k in KRIT if m[k] >= 4), key=lambda k: BOBOT[k] * m[k], reverse=True)
    if not kuat:
        return "Kondisi relatif mampu"
    t = ", ".join(teks[k] for k in kuat[:3])
    return t[0].upper() + t[1:]


def hitung_ahp(rows):
    mat = []
    kembar = Counter(r[1].strip().lower() for r in rows)
    for id_, nama, pend, pek, st, rm, pdd, dis, ast, tg in rows:
        mat.append({
            "id": id_, "nama": nama, "pend": pend, "tg": tg,
            "raw": (pek, st, rm, pdd, dis, ast),
            "catatan": cek_janggal(pend, pek, rm, ast, kembar[nama.strip().lower()], st, tg),
            "umr": skor_umr(pend), "pendapatan": skor_kapita(pend, tg),
            "pekerjaan": SKOR["pekerjaan"][pek], "status": SKOR["status"][st],
            "rumah": SKOR["rumah"][rm], "pendidikan": SKOR["pendidikan"][pdd],
            "disabilitas": SKOR["disabilitas"][dis], "aset": SKOR["aset"][ast],
            "tanggungan": skor_tanggungan(tg)})
    for m in mat:
        m["nilai"] = sum(BOBOT[k] * m[k] / SKOR_MAKS for k in KRIT)
        m["alasan"] = alasan(m)
        m["desil"] = hitung_desil(m["nilai"])
    return sorted(mat, key=lambda m: m["nilai"], reverse=True)


# ======================================================================
#  TAMPILAN (CustomTkinter): sidebar + kartu + badge ala dashboard web
# ======================================================================
ABU_BG = "#F1F5F9"
HEADER = "#F8FAFC"
HIJAU_BG, HIJAU_TXT = "#DCFCE7", "#166534"
KUNING_BG, KUNING_TXT = "#FEF3C7", "#92400E"

ctk.set_appearance_mode("light")
root = ctk.CTk()
root.title("SPK Bansos")
root.geometry("1320x820")
root.minsize(1120, 720)
root.configure(fg_color=BG)


def fn(size=13, bold=False):
    return ctk.CTkFont(family=FONT, size=size, weight="bold" if bold else "normal")


def teks(parent, t, size=13, bold=False, fg=INK, **kw):
    return ctk.CTkLabel(parent, text=t, text_color=fg, font=fn(size, bold), **kw)


def kartu(parent, **kw):
    return ctk.CTkFrame(parent, fg_color=PUTIH, corner_radius=16, border_width=1,
                        border_color=GARIS, **kw)


def btn(parent, t, cmd, gaya="utama", **kw):
    w = {"utama": (AKSEN, AKSEN_GELAP, "white", 0), "biasa": (PUTIH, ABU_BG, INK, 1),
         "bahaya": (PUTIH, MERAH_MUDA, MERAH, 1)}[gaya]
    kw.setdefault("height", 40)
    return ctk.CTkButton(parent, text=t, command=cmd, fg_color=w[0], hover_color=w[1],
                         text_color=w[2], border_width=w[3], border_color=GARIS,
                         corner_radius=10, font=fn(13, True), **kw)


def isian(parent, var=None, ph="", **kw):
    return ctk.CTkEntry(parent, textvariable=var, placeholder_text=ph, height=42,
                        corner_radius=10, border_color=GARIS, fg_color=PUTIH,
                        text_color=INK, font=fn(13), **kw)


def pilihan(parent, var, values, **kw):
    return ctk.CTkComboBox(parent, variable=var, values=values, state="readonly", height=42,
                           corner_radius=10, border_color=GARIS, fg_color=PUTIH,
                           button_color=GARIS, button_hover_color=ABU, text_color=INK,
                           dropdown_fg_color=PUTIH, dropdown_text_color=INK,
                           dropdown_hover_color=AKSEN_MUDA, font=fn(13),
                           dropdown_font=fn(13), **kw)


def badge(t):
    return {"Layak": (HIJAU_BG, HIJAU_TXT), "Cadangan": (KUNING_BG, KUNING_TXT),
            "Sudah disalurkan": (HIJAU_BG, HIJAU_TXT),
            "Belum disalurkan": (KUNING_BG, KUNING_TXT)}.get(t, (ABU_BG, ABU))


class Tabel(ctk.CTkFrame):
    """Tabel gaya web: header abu, baris bisa diklik, sel bisa berupa teks/badge/bar."""

    def __init__(self, parent, kolom, bobot, rata, on_pilih=None):
        super().__init__(parent, fg_color=PUTIH, corner_radius=16, border_width=1,
                         border_color=GARIS)
        self.bobot, self.rata, self.on_pilih = bobot, rata, on_pilih
        self.terpilih, self.baris = None, {}
        kepala = ctk.CTkFrame(self, fg_color=HEADER, corner_radius=12)
        kepala.pack(fill="x", padx=(12, 28), pady=(12, 4))
        self._grid(kepala)
        for i, k in enumerate(kolom):
            ctk.CTkLabel(kepala, text=k, text_color=ABU, font=fn(12, True), anchor=rata[i]).grid(
                row=0, column=i, sticky="ew", padx=14, pady=10)
        self.badan = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        self.badan.pack(fill="both", expand=True, padx=6, pady=(0, 8))

    def _grid(self, f):
        for i, w in enumerate(self.bobot):
            f.grid_columnconfigure(i, weight=w, uniform="k")

    def _sel(self, row, i, c, redup):
        fg = ABU if redup else INK
        if isinstance(c, tuple) and c[0] == "badge":
            w = ctk.CTkLabel(row, text=f"  {c[1]}  ", fg_color=c[2], text_color=c[3],
                             corner_radius=12, height=26, font=fn(12, True))
            w.grid(row=0, column=i, sticky="w", padx=14)
            return [w]
        if isinstance(c, tuple) and c[0] == "bar":
            f = ctk.CTkFrame(row, fg_color="transparent")
            bar = ctk.CTkProgressBar(f, width=70, height=8, progress_color=AKSEN, fg_color=GARIS)
            bar.set(min(max(c[1], 0), 1))
            bar.pack(side="left")
            t = ctk.CTkLabel(f, text=f"{c[1]:.3f}", text_color=fg, font=fn(13))
            t.pack(side="left", padx=8)
            f.grid(row=0, column=i, sticky="w", padx=14, pady=14)
            return [f, bar, t]
        w = ctk.CTkLabel(row, text=str(c), text_color=fg, font=fn(13), anchor=self.rata[i])
        w.grid(row=0, column=i, sticky="ew", padx=14, pady=14)
        return [w]

    def isi(self, baris, kosong=""):
        for w in self.badan.winfo_children():
            w.destroy()
        self.baris = {}
        if not baris:
            self.terpilih = None
            ctk.CTkLabel(self.badan, text=kosong, text_color=ABU, font=fn(14),
                         justify="center").pack(pady=70)
            return
        for iid, sel, redup in baris:
            row = ctk.CTkFrame(self.badan, fg_color=PUTIH, corner_radius=10)
            row.pack(fill="x", pady=1)
            self._grid(row)
            anak = [row]
            for i, c in enumerate(sel):
                anak += self._sel(row, i, c, redup)
            for w in anak:
                w.bind("<Button-1>", lambda e, k=iid: self.pilih(k))
            self.baris[iid] = row
        if self.terpilih in self.baris:
            self.baris[self.terpilih].configure(fg_color=AKSEN_MUDA)
        else:
            self.terpilih = None

    def pilih(self, iid):
        if self.terpilih in self.baris:
            self.baris[self.terpilih].configure(fg_color=PUTIH)
        self.terpilih = iid
        self.baris[iid].configure(fg_color=AKSEN_MUDA)
        if self.on_pilih:
            self.on_pilih(iid)


def loading(t, selesai, ms=1300):
    ov = ctk.CTkFrame(root, fg_color=PUTIH, corner_radius=0)
    ov.place(relx=0, rely=0, relwidth=1, relheight=1)
    ov.lift()
    box = ctk.CTkFrame(ov, fg_color="transparent")
    box.place(relx=.5, rely=.5, anchor="center")
    cv = tk.Canvas(box, width=70, height=70, bg=PUTIH, highlightthickness=0)
    cv.pack()
    cv.create_oval(8, 8, 62, 62, outline=GARIS, width=5)
    arc = cv.create_arc(8, 8, 62, 62, start=90, extent=110, style="arc", outline=AKSEN, width=5)
    lbl = teks(box, t, 14, fg=ABU, width=260)
    lbl.pack(pady=(16, 0))

    def putar(n=0):
        if not ov.winfo_exists():
            return
        cv.itemconfigure(arc, start=90 - n * 10, extent=70 + 50 * abs(((n % 36) - 18) / 18))
        lbl.configure(text=t + "." * (n // 12 % 4))
        if n * 16 >= ms:
            ov.destroy()
            selesai()
            return
        ov.after(16, lambda: putar(n + 1))
    putar()


# ---------- Grafik (digambar manual di Canvas, tanpa pustaka tambahan) ----------
WARNA_G = ("#22C55E", "#F59E0B", "#CBD5E1")


def _kosong(cv, w, h):
    cv.create_text(w / 2, h / 2, text="Belum ada data", fill=ABU, font=(FONT, 12))


def gambar_donut(cv, items):
    cv.delete("all")
    w, h = cv.winfo_width(), cv.winfo_height()
    if w < 80:
        return
    total = sum(v for _, v, _ in items)
    r = min(h / 2 - 16, w * .28)
    cx, cy = r + 28, h / 2
    box = (cx - r, cy - r, cx + r, cy + r)
    if total == 0:
        cv.create_arc(*box, start=0, extent=359.9, style="arc", outline=GARIS, width=24)
    else:
        a = 90
        for _, v, col in items:
            if v:
                ext = max(-359.9, -360 * v / total)
                cv.create_arc(*box, start=a, extent=ext, style="arc", outline=col, width=24)
                a += ext
    cv.create_text(cx, cy - 8, text=str(total), font=(FONT, 26, "bold"), fill=INK)
    cv.create_text(cx, cy + 18, text="calon", font=(FONT, 11), fill=ABU)
    x0 = cx + r + 44
    for i, (lab, v, col) in enumerate(items):
        y = cy - 36 + i * 36
        cv.create_oval(x0, y - 6, x0 + 12, y + 6, fill=col, outline="")
        cv.create_text(x0 + 22, y, text=f"{lab}   {v}", anchor="w", fill=INK, font=(FONT, 12))


def gambar_batang(cv, items, warna):
    cv.delete("all")
    w, h = cv.winfo_width(), cv.winfo_height()
    if w < 80:
        return
    mx = max((v for _, v in items), default=0)
    if mx == 0:
        return _kosong(cv, w, h)
    n, bawah, atas = len(items), h - 30, 26
    lebar = (w - 20) / n
    for i, (lab, v) in enumerate(items):
        x0, x1 = 10 + i * lebar + lebar * .2, 10 + (i + 1) * lebar - lebar * .2
        y = bawah - (bawah - atas) * v / mx
        cv.create_rectangle(x0, y, x1, bawah, fill=warna, outline="")
        cv.create_text((x0 + x1) / 2, y - 10, text=str(v), fill=INK, font=(FONT, 11, "bold"))
        cv.create_text((x0 + x1) / 2, bawah + 15, text=lab, fill=ABU, font=(FONT, 9))


def gambar_hbatang(cv, items, fmt, warna):
    cv.delete("all")
    w, h = cv.winfo_width(), cv.winfo_height()
    if w < 80:
        return
    mx = max((v for _, v in items), default=0)
    if mx == 0:
        return _kosong(cv, w, h)
    rh, x0, x1 = min(30, (h - 8) / len(items)), 150, w - 60
    for i, (lab, v) in enumerate(items):
        y, ujung = 4 + i * rh, 150 + (x1 - x0) * v / mx
        cv.create_text(x0 - 10, y + rh / 2, text=lab if len(lab) <= 20 else lab[:19] + "…",
                       anchor="e", fill=INK, font=(FONT, 10))
        cv.create_rectangle(x0, y + rh * .22, max(ujung, x0 + 2), y + rh * .78, fill=warna, outline="")
        cv.create_text(ujung + 8, y + rh / 2, text=fmt(v), anchor="w", fill=ABU, font=(FONT, 10))


# ---------- Impor CSV & backup ----------
def impor_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        baris = f.read().splitlines()
    if not baris:
        return 0, []
    delim = ";" if baris[0].count(";") > baris[0].count(",") else ","
    rd = csv.DictReader(baris, delimiter=delim)
    rd.fieldnames = [x.strip().lower() for x in (rd.fieldnames or [])]
    kanon = {k: {x.lower(): x for x in SKOR[k]} for k in SKOR}
    ok, gagal = 0, []
    for no, r in enumerate(rd, start=2):
        try:
            nama = (r.get("nama") or "").strip()
            tg = int((r.get("tanggungan") or "").strip())
            p = (r.get("pendapatan") or "").strip()
            if p in NILAI_TENGAH:
                pend = NILAI_TENGAH[p]
            else:
                angka = float(p.replace("Rp", "").replace(".", "").replace(",", "").strip())
                pend = NILAI_TENGAH[label_pendapatan(angka)]
            d = {k: kanon[k][(r.get(k) or "").strip().lower()] for k in SKOR}
            if not nama or tg < 0:
                raise ValueError
            db.execute("INSERT INTO warga(nama, pendapatan, pekerjaan, status, rumah, pendidikan, "
                       "disabilitas, aset, tanggungan) VALUES(?,?,?,?,?,?,?,?,?)",
                       (nama, pend, d["pekerjaan"], d["status"], d["rumah"], d["pendidikan"],
                        d["disabilitas"], d["aset"], tg))
            ok += 1
        except (ValueError, KeyError):
            gagal.append(no)
    db.commit()
    return ok, gagal


def cadangkan():
    try:
        os.makedirs("backup", exist_ok=True)
        dst = sqlite3.connect(datetime.datetime.now().strftime("backup/bansos_%Y%m%d_%H%M%S.db"))
        db.backup(dst)
        dst.close()
        for lama in sorted(glob.glob("backup/bansos_*.db"))[:-7]:
            os.remove(lama)
    except Exception:
        pass


def keluar():
    cadangkan()
    root.destroy()


# ---------- Login ----------
def tampil_login():
    frame = ctk.CTkFrame(root, fg_color=PUTIH, corner_radius=0)
    frame.pack(fill="both", expand=True)

    kiri = ctk.CTkFrame(frame, fg_color=AKSEN, corner_radius=0)
    kiri.place(relx=0, rely=0, relwidth=.46, relheight=1)
    ctk.CTkFrame(kiri, width=460, height=460, corner_radius=230, fg_color="#3B7BF0").place(
        relx=1, rely=1, anchor="center")
    ctk.CTkFrame(kiri, width=320, height=320, corner_radius=160, fg_color="#1D4ED8").place(
        relx=0, rely=0, anchor="center")
    isi = ctk.CTkFrame(kiri, fg_color="transparent")
    isi.place(relx=.5, rely=.5, anchor="center")
    teks(isi, "SPK Bansos", 38, True, fg="white").pack(anchor="w")
    teks(isi, "Sistem pendukung keputusan penerima\nbantuan sosial dengan metode AHP.", 15,
         fg="#DBEAFE", justify="left").pack(anchor="w", pady=(10, 34))
    for t in ("Perankingan otomatis", "Alasan jelas untuk tiap keputusan",
              "Pencatatan penyaluran & laporan"):
        r = ctk.CTkFrame(isi, fg_color="transparent")
        r.pack(anchor="w", pady=6)
        ctk.CTkLabel(r, text="✓", width=26, height=26, corner_radius=13, fg_color="#3B7BF0",
                     text_color="white", font=fn(12, True)).pack(side="left")
        teks(r, t, 13, fg="white").pack(side="left", padx=12)

    kanan = ctk.CTkFrame(frame, fg_color=PUTIH, corner_radius=0)
    kanan.place(relx=.46, rely=0, relwidth=.54, relheight=1)
    form = ctk.CTkFrame(kanan, fg_color="transparent")
    form.place(relx=.5, rely=.5, anchor="center")
    teks(form, "Selamat datang", 30, True).pack(anchor="w")
    teks(form, "Masuk untuk mengelola data penerima bansos", 13, fg=ABU).pack(
        anchor="w", pady=(4, 34))
    teks(form, "Username", 12, fg=ABU).pack(anchor="w")
    u = isian(form, ph="Masukkan username", width=380)
    u.pack(pady=(6, 18))
    teks(form, "Password", 12, fg=ABU).pack(anchor="w")
    p = isian(form, ph="Masukkan password", width=380, show="•")
    p.pack(pady=(6, 10))
    cb = ctk.CTkCheckBox(form, text="Tampilkan password", font=fn(12), text_color=ABU,
                         fg_color=AKSEN, hover_color=AKSEN_GELAP, border_color=GARIS,
                         checkbox_width=18, checkbox_height=18, corner_radius=5,
                         command=lambda: p.configure(show="" if cb.get() else "•"))
    cb.pack(anchor="w")
    err = teks(form, "", 12, fg=MERAH)
    err.pack(anchor="w", pady=(12, 0))
    for w in (u, p):
        w.bind("<Key>", lambda e: err.configure(text=""))

    def masuk(event=None):
        row = db.execute("SELECT password FROM users WHERE username=?", (u.get(),)).fetchone()
        if row and row[0] == hash_pw(p.get()):
            user = u.get()
            root.unbind("<Return>")

            def lanjut():
                frame.destroy()
                tampil_app(user)
            loading("Memuat dashboard", lanjut)
        else:
            err.configure(text="Username atau password salah.")
            p.delete(0, "end")

    btn(form, "Masuk", masuk, height=46).pack(fill="x", pady=(10, 0))
    root.bind("<Return>", masuk)
    u.focus()


# ---------- Aplikasi ----------
def tampil_app(user):
    app = ctk.CTkFrame(root, fg_color=BG, corner_radius=0)
    app.pack(fill="both", expand=True)
    side = ctk.CTkFrame(app, width=250, fg_color=PUTIH, corner_radius=0)
    side.pack(side="left", fill="y")
    side.pack_propagate(False)
    tk.Frame(app, bg=GARIS, width=1).pack(side="left", fill="y")
    konten = ctk.CTkFrame(app, fg_color=BG, corner_radius=0)
    konten.pack(side="left", fill="both", expand=True)

    halaman, navbtn = {}, {}

    def buka(nama):
        for f in halaman.values():
            f.pack_forget()
        halaman[nama].pack(fill="both", expand=True)
        for n, b in navbtn.items():
            aktif = n == nama
            b.configure(fg_color=AKSEN_MUDA if aktif else "transparent",
                        text_color=AKSEN if aktif else ABU)
        if nama == "Penerima":
            muat_penerima()
        elif nama == "Grafik":
            segar_grafik()

    def logout():
        def lanjut():
            app.destroy()
            tampil_login()
        loading("Keluar dari akun", lanjut, ms=1000)

    teks(side, "SPK Bansos", 20, True).pack(anchor="w", padx=28, pady=(30, 26))
    for n in ("Ranking", "Tambah Data", "Penerima", "Bobot", "Grafik"):
        b = ctk.CTkButton(side, text=n, anchor="w", height=44, corner_radius=10,
                          fg_color="transparent", hover_color=ABU_BG, text_color=ABU,
                          font=fn(14, True), command=lambda n=n: buka(n))
        b.pack(fill="x", padx=16, pady=2)
        navbtn[n] = b
    bawah = ctk.CTkFrame(side, fg_color=ABU_BG, corner_radius=12)
    bawah.pack(side="bottom", fill="x", padx=16, pady=20)
    teks(bawah, "Masuk sebagai", 11, fg=ABU).pack(anchor="w", padx=14, pady=(12, 0))
    teks(bawah, user, 14, True).pack(anchor="w", padx=14)
    btn(bawah, "Logout", logout, "bahaya").pack(fill="x", padx=12, pady=12)

    def buat_halaman(nama, judul, sub):
        p = ctk.CTkFrame(konten, fg_color=BG, corner_radius=0)
        halaman[nama] = p
        isi = ctk.CTkFrame(p, fg_color="transparent")
        isi.pack(fill="both", expand=True, padx=36, pady=28)
        kepala = ctk.CTkFrame(isi, fg_color="transparent")
        kepala.pack(fill="x", pady=(0, 18))
        kt = ctk.CTkFrame(kepala, fg_color="transparent")
        kt.pack(side="left")
        teks(kt, judul, 26, True).pack(anchor="w")
        teks(kt, sub, 13, fg=ABU).pack(anchor="w")
        return isi, kepala

    # ================= RANKING =================
    isi, kepala = buat_halaman("Ranking", "Hasil Perankingan", "Metode Analytic Hierarchy Process (AHP)")
    btn(kepala, "+ Tambah Data", lambda: buka("Tambah Data")).pack(side="right")
    btn(kepala, "Tetapkan Penerima", lambda: tetapkan(), "biasa").pack(side="right", padx=10)

    baris_stat = ctk.CTkFrame(isi, fg_color="transparent")
    baris_stat.pack(fill="x", pady=(0, 16))
    stat, sub, kartu_stat = {}, {}, {}
    hanya_cek = {"on": False}
    for i, (k, t) in enumerate((("total", "Total calon"), ("layak", "Layak menerima"),
                                ("cek", "Perlu dicek"))):
        baris_stat.grid_columnconfigure(i, weight=1, uniform="s")
        c = kartu(baris_stat)
        c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0 if i == 2 else 8))
        teks(c, t, 12, fg=ABU).pack(anchor="w", padx=20, pady=(16, 0))
        stat[k] = teks(c, "0", 28, True, fg=AKSEN if k == "layak" else MERAH if k == "cek" else INK)
        stat[k].pack(anchor="w", padx=20)
        sub[k] = teks(c, "", 12, fg=ABU)
        sub[k].pack(anchor="w", padx=20, pady=(0, 14))
        kartu_stat[k] = c
        if k == "cek":
            for w in (c, *c.winfo_children()):
                w.bind("<Button-1>", lambda e: alih_cek())

    bar = ctk.CTkFrame(isi, fg_color="transparent")
    bar.pack(fill="x", pady=(0, 12))
    cari, kuota, ambang = tk.StringVar(), tk.StringVar(value="5"), tk.StringVar(value="0.50")
    isian(bar, cari, "Cari nama...", width=280).pack(side="left")
    btn(bar, "Ekspor Ranking", lambda: ekspor_ranking(), "biasa", width=130).pack(side="left", padx=10)
    isian(bar, ambang, width=80).pack(side="right")
    teks(bar, "Nilai minimum", 12, fg=ABU).pack(side="right", padx=(16, 8))
    isian(bar, kuota, width=70).pack(side="right")
    teks(bar, "Kuota", 12, fg=ABU).pack(side="right", padx=(0, 8))

    layak_now, detail = {"list": []}, {}
    data_grafik, semua = {"hasil": [], "cnt": {}}, []
    kd = kartu(isi)
    kd.pack(side="bottom", fill="x", pady=(12, 0))
    ki = ctk.CTkFrame(kd, fg_color="transparent")
    ki.pack(side="left", fill="x", expand=True, padx=20, pady=12)
    info = teks(ki, HINT, 13, fg=ABU, wraplength=760, justify="left")
    info.pack(anchor="w")
    peringatan = teks(ki, "", 12, fg=MERAH, wraplength=760, justify="left")
    peringatan.pack(anchor="w")
    btn(kd, "Hapus", lambda: hapus(), "bahaya", width=90).pack(side="right", padx=16)

    def pilih(iid):
        n, a, c, d = detail[iid]
        info.configure(text=f"{n}  —  Desil {d}  ·  {a}", text_color=INK)
        peringatan.configure(text=f"⚠ Periksa: {c}" if c else "")

    tabel = Tabel(isi, ("No", "Nama", "Pendapatan", "Tanggungan", "Nilai AHP", "Desil", "Keputusan"),
                  (1, 4, 3, 2, 3, 2, 2), ("center", "w", "w", "center", "w", "w", "w"), on_pilih=pilih)
    tabel.pack(fill="both", expand=True)

    def alih_cek():
        hanya_cek["on"] = not hanya_cek["on"]
        refresh()

    def baca_ambang():
        try:
            return float(ambang.get().replace(",", "."))
        except ValueError:
            return 0.0

    def hapus():
        if not tabel.terpilih:
            return messagebox.showinfo("Info", "Klik salah satu baris dulu.")
        if messagebox.askyesno("Hapus", "Hapus data yang dipilih?"):
            db.execute("DELETE FROM warga WHERE id=?", (int(tabel.terpilih),))
            db.commit()
            tabel.terpilih = None
            refresh()

    def ekspor_ranking():
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="ranking_bansos.csv",
                                            filetypes=[("CSV (bisa dibuka di Excel)", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            wr = csv.writer(f)
            wr.writerow(["No", "Nama", "Pendapatan", "Tanggungan", "Nilai AHP", "Desil",
                         "Keputusan", "Alasan", "Catatan"])
            wr.writerows(semua)
        messagebox.showinfo("Berhasil", "Ranking berhasil diekspor.")

    def tetapkan():
        daftar = layak_now["list"]
        if not daftar:
            return messagebox.showinfo("Info", "Belum ada yang berstatus layak.")
        periode = datetime.date.today().strftime("%Y-%m")
        sudah = {r[0] for r in db.execute("SELECT warga_id FROM penerima WHERE periode=?", (periode,))}
        baru = [m for m in daftar if m["id"] not in sudah]
        if not baru:
            return messagebox.showinfo("Info", f"Semua yang layak sudah ditetapkan untuk {periode}.")
        pesan = f"Tetapkan {len(baru)} orang sebagai penerima periode {periode}?"
        cek = [m["nama"] for m in baru if m["catatan"]]
        if cek:
            pesan += (f"\n\n⚠ {len(cek)} data perlu dicek: " + ", ".join(cek[:5])
                      + ("..." if len(cek) > 5 else ""))
        if not messagebox.askyesno("Tetapkan Penerima", pesan):
            return
        for m in baru:
            db.execute("INSERT INTO penerima(warga_id, nama, nilai, periode, status) VALUES(?,?,?,?,?)",
                       (m["id"], m["nama"], m["nilai"], periode, "Belum disalurkan"))
        db.commit()
        buka("Penerima")

    def refresh(*_):
        rows = db.execute(SQL_WARGA).fetchall()
        try:
            q = int(kuota.get())
        except ValueError:
            q = 0
        amb, kata = baca_ambang(), cari.get().strip().lower()
        hasil = hitung_ahp(rows) if rows else []
        if not any(m["catatan"] for m in hasil):
            hanya_cek["on"] = False
        layak_now["list"] = []
        detail.clear()
        n_cad = n_cek = 0
        baris = []
        cnt = {"Layak": 0, "Cadangan": 0, "Tidak layak": 0}
        semua.clear()
        for i, m in enumerate(hasil):
            if i + 1 <= q and m["nilai"] >= amb:
                s = "Layak"
                layak_now["list"].append(m)
            elif m["nilai"] >= amb and n_cad < JUMLAH_CADANGAN:
                s = "Cadangan"
                n_cad += 1
            else:
                s = "Tidak layak"
            n_cek += bool(m["catatan"])
            cnt[s] += 1
            semua.append((i + 1, m["nama"], label_pendapatan(m["pend"]), m["tg"],
                          f"{m['nilai']:.4f}", m["desil"], s, m["alasan"], m["catatan"]))
            iid = str(m["id"])
            detail[iid] = (m["nama"], m["alasan"], m["catatan"], m["desil"])
            if (kata in m["nama"].lower() and (not hanya_cek["on"] or m["catatan"])
                    and len(baris) < 200):
                bg, tx = badge(s)
                dbg, dtx = (AKSEN_MUDA, AKSEN) if m["desil"] <= 4 else (ABU_BG, ABU)
                baris.append((iid, (i + 1, ("⚠ " if m["catatan"] else "") + m["nama"],
                                    label_pendapatan(m["pend"]), m["tg"], ("bar", m["nilai"]),
                                    ("badge", f"Desil {m['desil']}", dbg, dtx),
                                    ("badge", s, bg, tx)), s == "Tidak layak"))
        kosong = ("Belum ada data calon penerima.\nKlik  + Tambah Data  untuk mulai." if not rows
                  else "Tidak ada nama yang cocok.")
        tabel.isi(baris, kosong)
        stat["total"].configure(text=str(len(hasil)))
        stat["layak"].configure(text=str(len(layak_now["list"])))
        stat["cek"].configure(text=str(n_cek), text_color=MERAH if n_cek else HIJAU_TXT)
        sub["total"].configure(text="orang terdata" if hasil else "belum ada data")
        sub["layak"].configure(text=f"dari kuota {q} orang")
        if n_cek == 0:
            sub["cek"].configure(text="Semua data tampak wajar ✓", text_color=HIJAU_TXT)
        elif hanya_cek["on"]:
            sub["cek"].configure(text="Hanya ini yang ditampilkan · klik lagi", text_color=MERAH)
        else:
            sub["cek"].configure(text="Klik untuk melihat datanya", text_color=MERAH)
        kartu_stat["cek"].configure(border_color=MERAH if hanya_cek["on"] else GARIS)
        info.configure(text=HINT, text_color=ABU)
        peringatan.configure(text="")
        data_grafik["hasil"], data_grafik["cnt"] = hasil, cnt

    job = {"id": None}

    def tunda(*_):
        if job["id"]:
            root.after_cancel(job["id"])
        job["id"] = root.after(250, refresh)
    for var in (kuota, ambang, cari):
        var.trace_add("write", tunda)

    # ================= TAMBAH DATA =================
    isi, kepala = buat_halaman("Tambah Data", "Tambah Data Warga", "Lengkapi data calon penerima bantuan.")
    btn(kepala, "Impor CSV", lambda: impor(), "biasa").pack(side="right")
    btn(kepala, "Unduh Template", lambda: template(), "biasa").pack(side="right", padx=10)
    form = kartu(isi)
    form.pack(fill="x")
    dalam = ctk.CTkFrame(form, fg_color="transparent")
    dalam.pack(fill="x", padx=24, pady=22)
    for c in (0, 1):
        dalam.grid_columnconfigure(c, weight=1, uniform="f")
    v = {k: tk.StringVar() for k in ("nama", "pendapatan", "tanggungan", *SKOR)}
    daftar_isi = [("Nama", "nama", None), ("Pendapatan / bulan (Rp)", "pendapatan", [r[0] for r in RENTANG]),
                  ("Jumlah tanggungan", "tanggungan", None)]
    daftar_isi += [(LABEL[k], k, list(SKOR[k])) for k in SKOR]
    for i, (t, key, opsi) in enumerate(daftar_isi):
        f = ctk.CTkFrame(dalam, fg_color="transparent")
        f.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0, 16) if i % 2 == 0 else (16, 0), pady=8)
        teks(f, t, 12, fg=ABU).pack(anchor="w", pady=(0, 4))
        (pilihan(f, v[key], opsi) if opsi else isian(f, v[key])).pack(fill="x")
    bawah_f = ctk.CTkFrame(dalam, fg_color="transparent")
    bawah_f.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(18, 0))
    notif = teks(bawah_f, "", 13, True, fg=HIJAU_TXT)
    notif.pack(side="left")

    def simpan_data():
        try:
            nama = v["nama"].get().strip()
            tg = int(v["tanggungan"].get())
            if not nama or not v["pendapatan"].get() or tg < 0 or any(not v[k].get() for k in SKOR):
                raise ValueError
        except ValueError:
            return messagebox.showerror("Error", "Lengkapi semua data dengan benar.")
        db.execute("INSERT INTO warga(nama, pendapatan, pekerjaan, status, rumah, pendidikan, "
                   "disabilitas, aset, tanggungan) VALUES(?,?,?,?,?,?,?,?,?)", (
            nama, NILAI_TENGAH[v["pendapatan"].get()], v["pekerjaan"].get(), v["status"].get(),
            v["rumah"].get(), v["pendidikan"].get(), v["disabilitas"].get(), v["aset"].get(), tg))
        db.commit()
        refresh()
        for x in v.values():
            x.set("")
        notif.configure(text=f"✓ {nama} berhasil disimpan")
        root.after(3000, lambda: notif.configure(text=""))
    btn(bawah_f, "Simpan", simpan_data, width=120).pack(side="right")
    btn(bawah_f, "Kosongkan", lambda: [x.set("") for x in v.values()], "biasa", width=110).pack(
        side="right", padx=10)

    def impor():
        path = filedialog.askopenfilename(filetypes=[("CSV / Excel (simpan sebagai CSV)", "*.csv")])
        if not path:
            return
        try:
            ok, gagal = impor_csv(path)
        except Exception as e:
            return messagebox.showerror("Gagal", f"File tidak bisa dibaca: {e}")
        refresh()
        pesan = f"{ok} data berhasil diimpor."
        if gagal:
            pesan += (f"\n{len(gagal)} baris dilewati. Periksa baris: " + ", ".join(map(str, gagal[:8]))
                      + ("..." if len(gagal) > 8 else ""))
        messagebox.showinfo("Hasil impor", pesan)

    def template():
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="template_data_warga.csv",
                                            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            wr = csv.writer(f)
            wr.writerow(["nama", "pendapatan", "tanggungan", *SKOR])
            wr.writerow(["Contoh Satu", RENTANG[1][0], 3, "Buruh Harian/Serabutan", "Kawin",
                         "Semi Permanen", "SMP", "Tidak", "Sedikit"])
            wr.writerow(["Contoh Dua", 1200000, 5, "Tidak Bekerja", "Cerai Mati",
                         "Tidak Layak", "SD", "Ya", "Tidak Punya"])
        pil = "\n".join(f"• {k}: " + ", ".join(SKOR[k]) for k in SKOR)
        messagebox.showinfo("Template tersimpan",
                            "Isi baris di bawah contoh. Pendapatan boleh berupa rentang atau angka rupiah.\n\n"
                            "Pilihan isian:\n" + pil)

    # ================= PENERIMA =================
    isi, kepala = buat_halaman("Penerima", "Daftar Penerima", "Penerima yang sudah ditetapkan dan status penyalurannya.")
    btn(kepala, "Batalkan Penetapan", lambda: batalkan(), "bahaya").pack(side="right")
    btn(kepala, "Ekspor CSV", lambda: ekspor(), "biasa").pack(side="right", padx=10)
    btn(kepala, "Ganti dengan Cadangan", lambda: ganti(), "biasa").pack(side="right")
    btn(kepala, "Tandai Sudah Disalurkan", lambda: tandai()).pack(side="right", padx=10)
    tabel_p = Tabel(isi, ("Periode", "Nama", "Nilai AHP", "Status"), (2, 5, 2, 3),
                    ("w", "w", "w", "w"))
    tabel_p.pack(fill="both", expand=True)

    def muat_penerima():
        baris = []
        for id_, per, nama, nilai, st in db.execute(
                "SELECT id, periode, nama, nilai, status FROM penerima ORDER BY periode DESC, nilai DESC"):
            bg, tx = badge(st)
            baris.append((str(id_), (per, nama, f"{nilai:.4f}", ("badge", st, bg, tx)), st == "Mundur"))
        tabel_p.isi(baris, "Belum ada penerima yang ditetapkan.\nBuka Ranking lalu klik Tetapkan Penerima.")

    def pilih_p():
        if not tabel_p.terpilih:
            messagebox.showinfo("Info", "Klik salah satu baris dulu.")
        return tabel_p.terpilih

    def tandai():
        if pilih_p():
            db.execute("UPDATE penerima SET status='Sudah disalurkan' WHERE id=? AND status='Belum disalurkan'",
                       (int(tabel_p.terpilih),))
            db.commit()
            muat_penerima()

    def ganti():
        if not pilih_p():
            return
        _, nama, per, st = db.execute("SELECT warga_id, nama, periode, status FROM penerima WHERE id=?",
                                      (int(tabel_p.terpilih),)).fetchone()
        if st != "Belum disalurkan":
            return messagebox.showinfo("Info", "Hanya penerima yang belum menerima yang bisa diganti.")
        dipakai = {r[0] for r in db.execute("SELECT warga_id FROM penerima WHERE periode=?", (per,))}
        amb = baca_ambang()
        calon = [m for m in hitung_ahp(db.execute(SQL_WARGA).fetchall())
                 if m["id"] not in dipakai and m["nilai"] >= amb]
        if not calon:
            return messagebox.showinfo("Info", "Tidak ada cadangan yang memenuhi nilai minimum.")
        c = calon[0]
        if not messagebox.askyesno("Ganti penerima", f"{nama} mundur.\nGanti dengan {c['nama']} "
                                   f"(nilai {c['nilai']:.4f})?"):
            return
        db.execute("UPDATE penerima SET status='Mundur' WHERE id=?", (int(tabel_p.terpilih),))
        db.execute("INSERT INTO penerima(warga_id, nama, nilai, periode, status) VALUES(?,?,?,?,?)",
                   (c["id"], c["nama"], c["nilai"], per, "Belum disalurkan"))
        db.commit()
        muat_penerima()

    def batalkan():
        if pilih_p() and messagebox.askyesno("Batalkan", "Batalkan penetapan yang dipilih?"):
            db.execute("DELETE FROM penerima WHERE id=?", (int(tabel_p.terpilih),))
            db.commit()
            tabel_p.terpilih = None
            muat_penerima()

    def ekspor():
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="daftar_penerima_bansos.csv",
                                            filetypes=[("CSV (bisa dibuka di Excel)", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            wr = csv.writer(f)
            wr.writerow(["No", "Periode", "Nama", "Nilai AHP", "Status"])
            for i, r in enumerate(db.execute(
                    "SELECT periode, nama, nilai, status FROM penerima ORDER BY periode DESC, nilai DESC"), 1):
                wr.writerow([i, r[0], r[1], f"{r[2]:.4f}", r[3]])
        messagebox.showinfo("Berhasil", "Daftar penerima berhasil diekspor.")

    # ================= BOBOT =================
    isi, kepala = buat_halaman("Bobot", "Bobot Kriteria", "Tentukan seberapa penting tiap kriteria. Perhitungan AHP disusun otomatis.")
    btn(kepala, "Simpan", lambda: simpan_bobot()).pack(side="right")
    btn(kepala, "Kembalikan bawaan", lambda: reset_bobot(), "biasa").pack(side="right", padx=10)
    btn_mode = btn(kepala, "Mode lanjutan", lambda: ganti_mode(), "biasa")
    btn_mode.pack(side="right")

    TINGKAT = {"Biasa": 1, "Penting": 2, "Sangat penting": 3}
    NT = {x: k for k, x in TINGKAT.items()}
    tersimpan = dict(db.execute("SELECT k, v FROM level"))
    mode = {"lanjut": False}
    badan = ctk.CTkFrame(isi, fg_color="transparent")
    badan.pack(fill="both", expand=True)
    kanan = kartu(badan, width=340)
    kanan.pack(side="right", fill="y", padx=(16, 0))
    kanan.pack_propagate(False)
    kiri = kartu(badan)
    kiri.pack(side="left", fill="both", expand=True)

    sed = ctk.CTkFrame(kiri, fg_color="transparent")
    sed.pack(fill="both", expand=True, padx=20, pady=16)
    lvars = {}
    for c in (0, 1):
        sed.grid_columnconfigure(c, weight=1, uniform="b")
    for i, k in enumerate(KRIT):
        f = ctk.CTkFrame(sed, fg_color="transparent")
        f.grid(row=i // 2, column=i % 2, sticky="ew", padx=8, pady=9)
        teks(f, NAMA[k], 13, True).pack(anchor="w", pady=(0, 5))
        sg = ctk.CTkSegmentedButton(f, values=list(TINGKAT), command=lambda _: hitung(),
                                    selected_color=AKSEN, selected_hover_color=AKSEN_GELAP,
                                    unselected_color=ABU_BG, unselected_hover_color=GARIS,
                                    text_color=INK, font=fn(12), height=34)
        sg.set(NT[tersimpan.get(k, LEVEL[k])])
        sg.pack(fill="x")
        lvars[k] = sg

    lan = ctk.CTkScrollableFrame(kiri, fg_color="transparent")
    pil = ["1/9", "1/8", "1/7", "1/6", "1/5", "1/4", "1/3", "1/2", "1", "2", "3", "4", "5", "6", "7", "8", "9"]
    awal = muat_bobot()
    cbs = {}
    for c in range(3):
        lan.grid_columnconfigure(c, weight=1)
    for idx, (a, b) in enumerate(itertools.combinations(KRIT, 2)):
        f = ctk.CTkFrame(lan, fg_color="transparent")
        f.grid(row=idx % 12, column=idx // 12, sticky="ew", padx=6, pady=3)
        teks(f, f"{NAMA[a]} vs {NAMA[b]}", 11).pack(side="left")
        cb = ctk.CTkComboBox(f, values=pil, width=78, height=30, state="readonly", corner_radius=8,
                             border_color=GARIS, fg_color=PUTIH, button_color=GARIS, text_color=INK,
                             dropdown_fg_color=PUTIH, dropdown_text_color=INK, font=fn(12),
                             command=lambda _: hitung())
        cb.set(fmt_nilai(awal[(a, b)]))
        cb.pack(side="right")
        cbs[(a, b)] = cb

    teks(kanan, "Hasil bobot", 16, True).pack(anchor="w", padx=20, pady=(18, 8))
    hasil_w = {}
    for k in KRIT:
        f = ctk.CTkFrame(kanan, fg_color="transparent")
        f.pack(fill="x", padx=20, pady=4)
        teks(f, NAMA[k], 12).pack(anchor="w")
        r = ctk.CTkFrame(f, fg_color="transparent")
        r.pack(fill="x")
        brs = ctk.CTkProgressBar(r, height=8, progress_color=AKSEN, fg_color=GARIS)
        brs.pack(side="left", fill="x", expand=True)
        pct = teks(r, "0%", 12, True)
        pct.pack(side="right", padx=(10, 0))
        hasil_w[k] = (brs, pct)
    status = teks(kanan, "", 13, True)
    status.pack(anchor="w", padx=20, pady=(14, 16))

    def ambil():
        if mode["lanjut"]:
            return {k: parse_nilai(c.get()) for k, c in cbs.items()}
        return pair_dari_level({k: TINGKAT[s.get()] for k, s in lvars.items()})

    def hitung():
        w, lam, ci, cr = ahp_hitung(ambil())
        mx = max(w.values())
        for k, (brs, pct) in hasil_w.items():
            brs.set(w[k] / mx)
            pct.configure(text=f"{w[k] * 100:.1f}%")
        ok = cr <= 0.1
        status.configure(text=("Konsisten ✓" if ok else "Tidak konsisten (CR > 0,10)") + f"   CR {cr:.3f}",
                         text_color=HIJAU_TXT if ok else MERAH)
        return cr

    def ganti_mode():
        if mode["lanjut"]:
            lan.pack_forget()
            sed.pack(fill="both", expand=True, padx=20, pady=16)
            btn_mode.configure(text="Mode lanjutan")
        else:
            for k, val in ambil().items():
                cbs[k].set(fmt_nilai(val))
            sed.pack_forget()
            lan.pack(fill="both", expand=True, padx=10, pady=10)
            btn_mode.configure(text="Mode sederhana")
        mode["lanjut"] = not mode["lanjut"]
        hitung()

    def reset_bobot():
        for k in KRIT:
            lvars[k].set(NT[LEVEL[k]])
        for k, val in pair_bawaan().items():
            cbs[k].set(fmt_nilai(val))
        hitung()

    def simpan_bobot():
        if hitung() > 0.1:
            return messagebox.showwarning("Tidak konsisten", "CR lebih dari 0,10. Perbaiki dulu.")
        for (a, b), val in ambil().items():
            db.execute("INSERT OR REPLACE INTO ahp VALUES(?,?,?)", (a, b, val))
        if mode["lanjut"]:
            db.execute("DELETE FROM level")
        else:
            for k, s in lvars.items():
                db.execute("INSERT OR REPLACE INTO level VALUES(?,?)", (k, TINGKAT[s.get()]))
        db.commit()
        muat_bobot()
        refresh()
        buka("Ranking")

    # ================= GRAFIK =================
    isi, kepala = buat_halaman("Grafik", "Grafik & Statistik", "Gambaran umum data calon penerima.")
    gulung = ctk.CTkScrollableFrame(isi, fg_color="transparent")
    gulung.pack(fill="both", expand=True)
    for c in (0, 1):
        gulung.grid_columnconfigure(c, weight=1, uniform="g")
    grafik = []

    def kartu_grafik(r, c, judul, sub, gambar, span=1):
        k = kartu(gulung)
        k.grid(row=r, column=c, columnspan=span, sticky="nsew", pady=(0, 16),
               padx=0 if span == 2 else (0, 8) if c == 0 else (8, 0))
        teks(k, judul, 15, True).pack(anchor="w", padx=20, pady=(16, 0))
        teks(k, sub, 12, fg=ABU).pack(anchor="w", padx=20)
        cv = tk.Canvas(k, height=250, bg=PUTIH, highlightthickness=0)
        cv.pack(fill="x", padx=16, pady=(8, 16))
        cv.bind("<Configure>", lambda e: gambar(cv))
        grafik.append((cv, gambar))

    def g_keputusan(cv):
        c = data_grafik["cnt"]
        gambar_donut(cv, [(k, c.get(k, 0), WARNA_G[i]) for i, k in enumerate(("Layak", "Cadangan", "Tidak layak"))])

    def g_pendapatan(cv):
        hit = Counter(label_pendapatan(m["pend"]) for m in data_grafik["hasil"])
        pendek = ("<500rb", "500rb–1jt", "1–2jt", "2–3jt", "3–5jt", ">5jt")
        gambar_batang(cv, [(pendek[i], hit.get(r[0], 0)) for i, r in enumerate(RENTANG)], AKSEN)

    def g_top(cv):
        gambar_hbatang(cv, [(m["nama"], m["nilai"]) for m in data_grafik["hasil"][:10]],
                       lambda v: f"{v:.3f}", AKSEN)

    def g_pekerjaan(cv):
        hit = Counter(m["raw"][0] for m in data_grafik["hasil"])
        gambar_hbatang(cv, [(k, hit.get(k, 0)) for k in SKOR["pekerjaan"]], str, "#F59E0B")

    kartu_grafik(0, 0, "Keputusan", "Layak, cadangan, dan tidak layak", g_keputusan)
    kartu_grafik(0, 1, "Distribusi pendapatan", "Jumlah calon per rentang pendapatan / bulan", g_pendapatan)
    kartu_grafik(1, 0, "10 nilai AHP tertinggi", "Calon dengan prioritas paling tinggi", g_top)
    def g_desil(cv):
        hit = Counter(m["desil"] for m in data_grafik["hasil"])
        gambar_batang(cv, [(f"Desil {i}", hit.get(i, 0)) for i in range(1, 11)], "#6366F1")

    kartu_grafik(1, 1, "Jenis pekerjaan", "Jumlah calon per jenis pekerjaan", g_pekerjaan)
    kartu_grafik(2, 0, "Sebaran desil", "Estimasi dari hasil 9 kriteria · Desil 1 = paling membutuhkan",
                 g_desil, span=2)

    def segar_grafik():
        for cv, gambar in grafik:
            gambar(cv)

    hitung()
    refresh()
    buka("Ranking")


root.protocol("WM_DELETE_WINDOW", keluar)
tampil_login()
root.mainloop()