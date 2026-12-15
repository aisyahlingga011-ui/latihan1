import os, time, csv, shutil, sqlite3, random, textwrap, hashlib, secrets
import datetime as dt
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageDraw, ImageFont, ImageOps
import customtkinter as ctk
from barcode import Code128
from barcode.writer import ImageWriter

BASE = os.path.dirname(os.path.abspath(__file__))
FOTO = os.path.join(BASE, "foto")
ASET = os.path.join(BASE, "aset")
STRUK = os.path.join(BASE, "struk")
for p in (FOTO, ASET, STRUK):
    os.makedirs(p, exist_ok=True)

db = sqlite3.connect(os.path.join(BASE, "kasir.db"))
db.row_factory = sqlite3.Row
db.executescript("""
CREATE TABLE IF NOT EXISTS produk(id INTEGER PRIMARY KEY, kode TEXT UNIQUE, nama TEXT,
  kategori TEXT, harga INT, modal INT, stok INT, stok_min INT, foto TEXT);
CREATE TABLE IF NOT EXISTS transaksi(id INTEGER PRIMARY KEY, nomor TEXT, waktu TEXT, total INT,
  diskon INT, bayar INT, kembalian INT, metode TEXT, pelanggan TEXT);
CREATE TABLE IF NOT EXISTS detail(id INTEGER PRIMARY KEY, trx_id INT, produk_id INT,
  nama TEXT, harga INT, modal INT, qty INT);
CREATE TABLE IF NOT EXISTS pengeluaran(id INTEGER PRIMARY KEY, tanggal TEXT, keterangan TEXT, jumlah INT);
CREATE TABLE IF NOT EXISTS kasbon(id INTEGER PRIMARY KEY, pelanggan TEXT, jumlah INT, tanggal TEXT, lunas INT DEFAULT 0);
CREATE TABLE IF NOT EXISTS setting(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE COLLATE NOCASE,
  pw TEXT, role TEXT);
""")
try:
    db.execute("ALTER TABLE transaksi ADD COLUMN kasir TEXT"); db.commit()
except sqlite3.OperationalError:
    pass

DEF_DISKON = "50000:5,150000:10,250000:15"


# ---------- helper ----------
def rp(n): return f"{int(n):,}".replace(",", ".")
def num(s): return int("".join(c for c in str(s) if c.isdigit()) or 0)
def today(): return dt.date.today().isoformat()

def bersih_after(win):
    try:
        for a in win.tk.call("after", "info"):
            win.after_cancel(a)
    except Exception:
        pass

def cfg(k, d=""):
    r = db.execute("SELECT v FROM setting WHERE k=?", (k,)).fetchone()
    return r["v"] if r else d

def set_cfg(k, v):
    db.execute("INSERT OR REPLACE INTO setting VALUES(?,?)", (k, v)); db.commit()

def cari_aset(nama):
    for ext in ("png", "jpg", "jpeg"):
        p = os.path.join(ASET, f"{nama}.{ext}")
        if os.path.exists(p): return p
    return None

def font(sz):
    for f in ("cour.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()

def cetak(path):
    try:
        if os.name == "nt": os.startfile(path, "print")
        else: os.system(f'lp "{path}"')
    except Exception as e:
        messagebox.showerror("Cetak gagal", str(e))


# ---------- password ----------
def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${h}"

def cek_pw(pw, simpan):
    salt = simpan.split("$")[0]
    return secrets.compare_digest(hash_pw(pw, salt), simpan)


# ---------- diskon otomatis ----------
def aturan():
    out = []
    for part in cfg("diskon_aturan", DEF_DISKON).split(","):
        if ":" in part:
            a, b = part.split(":", 1); a, b = num(a), num(b)
            if a > 0 and 0 < b <= 100: out.append((a, b))
    return sorted(out)

def diskon_auto(sub):
    persen = 0
    for m, p in aturan():
        if sub >= m: persen = p
    return persen, sub * persen // 100


# ---------- struk ala minimarket ----------
def build_struk(tid):
    t = db.execute("SELECT * FROM transaksi WHERE id=?", (tid,)).fetchone()
    items = db.execute("SELECT nama,harga,qty FROM detail WHERE trx_id=?", (tid,)).fetchall()
    W, LH, PX = 32, 24, 384
    f = font(18)
    im = Image.new("RGB", (PX, 3000), "white"); d = ImageDraw.Draw(im)
    cw = d.textlength("0", font=f); mx = int((PX - W * cw) // 2); y = 10

    logo = cari_aset("logo")
    if logo:
        lg = Image.open(logo).convert("L"); lg.thumbnail((220, 100))
        im.paste(lg, ((PX - lg.width) // 2, y)); y += lg.height + 8

    def tulis(s, pos="l"):
        nonlocal y
        x = mx if pos == "l" else (PX - d.textlength(s, font=f)) / 2
        d.text((x, y), s, fill="black", font=f); y += LH
    def kv(a, b): tulis(a[:W - len(b) - 1].ljust(W - len(b)) + b)

    tulis(cfg("nama", "TOKO JAJANAN").upper(), "c")
    for ln in textwrap.wrap(cfg("alamat"), W): tulis(ln, "c")
    if cfg("telp"): tulis("Telp " + cfg("telp"), "c")
    tulis("-" * W)
    w = dt.datetime.strptime(t["waktu"], "%Y-%m-%d %H:%M:%S")
    tulis(w.strftime("%d/%m/%Y %H:%M"))
    tulis("No: " + t["nomor"])
    tulis("Kasir: " + (t["kasir"] or "-"))
    tulis("-" * W)
    for it in items:
        for ln in textwrap.wrap(it["nama"], W): tulis(ln)
        kv(f"  {it['qty']} x {rp(it['harga'])}", rp(it["qty"] * it["harga"]))
    tulis("-" * W)
    kv("Subtotal", rp(t["total"] + t["diskon"]))
    if t["diskon"]: kv("Diskon", "-" + rp(t["diskon"]))
    kv("TOTAL", rp(t["total"]))
    kv("Bayar (" + t["metode"] + ")", rp(t["bayar"]))
    kv("Kembali", rp(t["kembalian"]))
    if t["metode"] == "Kasbon": tulis("Atas nama: " + (t["pelanggan"] or "-"))
    tulis("-" * W); y += 6

    bc = Code128(t["nomor"], writer=ImageWriter()).render(
        {"write_text": False, "module_height": 12, "module_width": 0.3, "quiet_zone": 1}).convert("L")
    if bc.width > PX - 20:
        r = (PX - 20) / bc.width; bc = bc.resize((PX - 20, int(bc.height * r)))
    im.paste(bc, ((PX - bc.width) // 2, y)); y += bc.height + 4
    tulis(t["nomor"], "c"); y += 6
    for ln in textwrap.wrap(cfg("footer", "Terima kasih, selamat menikmati!"), W): tulis(ln, "c")

    im = im.crop((0, 0, PX, y + 20))
    path = os.path.join(STRUK, f"{t['nomor']}.png"); im.save(path)
    return path


# ---------- tema ----------
ctk.set_appearance_mode("light")
C = dict(bg="#F4F6FA", side="#1E2A44", pri="#2F6FED", ok="#1FA971", bad="#E5484D",
         txt="#1B2437", mut="#6B7690")

def style_tree():
    s = ttk.Style(); s.theme_use("clam")
    s.configure("Treeview", rowheight=30, font=("Segoe UI", 10), background="white",
                fieldbackground="white", borderwidth=0)
    s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#E9EDF5",
                foreground=C["txt"], relief="flat")
    s.map("Treeview", background=[("selected", C["pri"])], foreground=[("selected", "white")])

def tree(parent, cols, h=12):
    fr = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
    t = ttk.Treeview(fr, columns=[c for c, _ in cols], show="headings", height=h)
    sb = ctk.CTkScrollbar(fr, command=t.yview); t.configure(yscrollcommand=sb.set)
    for c, w in cols:
        t.heading(c, text=c.replace("_", " ").title()); t.column(c, width=w)
    sb.pack(side="right", fill="y", padx=2, pady=6)
    t.pack(side="left", fill="both", expand=True, padx=6, pady=6)
    return fr, t

def entries(parent, fields, vs, cols=4, w=170):
    for i, (k, l) in enumerate(fields):
        ctk.CTkLabel(parent, text=l, text_color=C["mut"]).grid(
            row=i // cols * 2, column=i % cols, sticky="w", padx=8, pady=(6, 0))
        ctk.CTkEntry(parent, textvariable=vs[k], width=w).grid(
            row=i // cols * 2 + 1, column=i % cols, padx=8, pady=(0, 4))

def btn(parent, text, cmd, color=None, w=110):
    return ctk.CTkButton(parent, text=text, command=cmd, width=w, height=34,
                         fg_color=color or C["pri"], corner_radius=8)

def card(parent, **kw):
    return ctk.CTkFrame(parent, fg_color="white", corner_radius=14, **kw)

def header(parent, text):
    ctk.CTkLabel(parent, text=text, font=("Segoe UI", 22, "bold"),
                 text_color=C["txt"]).pack(anchor="w", pady=(0, 8))


# ---------- login ----------
class Login(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Masuk - Kasir UMKM"); self.geometry("420x560"); self.resizable(False, False)
        self.configure(fg_color=C["side"]); self.user = None
        self.protocol("WM_DELETE_WINDOW", self.tutup)
        self.setup = db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        box = ctk.CTkFrame(self, fg_color="white", corner_radius=16)
        box.pack(fill="both", expand=True, padx=24, pady=24)
        p = cari_aset("logo")
        if p:
            im = Image.open(p).convert("RGBA"); im.thumbnail((160, 80))
            ph = ctk.CTkImage(light_image=im, size=im.size)
            l = ctk.CTkLabel(box, image=ph, text=""); l.image = ph; l.pack(pady=(20, 0))
        ctk.CTkLabel(box, text=cfg("nama", "Kasir UMKM"), font=("Segoe UI", 22, "bold"),
                     text_color=C["txt"]).pack(pady=(18, 2))
        ctk.CTkLabel(box, text="Buat akun admin pertama" if self.setup else "Silakan masuk",
                     text_color=C["mut"]).pack(pady=(0, 14))
        self.vu, self.vp, self.vp2 = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ctk.CTkEntry(box, textvariable=self.vu, placeholder_text="Username", width=280, height=40).pack(pady=6)
        ctk.CTkEntry(box, textvariable=self.vp, placeholder_text="Password", show="•",
                     width=280, height=40).pack(pady=6)
        if self.setup:
            ctk.CTkEntry(box, textvariable=self.vp2, placeholder_text="Ulangi password", show="•",
                         width=280, height=40).pack(pady=6)
        self.msg = ctk.CTkLabel(box, text="", text_color=C["bad"], wraplength=270); self.msg.pack(pady=4)
        ctk.CTkButton(box, text="BUAT AKUN & MASUK" if self.setup else "MASUK", width=280, height=44,
                      corner_radius=10, font=("Segoe UI", 14, "bold"), command=self.submit).pack(pady=8)
        self.bind("<Return>", lambda e: self.submit())

    def tutup(self):
        bersih_after(self); self.destroy()

    def submit(self):
        u, p = self.vu.get().strip(), self.vp.get()
        if self.setup:
            if len(u) < 3: return self.msg.configure(text="Username minimal 3 karakter.")
            if len(p) < 4: return self.msg.configure(text="Password minimal 4 karakter.")
            if p != self.vp2.get(): return self.msg.configure(text="Password tidak sama.")
            db.execute("INSERT INTO users(username,pw,role) VALUES(?,?,'admin')", (u, hash_pw(p)))
            db.commit(); self.user = {"username": u, "role": "admin"}
        else:
            r = db.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
            if not (r and cek_pw(p, r["pw"])):
                return self.msg.configure(text="Username atau password salah.")
            self.user = {"username": r["username"], "role": r["role"]}
        bersih_after(self); self.destroy()


# ---------- aplikasi ----------
class App(ctk.CTk):
    def __init__(self, user):
        super().__init__()
        self.user = user; self.logout = False
        self.admin = user["role"] == "admin"
        self.title("Kasir UMKM"); self.geometry("1366x768"); self.configure(fg_color=C["bg"])
        self.protocol("WM_DELETE_WINDOW", self.tutup)
        style_tree()
        self.cache = {}; self.cart = {}; self.pid = None; self.foto_path = ""

        side = ctk.CTkFrame(self, width=210, fg_color=C["side"], corner_radius=0)
        side.pack(side="left", fill="y"); side.pack_propagate(False)
        self.lg = ctk.CTkLabel(side, text="", corner_radius=10); self.lg.pack(pady=(20, 4))
        self.lnama = ctk.CTkLabel(side, text="", text_color="white",
                                  font=("Segoe UI", 15, "bold"), wraplength=180)
        self.lnama.pack(pady=(0, 20))
        self.main = ctk.CTkFrame(self, fg_color="transparent")
        self.main.pack(side="left", fill="both", expand=True, padx=16, pady=16)

        menu = [("Kasir", "🛒"), ("Produk", "📦"), ("Riwayat", "🧾"), ("Laporan", "📊"),
                ("Pengeluaran", "💸"), ("Kasbon", "📒"), ("Pengaturan", "⚙️")]
        boleh = [n for n, _ in menu] if self.admin else ["Kasir", "Riwayat", "Kasbon"]
        self.pg, self.nav = {}, {}
        for n, ic in menu:
            self.pg[n] = ctk.CTkFrame(self.main, fg_color="transparent")
            if n in boleh:
                self.nav[n] = ctk.CTkButton(side, text=f"  {ic}   {n}", anchor="w", height=44,
                                            corner_radius=10, fg_color="transparent",
                                            hover_color="#2D3D61", font=("Segoe UI", 14),
                                            command=lambda n=n: self.show(n))
                self.nav[n].pack(fill="x", padx=12, pady=3)

        ctk.CTkButton(side, text="⎋  Keluar (Logout)", height=40, corner_radius=10, fg_color=C["bad"],
                      hover_color="#C23A3F", command=self.do_logout).pack(side="bottom", fill="x", padx=12, pady=14)
        ctk.CTkLabel(side, text=f"👤 {user['username']}\n({user['role']})", text_color="#AEB8D0",
                     font=("Segoe UI", 12)).pack(side="bottom", pady=4)

        self.p_kasir(); self.p_produk(); self.p_riwayat(); self.p_laporan()
        self.p_pengeluaran(); self.p_kasbon(); self.p_setting()
        self.load_brand(); self.show("Kasir")

    def tutup(self):
        bersih_after(self); self.destroy()

    def do_logout(self):
        if messagebox.askyesno("Logout", "Keluar dari akun ini?"):
            self.logout = True; bersih_after(self); self.destroy()

    def buka_kasir(self):
        self.build_kat(); self.grid_produk()

    def show(self, n):
        for k, f in self.pg.items():
            f.pack_forget()
            if k in self.nav: self.nav[k].configure(fg_color=C["pri"] if k == n else "transparent")
        self.pg[n].pack(fill="both", expand=True)
        {"Kasir": self.buka_kasir, "Produk": self.refresh_produk, "Riwayat": self.riwayat,
         "Laporan": self.laporan, "Pengeluaran": self.load_pengeluaran,
         "Kasbon": self.load_kasbon}.get(n, lambda: None)()

    def load_brand(self):
        self.lnama.configure(text=cfg("nama", "Jajanan Keliling"))
        p = cari_aset("logo")
        if p:
            im = Image.open(p).convert("RGBA"); im.thumbnail((160, 80))
            ph = ctk.CTkImage(light_image=im, size=im.size)
            self.lg.configure(image=ph, fg_color="white"); self.lg.image = ph

    def thumb(self, path, size=(90, 90)):
        key = (path, size)
        if key not in self.cache:
            try:
                im = Image.open(os.path.join(BASE, path)).convert("RGB")
                im = ImageOps.fit(im, (size[0] * 2, size[1] * 2))
            except Exception:
                im = Image.new("RGB", size, "#DDE2EC")
            self.cache[key] = ctk.CTkImage(light_image=im, size=size)
        return self.cache[key]

    # ===== KASIR =====
    def p_kasir(self):
        f = self.pg["Kasir"]
        kiri = ctk.CTkFrame(f, fg_color="transparent"); kiri.pack(side="left", fill="both", expand=True)
        kanan = card(f, width=430); kanan.pack(side="right", fill="y", padx=(12, 0)); kanan.pack_propagate(False)

        header(kiri, "Kasir")
        self.cari = tk.StringVar()
        self.kat = tk.StringVar(value="Semua")
        e = ctk.CTkEntry(kiri, textvariable=self.cari, height=40, corner_radius=10,
                         placeholder_text="🔍  Scan barcode / cari nama produk (Enter)")
        e.pack(fill="x", pady=(0, 6)); e.focus()
        e.bind("<Return>", self.scan)
        self.cari.trace_add("write", lambda *a: self.grid_produk())
        self.kf = ctk.CTkScrollableFrame(kiri, orientation="horizontal", height=50, fg_color="transparent")
        self.kf.pack(fill="x", pady=(0, 4))
        self.kbtn = {}
        self.gf = ctk.CTkScrollableFrame(kiri, fg_color="transparent")
        self.gf.pack(fill="both", expand=True)

        self.v_diskon = tk.StringVar(value="0"); self.v_terima = tk.StringVar()
        self.v_metode = tk.StringVar(value="Tunai"); self.v_pel = tk.StringVar()

        # bagian bawah dipasang DULU supaya tombol bayar selalu terlihat
        ctk.CTkButton(kanan, text="BAYAR & CETAK STRUK", height=50, corner_radius=12,
                      fg_color=C["ok"], hover_color="#17855A", font=("Segoe UI", 15, "bold"),
                      command=self.bayar).pack(side="bottom", fill="x", padx=14, pady=(6, 12))
        self.l_kembali = ctk.CTkLabel(kanan, text="Kembalian: Rp 0", font=("Segoe UI", 13), text_color=C["mut"])
        self.l_kembali.pack(side="bottom")
        self.l_total = ctk.CTkLabel(kanan, text="Rp 0", font=("Segoe UI", 30, "bold"), text_color=C["pri"])
        self.l_total.pack(side="bottom")
        self.l_hint = ctk.CTkLabel(kanan, text="", font=("Segoe UI", 11), text_color=C["mut"],
                                   wraplength=390, justify="left")
        self.l_hint.pack(side="bottom", anchor="w", padx=14)
        self.l_auto = ctk.CTkLabel(kanan, text="", font=("Segoe UI", 12, "bold"), text_color=C["ok"],
                                   wraplength=390, justify="left")
        self.l_auto.pack(side="bottom", anchor="w", padx=14)
        fm = ctk.CTkFrame(kanan, fg_color="transparent"); fm.pack(side="bottom", fill="x", padx=14)
        ctk.CTkSegmentedButton(kanan, values=["Tunai", "QRIS", "Kasbon"], variable=self.v_metode,
                               height=34).pack(side="bottom", fill="x", padx=14, pady=6)
        bt = ctk.CTkFrame(kanan, fg_color="transparent"); bt.pack(side="bottom", pady=6)
        btn(bt, "+", lambda: self.ubah_qty(1), w=60).pack(side="left", padx=3)
        btn(bt, "−", lambda: self.ubah_qty(-1), w=60).pack(side="left", padx=3)
        btn(bt, "Hapus", self.hapus_item, C["bad"], 90).pack(side="left", padx=3)
        btn(bt, "Kosongkan", self.kosongkan, C["mut"], 100).pack(side="left", padx=3)

        # bagian atas
        ctk.CTkLabel(kanan, text="Keranjang", font=("Segoe UI", 18, "bold"),
                     text_color=C["txt"]).pack(anchor="w", padx=14, pady=(12, 4))
        self.ct = ttk.Treeview(kanan, columns=("nama", "harga", "qty", "subtotal"), show="headings", height=3)
        for c, w in (("nama", 150), ("harga", 70), ("qty", 40), ("subtotal", 80)):
            self.ct.heading(c, text=c.title()); self.ct.column(c, width=w)
        self.ct.pack(padx=10, fill="both", expand=True)

        for i, (l, v) in enumerate((("Diskon tambahan (Rp)", self.v_diskon), ("Uang diterima", self.v_terima),
                                    ("Nama pelanggan (kasbon)", self.v_pel))):
            ctk.CTkLabel(fm, text=l, text_color=C["mut"]).grid(row=i, column=0, sticky="w", pady=3)
            ctk.CTkEntry(fm, textvariable=v, width=190).grid(row=i, column=1, sticky="e", pady=3)
        fm.columnconfigure(1, weight=1)
        for v in (self.v_diskon, self.v_terima): v.trace_add("write", lambda *a: self.hitung())

    def build_kat(self):
        rows = db.execute("SELECT TRIM(kategori) k FROM produk WHERE TRIM(COALESCE(kategori,''))<>'' "
                          "GROUP BY LOWER(TRIM(kategori)) ORDER BY LOWER(TRIM(kategori))").fetchall()
        daftar = ["Semua"] + [r["k"] for r in rows]
        if self.kat.get() not in daftar: self.kat.set("Semua")
        for w in self.kf.winfo_children(): w.destroy()
        self.kbtn = {}
        for k in daftar:
            b = ctk.CTkButton(self.kf, text=k, height=34, corner_radius=17, width=20,
                              font=("Segoe UI", 12, "bold"), command=lambda k=k: self.pilih_kat(k))
            b.pack(side="left", padx=4); self.kbtn[k] = b
        self.warna_kat()

    def warna_kat(self):
        for k, b in self.kbtn.items():
            aktif = k == self.kat.get()
            b.configure(fg_color=C["pri"] if aktif else "white",
                        text_color="white" if aktif else C["txt"],
                        hover_color="#2558C4" if aktif else "#E3EBFD")

    def pilih_kat(self, k):
        self.kat.set(k); self.warna_kat(); self.grid_produk()

    def grid_produk(self):
        for w in self.gf.winfo_children(): w.destroy()
        q = f"%{self.cari.get().strip()}%"
        kat = self.kat.get()
        sql = "SELECT * FROM produk WHERE (nama LIKE ? OR kode LIKE ? OR kategori LIKE ?)"
        arg = [q, q, q]
        if kat != "Semua":
            sql += " AND LOWER(TRIM(kategori))=LOWER(?)"; arg.append(kat)
        rows = db.execute(sql + " ORDER BY nama", arg).fetchall()
        if not rows:
            ctk.CTkLabel(self.gf, text="Produk tidak ditemukan.", text_color=C["mut"]).grid(row=0, column=0, padx=10, pady=20)
        for i, r in enumerate(rows):
            low = r["stok"] <= r["stok_min"]
            ctk.CTkButton(self.gf, image=self.thumb(r["foto"] or "", (110, 90)), compound="top",
                          width=150, height=170, corner_radius=12, fg_color="white", hover_color="#E3EBFD",
                          text_color=C["bad"] if low else C["txt"], font=("Segoe UI", 12, "bold"),
                          text=f"{r['nama']}\nRp {rp(r['harga'])}\nStok {r['stok']}",
                          command=lambda pid=r["id"]: self.tambah(pid)
                          ).grid(row=i // 4, column=i % 4, padx=5, pady=5)

    def scan(self, e=None):
        r = db.execute("SELECT id FROM produk WHERE kode=?", (self.cari.get().strip(),)).fetchone()
        if r: self.tambah(r["id"]); self.cari.set("")
        else: self.bell()

    def tambah(self, pid):
        r = db.execute("SELECT * FROM produk WHERE id=?", (pid,)).fetchone()
        if self.cart.get(pid, 0) >= r["stok"]:
            return messagebox.showwarning("Stok", f"Stok {r['nama']} tidak cukup.")
        self.cart[pid] = self.cart.get(pid, 0) + 1; self.refresh_cart()

    def ubah_qty(self, d):
        s = self.ct.selection()
        if not s: return
        pid = int(s[0]); n = self.cart[pid] + d
        stok = db.execute("SELECT stok FROM produk WHERE id=?", (pid,)).fetchone()["stok"]
        if n > stok: return messagebox.showwarning("Stok", "Stok tidak cukup.")
        if n <= 0: del self.cart[pid]
        else: self.cart[pid] = n
        self.refresh_cart()
        if pid in self.cart: self.ct.selection_set(str(pid))

    def hapus_item(self):
        s = self.ct.selection()
        if s: self.cart.pop(int(s[0]), None); self.refresh_cart()

    def kosongkan(self):
        self.cart.clear(); self.v_diskon.set("0"); self.v_terima.set(""); self.refresh_cart()

    def refresh_cart(self):
        self.ct.delete(*self.ct.get_children())
        for pid, q in self.cart.items():
            r = db.execute("SELECT nama,harga FROM produk WHERE id=?", (pid,)).fetchone()
            self.ct.insert("", "end", iid=str(pid), values=(r["nama"], rp(r["harga"]), q, rp(r["harga"] * q)))
        self.hitung()

    def subtotal(self):
        return sum(db.execute("SELECT harga FROM produk WHERE id=?", (p,)).fetchone()["harga"] * q
                   for p, q in self.cart.items())

    def angka(self):
        sub = self.subtotal()
        persen, auto = diskon_auto(sub)
        diskon = min(auto + num(self.v_diskon.get()), sub)
        return sub, persen, auto, diskon, sub - diskon

    def hitung(self):
        sub, persen, auto, diskon, total = self.angka()
        self.l_total.configure(text=f"Rp {rp(total)}")
        self.l_kembali.configure(text=f"Kembalian: Rp {rp(max(0, num(self.v_terima.get()) - total))}")
        self.l_auto.configure(text=f"🎉 Diskon otomatis {persen}%: -Rp {rp(auto)}" if persen else "")
        hint = ""
        for m, p in aturan():
            if sub < m:
                hint = f"Belanja Rp {rp(m - sub)} lagi untuk diskon {p}%"; break
        self.l_hint.configure(text=hint if self.cart else "")
        return total

    def bayar(self):
        if not self.cart: return messagebox.showwarning("Kasir", "Keranjang kosong.")
        sub, persen, auto, diskon, total = self.angka()
        m = self.v_metode.get(); pel = self.v_pel.get().strip()
        if m == "Tunai":
            bayar = num(self.v_terima.get())
            if bayar < total: return messagebox.showerror("Kasir", "Uang diterima kurang.")
            kemb = bayar - total
        elif m == "QRIS":
            w = self.tampil_qris(total)
            ok = messagebox.askyesno("QRIS", "Pembayaran sudah masuk?", parent=w)
            w.destroy()
            if not ok: return
            bayar, kemb = total, 0
        else:
            if not pel: return messagebox.showerror("Kasbon", "Isi nama pelanggan.")
            bayar, kemb = 0, 0
        now = dt.datetime.now()
        cur = db.execute("INSERT INTO transaksi(nomor,waktu,total,diskon,bayar,kembalian,metode,pelanggan,kasir) "
                         "VALUES(?,?,?,?,?,?,?,?,?)",
                         (now.strftime("%y%m%d%H%M%S"), now.strftime("%Y-%m-%d %H:%M:%S"),
                          total, diskon, bayar, kemb, m, pel, self.user["username"]))
        tid = cur.lastrowid; habis = []
        for pid, q in self.cart.items():
            r = db.execute("SELECT * FROM produk WHERE id=?", (pid,)).fetchone()
            db.execute("INSERT INTO detail(trx_id,produk_id,nama,harga,modal,qty) VALUES(?,?,?,?,?,?)",
                       (tid, pid, r["nama"], r["harga"], r["modal"], q))
            db.execute("UPDATE produk SET stok=stok-? WHERE id=?", (q, pid))
            if r["stok"] - q <= r["stok_min"]: habis.append(f"{r['nama']} (sisa {r['stok'] - q})")
        if m == "Kasbon":
            db.execute("INSERT INTO kasbon(pelanggan,jumlah,tanggal) VALUES(?,?,?)", (pel, total, today()))
        db.commit()
        self.cart.clear(); self.v_diskon.set("0"); self.v_terima.set(""); self.v_pel.set("")
        self.refresh_cart(); self.refresh_produk()
        self.tampil_struk(tid)
        if habis: messagebox.showwarning("Stok hampir habis", "\n".join(habis))

    def tampil_qris(self, total):
        p = cari_aset("qris")
        w = ctk.CTkToplevel(self); w.title("Bayar QRIS"); w.attributes("-topmost", True)
        ctk.CTkLabel(w, text=f"Total: Rp {rp(total)}", font=("Segoe UI", 20, "bold")).pack(padx=30, pady=10)
        if p:
            im = Image.open(p).convert("RGB"); im.thumbnail((360, 360))
            ph = ctk.CTkImage(light_image=im, size=im.size)
            l = ctk.CTkLabel(w, image=ph, text=""); l.image = ph; l.pack(padx=10, pady=(0, 10))
        else:
            ctk.CTkLabel(w, text="Gambar QRIS belum dipasang (menu Pengaturan).").pack(padx=20, pady=20)
        w.update()
        return w

    def tampil_struk(self, tid):
        path = build_struk(tid)
        w = ctk.CTkToplevel(self); w.title("Struk"); w.geometry("440x720"); w.attributes("-topmost", True)
        b = ctk.CTkFrame(w, fg_color="transparent"); b.pack(side="bottom", pady=8)
        btn(b, "🖨  Cetak", lambda: cetak(path), C["ok"]).pack(side="left", padx=5)
        btn(b, "Tutup", w.destroy, C["mut"]).pack(side="left", padx=5)
        sc = ctk.CTkScrollableFrame(w, fg_color="#E9EDF5"); sc.pack(fill="both", expand=True, padx=8, pady=8)
        im = Image.open(path)
        ph = ctk.CTkImage(light_image=im, size=im.size)
        l = ctk.CTkLabel(sc, image=ph, text=""); l.image = ph; l.pack()

    # ===== PRODUK =====
    def p_produk(self):
        f = self.pg["Produk"]; header(f, "Data Produk")
        fm = card(f); fm.pack(fill="x", pady=(0, 8))
        self.pv = {k: tk.StringVar() for k in ("kode", "nama", "kategori", "harga", "modal", "stok", "stok_min")}
        labels = [("kode", "Kode barcode"), ("nama", "Nama produk"), ("kategori", "Kategori"),
                  ("harga", "Harga jual"), ("modal", "Harga modal"), ("stok", "Stok"), ("stok_min", "Stok minimum")]
        entries(fm, labels, self.pv)
        self.l_foto = ctk.CTkLabel(fm, text="", image=self.thumb("", (100, 100)), width=100, height=100)
        self.l_foto.grid(row=0, column=4, rowspan=4, padx=16, pady=8)
        bt = ctk.CTkFrame(fm, fg_color="transparent"); bt.grid(row=4, column=0, columnspan=5, sticky="w", padx=6, pady=8)
        btn(bt, "Kode acak", self.kode_acak, C["mut"]).pack(side="left", padx=4)
        btn(bt, "Pilih foto", self.pilih_foto, C["mut"]).pack(side="left", padx=4)
        btn(bt, "Simpan", self.simpan_produk, C["ok"]).pack(side="left", padx=4)
        btn(bt, "Hapus", self.hapus_produk, C["bad"]).pack(side="left", padx=4)
        btn(bt, "Baru", self.reset_form).pack(side="left", padx=4)
        fr, self.pt = tree(f, [("kode", 130), ("nama", 240), ("kategori", 120), ("harga", 90),
                               ("modal", 90), ("stok", 70), ("stok_min", 90)], 12)
        fr.pack(fill="both", expand=True)
        self.pt.tag_configure("low", foreground=C["bad"])
        self.pt.bind("<<TreeviewSelect>>", self.pilih_produk)

    def kode_acak(self):
        self.pv["kode"].set("899" + "".join(random.choice("0123456789") for _ in range(10)))

    def pilih_foto(self):
        p = filedialog.askopenfilename(filetypes=[("Gambar", "*.jpg *.jpeg *.png")])
        if not p: return
        nama = f"{int(time.time())}_{os.path.basename(p)}"
        shutil.copy(p, os.path.join(FOTO, nama)); self.foto_path = f"foto/{nama}"; self.preview_foto()

    def preview_foto(self):
        ph = self.thumb(self.foto_path, (100, 100)); self.l_foto.configure(image=ph); self.l_foto.image = ph

    def simpan_produk(self):
        v = {k: x.get().strip() for k, x in self.pv.items()}
        if not v["nama"]: return messagebox.showerror("Produk", "Nama wajib diisi.")
        if not v["kode"]: self.kode_acak(); v["kode"] = self.pv["kode"].get()
        data = (v["kode"], v["nama"], v["kategori"], num(v["harga"]), num(v["modal"]),
                num(v["stok"]), num(v["stok_min"]) or 5, self.foto_path)
        try:
            if self.pid:
                db.execute("UPDATE produk SET kode=?,nama=?,kategori=?,harga=?,modal=?,stok=?,stok_min=?,foto=? WHERE id=?",
                           data + (self.pid,))
            else:
                db.execute("INSERT INTO produk(kode,nama,kategori,harga,modal,stok,stok_min,foto) VALUES(?,?,?,?,?,?,?,?)", data)
            db.commit()
        except sqlite3.IntegrityError:
            return messagebox.showerror("Produk", "Kode barcode sudah dipakai.")
        self.reset_form(); self.refresh_produk()

    def hapus_produk(self):
        if self.pid and messagebox.askyesno("Hapus", "Hapus produk ini?"):
            db.execute("DELETE FROM produk WHERE id=?", (self.pid,)); db.commit()
            self.reset_form(); self.refresh_produk()

    def reset_form(self):
        self.pid = None; self.foto_path = ""
        for x in self.pv.values(): x.set("")
        self.preview_foto()

    def pilih_produk(self, e):
        s = self.pt.selection()
        if not s: return
        r = db.execute("SELECT * FROM produk WHERE id=?", (int(s[0]),)).fetchone()
        self.pid = r["id"]; self.foto_path = r["foto"] or ""
        for k in self.pv: self.pv[k].set(r[k])
        self.preview_foto()

    def refresh_produk(self):
        self.pt.delete(*self.pt.get_children())
        for r in db.execute("SELECT * FROM produk ORDER BY nama"):
            self.pt.insert("", "end", iid=str(r["id"]), tags=("low",) if r["stok"] <= r["stok_min"] else (),
                           values=(r["kode"], r["nama"], r["kategori"], rp(r["harga"]), rp(r["modal"]),
                                   r["stok"], r["stok_min"]))
        self.build_kat(); self.grid_produk()

    # ===== RIWAYAT =====
    def p_riwayat(self):
        f = self.pg["Riwayat"]; header(f, "Riwayat Transaksi")
        top = card(f); top.pack(fill="x", pady=(0, 8))
        self.rv = tk.StringVar(value=today())
        ctk.CTkLabel(top, text="Tanggal (YYYY-MM-DD)", text_color=C["mut"]).pack(side="left", padx=(12, 6), pady=10)
        ctk.CTkEntry(top, textvariable=self.rv, width=130).pack(side="left", padx=4)
        btn(top, "Tampilkan", self.riwayat).pack(side="left", padx=6)
        btn(top, "Lihat / Cetak ulang struk", self.cetak_ulang, C["ok"], 190).pack(side="left", padx=6)
        fr, self.rt = tree(f, [("nomor", 140), ("waktu", 150), ("metode", 80), ("diskon", 80),
                               ("total", 100), ("pelanggan", 130), ("kasir", 110)], 20)
        fr.pack(fill="both", expand=True)

    def riwayat(self):
        self.rt.delete(*self.rt.get_children())
        for r in db.execute("SELECT * FROM transaksi WHERE date(waktu)=? ORDER BY id DESC", (self.rv.get(),)):
            self.rt.insert("", "end", iid=str(r["id"]), values=(r["nomor"], r["waktu"], r["metode"],
                                                               rp(r["diskon"]), rp(r["total"]),
                                                               r["pelanggan"] or "", r["kasir"] or ""))

    def cetak_ulang(self):
        s = self.rt.selection()
        if s: self.tampil_struk(int(s[0]))

    # ===== LAPORAN =====
    def p_laporan(self):
        f = self.pg["Laporan"]; header(f, "Laporan Harian")
        top = card(f); top.pack(fill="x", pady=(0, 8))
        self.lv = tk.StringVar(value=today())
        ctk.CTkLabel(top, text="Tanggal (YYYY-MM-DD)", text_color=C["mut"]).pack(side="left", padx=(12, 6), pady=10)
        ctk.CTkEntry(top, textvariable=self.lv, width=130).pack(side="left", padx=4)
        btn(top, "Tampilkan", self.laporan).pack(side="left", padx=6)
        btn(top, "Ekspor CSV (Excel)", self.ekspor, C["ok"], 150).pack(side="left", padx=6)

        row = ctk.CTkFrame(f, fg_color="transparent"); row.pack(fill="x", pady=4)
        self.stat = {}
        for k, t, col in (("omzet", "Omzet", C["pri"]), ("item", "Item terjual", "#8E5CF7"),
                          ("keluar", "Pengeluaran", C["bad"]), ("laba", "Laba bersih", C["ok"])):
            c = card(row); c.pack(side="left", fill="x", expand=True, padx=4)
            ctk.CTkLabel(c, text=t, text_color=C["mut"]).pack(anchor="w", padx=16, pady=(12, 0))
            self.stat[k] = ctk.CTkLabel(c, text="0", font=("Segoe UI", 24, "bold"), text_color=col)
            self.stat[k].pack(anchor="w", padx=16, pady=(0, 12))

        bawah = ctk.CTkFrame(f, fg_color="transparent"); bawah.pack(fill="both", expand=True, pady=4)
        kt = card(bawah, width=280); kt.pack(side="left", fill="y", padx=4); kt.pack_propagate(False)
        ctk.CTkLabel(kt, text="Produk terlaris", font=("Segoe UI", 15, "bold"),
                     text_color=C["txt"]).pack(anchor="w", padx=16, pady=(12, 4))
        self.l_top = ctk.CTkLabel(kt, text="-", justify="left", anchor="nw", text_color=C["txt"], wraplength=240)
        self.l_top.pack(anchor="w", padx=16)
        kg = card(bawah); kg.pack(side="left", fill="both", expand=True, padx=4)
        self.grafik = tk.Canvas(kg, bg="white", highlightthickness=0, height=260)
        self.grafik.pack(fill="both", expand=True, padx=10, pady=10)

    def laporan(self):
        d = self.lv.get()
        q = lambda s, a=(d,): db.execute(s, a).fetchone()[0]
        omzet = q("SELECT COALESCE(SUM(total),0) FROM transaksi WHERE date(waktu)=?")
        diskon = q("SELECT COALESCE(SUM(diskon),0) FROM transaksi WHERE date(waktu)=?")
        item = q("SELECT COALESCE(SUM(qty),0) FROM detail d JOIN transaksi t ON t.id=d.trx_id WHERE date(t.waktu)=?")
        kotor = q("SELECT COALESCE(SUM((d.harga-d.modal)*d.qty),0) FROM detail d JOIN transaksi t ON t.id=d.trx_id WHERE date(t.waktu)=?") - diskon
        keluar = q("SELECT COALESCE(SUM(jumlah),0) FROM pengeluaran WHERE tanggal=?")
        top = db.execute("SELECT d.nama, SUM(d.qty) q FROM detail d JOIN transaksi t ON t.id=d.trx_id "
                         "WHERE date(t.waktu)=? GROUP BY d.nama ORDER BY q DESC LIMIT 5", (d,)).fetchall()
        self.stat["omzet"].configure(text=f"Rp {rp(omzet)}")
        self.stat["item"].configure(text=str(item))
        self.stat["keluar"].configure(text=f"Rp {rp(keluar)}")
        self.stat["laba"].configure(text=f"Rp {rp(kotor - keluar)}")
        self.l_top.configure(text="\n".join(f"{i+1}. {r['nama']} ({r['q']})" for i, r in enumerate(top)) or "-")

        c = self.grafik; c.delete("all")
        try: end = dt.date.fromisoformat(d)
        except ValueError: return
        hari = [end - dt.timedelta(days=i) for i in range(6, -1, -1)]
        vals = [db.execute("SELECT COALESCE(SUM(total),0) FROM transaksi WHERE date(waktu)=?",
                           (x.isoformat(),)).fetchone()[0] for x in hari]
        mx = max(vals) or 1
        c.create_text(10, 14, text="Penjualan 7 hari terakhir", anchor="w", font=("Segoe UI", 11, "bold"), fill=C["txt"])
        for i, (x, v) in enumerate(zip(hari, vals)):
            x0 = 30 + i * 85; h = v / mx * 150
            c.create_rectangle(x0, 220 - h, x0 + 55, 220, fill=C["pri"], outline="")
            c.create_text(x0 + 27, 210 - h, text=rp(v), font=("Segoe UI", 8), fill=C["txt"])
            c.create_text(x0 + 27, 236, text=x.strftime("%d/%m"), font=("Segoe UI", 9), fill=C["mut"])

    def ekspor(self):
        p = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=f"laporan_{self.lv.get()}.csv")
        if not p: return
        with open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh); w.writerow(["Nomor", "Waktu", "Produk", "Harga", "Qty", "Metode", "Kasir"])
            for r in db.execute("SELECT t.nomor,t.waktu,d.nama,d.harga,d.qty,t.metode,t.kasir FROM detail d "
                                "JOIN transaksi t ON t.id=d.trx_id WHERE date(t.waktu)=?", (self.lv.get(),)):
                w.writerow(list(r))
        messagebox.showinfo("Ekspor", "Berhasil diekspor.")

    # ===== PENGELUARAN =====
    def p_pengeluaran(self):
        f = self.pg["Pengeluaran"]; header(f, "Pengeluaran")
        top = card(f); top.pack(fill="x", pady=(0, 8))
        self.xv = {"tgl": tk.StringVar(value=today()), "ket": tk.StringVar(), "jml": tk.StringVar()}
        for l, k, w in (("Tanggal", "tgl", 120), ("Keterangan", "ket", 260), ("Jumlah", "jml", 120)):
            ctk.CTkLabel(top, text=l, text_color=C["mut"]).pack(side="left", padx=(12, 4), pady=10)
            ctk.CTkEntry(top, textvariable=self.xv[k], width=w).pack(side="left")
        btn(top, "Tambah", self.tambah_keluar, C["ok"]).pack(side="left", padx=8)
        btn(top, "Hapus", self.hapus_keluar, C["bad"]).pack(side="left")
        fr, self.xt = tree(f, [("tanggal", 120), ("keterangan", 360), ("jumlah", 120)], 20)
        fr.pack(fill="both", expand=True)

    def tambah_keluar(self):
        if not self.xv["ket"].get().strip(): return
        db.execute("INSERT INTO pengeluaran(tanggal,keterangan,jumlah) VALUES(?,?,?)",
                   (self.xv["tgl"].get(), self.xv["ket"].get(), num(self.xv["jml"].get())))
        db.commit(); self.xv["ket"].set(""); self.xv["jml"].set(""); self.load_pengeluaran()

    def hapus_keluar(self):
        for s in self.xt.selection(): db.execute("DELETE FROM pengeluaran WHERE id=?", (int(s),))
        db.commit(); self.load_pengeluaran()

    def load_pengeluaran(self):
        self.xt.delete(*self.xt.get_children())
        for r in db.execute("SELECT * FROM pengeluaran ORDER BY tanggal DESC, id DESC LIMIT 200"):
            self.xt.insert("", "end", iid=str(r["id"]), values=(r["tanggal"], r["keterangan"], rp(r["jumlah"])))

    # ===== KASBON =====
    def p_kasbon(self):
        f = self.pg["Kasbon"]; header(f, "Kasbon / Utang Pelanggan")
        top = card(f); top.pack(fill="x", pady=(0, 8))
        self.kv = {"pel": tk.StringVar(), "jml": tk.StringVar()}
        for l, k in (("Pelanggan", "pel"), ("Jumlah", "jml")):
            ctk.CTkLabel(top, text=l, text_color=C["mut"]).pack(side="left", padx=(12, 4), pady=10)
            ctk.CTkEntry(top, textvariable=self.kv[k], width=180).pack(side="left")
        btn(top, "Tambah utang", self.tambah_kasbon, C["pri"], 130).pack(side="left", padx=8)
        btn(top, "Tandai lunas", self.lunas, C["ok"]).pack(side="left")
        fr, self.kt = tree(f, [("pelanggan", 220), ("jumlah", 120), ("tanggal", 120), ("status", 120)], 20)
        fr.pack(fill="both", expand=True)

    def tambah_kasbon(self):
        if not self.kv["pel"].get().strip(): return
        db.execute("INSERT INTO kasbon(pelanggan,jumlah,tanggal) VALUES(?,?,?)",
                   (self.kv["pel"].get().strip(), num(self.kv["jml"].get()), today()))
        db.commit(); self.kv["pel"].set(""); self.kv["jml"].set(""); self.load_kasbon()

    def lunas(self):
        for s in self.kt.selection(): db.execute("UPDATE kasbon SET lunas=1 WHERE id=?", (int(s),))
        db.commit(); self.load_kasbon()

    def load_kasbon(self):
        self.kt.delete(*self.kt.get_children())
        for r in db.execute("SELECT * FROM kasbon ORDER BY lunas, id DESC"):
            self.kt.insert("", "end", iid=str(r["id"]), values=(r["pelanggan"], rp(r["jumlah"]), r["tanggal"],
                                                               "Lunas" if r["lunas"] else "Belum lunas"))

    # ===== PENGATURAN =====
    def p_setting(self):
        f = self.pg["Pengaturan"]; header(f, "Pengaturan")
        c = card(f); c.pack(fill="x")
        self.sv = {}
        for i, (k, l, d) in enumerate((("nama", "Nama toko", "Jajanan Keliling"), ("alamat", "Alamat", ""),
                                       ("telp", "Telepon", ""),
                                       ("footer", "Footer struk", "Terima kasih, selamat menikmati!"),
                                       ("diskon_aturan", "Diskon otomatis\n(minimal belanja:persen)", DEF_DISKON))):
            self.sv[k] = tk.StringVar(value=cfg(k, d))
            ctk.CTkLabel(c, text=l, text_color=C["mut"], justify="left").grid(row=i, column=0, sticky="w", padx=16, pady=6)
            ctk.CTkEntry(c, textvariable=self.sv[k], width=420).grid(row=i, column=1, pady=6, sticky="w")
        ctk.CTkLabel(c, text="Contoh: 50000:5,150000:10,250000:15  (kosongkan untuk mematikan diskon otomatis)",
                     text_color=C["mut"], font=("Segoe UI", 11)).grid(row=5, column=1, sticky="w")
        bt = ctk.CTkFrame(c, fg_color="transparent"); bt.grid(row=6, column=0, columnspan=2, sticky="w", padx=12, pady=10)
        btn(bt, "Pilih logo (jpg/png)", lambda: self.simpan_aset("logo"), C["mut"], 160).pack(side="left", padx=4)
        btn(bt, "Pilih gambar QRIS", lambda: self.simpan_aset("qris"), C["mut"], 160).pack(side="left", padx=4)
        btn(bt, "Simpan pengaturan", self.simpan_cfg, C["ok"], 160).pack(side="left", padx=4)

        u = card(f); u.pack(fill="both", expand=True, pady=(8, 0))
        ctk.CTkLabel(u, text="Akun pengguna", font=("Segoe UI", 15, "bold"),
                     text_color=C["txt"]).pack(anchor="w", padx=16, pady=(10, 0))
        row = ctk.CTkFrame(u, fg_color="transparent"); row.pack(fill="x", padx=8, pady=6)
        self.uv = {"u": tk.StringVar(), "p": tk.StringVar(), "r": tk.StringVar(value="kasir")}
        ctk.CTkEntry(row, textvariable=self.uv["u"], placeholder_text="Username", width=150).pack(side="left", padx=4)
        ctk.CTkEntry(row, textvariable=self.uv["p"], placeholder_text="Password", show="•", width=150).pack(side="left", padx=4)
        ctk.CTkOptionMenu(row, variable=self.uv["r"], values=["kasir", "admin"], width=100).pack(side="left", padx=4)
        btn(row, "Tambah akun", self.tambah_user, C["ok"], 120).pack(side="left", padx=4)
        btn(row, "Hapus akun", self.hapus_user, C["bad"], 110).pack(side="left", padx=4)
        fr, self.ut = tree(u, [("username", 220), ("role", 120)], 4)
        fr.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.load_users()

    def load_users(self):
        self.ut.delete(*self.ut.get_children())
        for r in db.execute("SELECT * FROM users ORDER BY username"):
            self.ut.insert("", "end", iid=str(r["id"]), values=(r["username"], r["role"]))

    def tambah_user(self):
        u, p, r = self.uv["u"].get().strip(), self.uv["p"].get(), self.uv["r"].get()
        if len(u) < 3 or len(p) < 4:
            return messagebox.showerror("Akun", "Username minimal 3 karakter, password minimal 4 karakter.")
        try:
            db.execute("INSERT INTO users(username,pw,role) VALUES(?,?,?)", (u, hash_pw(p), r)); db.commit()
        except sqlite3.IntegrityError:
            return messagebox.showerror("Akun", "Username sudah dipakai.")
        self.uv["u"].set(""); self.uv["p"].set(""); self.load_users()

    def hapus_user(self):
        s = self.ut.selection()
        if not s: return
        r = db.execute("SELECT * FROM users WHERE id=?", (int(s[0]),)).fetchone()
        if r["username"].lower() == self.user["username"].lower():
            return messagebox.showerror("Akun", "Tidak bisa menghapus akun yang sedang dipakai.")
        if messagebox.askyesno("Hapus", f"Hapus akun {r['username']}?"):
            db.execute("DELETE FROM users WHERE id=?", (r["id"],)); db.commit(); self.load_users()

    def simpan_cfg(self):
        for k, v in self.sv.items(): set_cfg(k, v.get())
        self.load_brand(); self.hitung()
        messagebox.showinfo("Pengaturan", "Tersimpan.")

    def simpan_aset(self, nama):
        p = filedialog.askopenfilename(filetypes=[("Gambar", "*.jpg *.jpeg *.png")])
        if not p: return
        for ext in ("png", "jpg", "jpeg"):
            x = os.path.join(ASET, f"{nama}.{ext}")
            if os.path.exists(x): os.remove(x)
        Image.open(p).convert("RGBA" if nama == "logo" else "RGB").save(os.path.join(ASET, f"{nama}.png"))
        self.load_brand()
        messagebox.showinfo("Pengaturan", f"{nama.upper()} tersimpan.")


if __name__ == "__main__":
    while True:
        lg = Login(); lg.mainloop()
        if not lg.user: break
        app = App(lg.user); app.mainloop()
        if not app.logout: break