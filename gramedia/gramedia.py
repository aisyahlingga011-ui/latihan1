import json
import os
import random
import shutil
import sys
import textwrap
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk, messagebox, filedialog

try:
    from PIL import Image, ImageTk, ImageOps
    PIL_OK = True
except ImportError:
    PIL_OK = False

FONT = "Segoe UI" if sys.platform == "win32" else "Arial"
BIRU, BIRU_MUDA, MERAH, TEAL = "#0060AF", "#E8F1FA", "#EE2E24", "#1A9AA0"
TEKS, ABU, GARIS, BG = "#212121", "#6B7280", "#E5E7EB", "#F5F7FA"
PH = "Cari Produk, Judul Buku, atau Penulis"

# nama, penulis/brand, harga normal, diskon %, kategori, terjual, ikon
SALE = [
    ("Kukiko Keychain Plush Corn Yx25815", "Gramedia", 49000, 50, "Mainan", "7 terjual", "🌽"),
    ("Eversac Backpack Junio Omega Navy", "Gramedia", 429000, 60, "Tas", "5 terjual", "🎒"),
    ("Kukiko Keychain Plush Flower Bear", "Gramedia", 59900, 50, "Mainan", "5 terjual", "🧸"),
    ("Piknik Backpack Capetown Grey", "Gramedia", 379000, 50, "Tas", "8 terjual", "🎒"),
    ("Kukiko Keychain Plush Fries", "Gramedia", 59900, 50, "Mainan", "3 terjual", "🍟"),
    ("Eversac Backpack X Pakai Lagi", "Gramedia", 439000, 60, "Tas", "5 terjual", "🎒"),
]
BUKU = [
    ("Petualangan Tintin: Di Tanah Sovyet", "Herge", 109000, 25, "Buku", "400+ terjual", "📘"),
    ("Petualangan Tintin: Cerutu Sang Firaun", "Herge", 99000, 25, "Buku", "100+ terjual", "📗"),
    ("Petualangan Tintin: Tintin Di Congo", "Herge", 99000, 25, "Buku", "200+ terjual", "📙"),
    ("Petualangan Tintin: Pulau Hitam", "Herge", 99000, 25, "Buku", "100+ terjual", "📕"),
    ("Petualangan Tintin: Tintin & Picaros", "Herge", 99000, 25, "Buku", "500+ terjual", "📘"),
    ("Petualangan Tintin: Si Kuping Belah", "Herge", 99000, 25, "Buku", "200+ terjual", "📗"),
]
BRAND = [
    ("Gramedia Paper Bag 2 Side M 2025", "Gramedia", 3000, 0, "Stationery", "10rb+ terjual", "🛍️"),
    ("Gramedia Shopping Bag", "Gramedia", 9900, 0, "Stationery", "200+ terjual", "👜"),
    ("Estudee Origami Paper 50 Sheets", "Gramedia", 18800, 0, "Stationery", "1 terjual", "📄"),
    ("Color Pen Estudee Kurikku Blue", "Gramedia", 8900, 30, "Stationery", "70+ terjual", "🖊️"),
    ("Origami Faber Castell Washi Paper", "Gramedia", 23000, 0, "Stationery", "3 terjual", "🎨"),
    ("Crayon Faber Hexagonal Oil P48", "Gramedia", 194000, 0, "Stationery", "1 terjual", "🖍️"),
]
TAMBAHAN = [   # produk tambahan (muncul di pencarian), harus tetap di urutan paling akhir
    ("Laut Bercerita", "Leila S. Chudori", 119000, 10, "Buku", "300+ terjual", "📖"),
    ("Kukiko Vinlaa Puzzle Wish", "Gramedia", 79000, 30, "Mainan", "12 terjual", "🧩"),
    ("Pulpen Estudee Chiik", "Gramedia", 12000, 0, "Stationery", "40+ terjual", "🖊️"),
]
SALE = [list(p) + [None] for p in SALE]    # index 7 = path foto
BUKU = [list(p) + [None] for p in BUKU]
BRAND = [list(p) + [None] for p in BRAND]
TAMBAHAN = [list(p) + [None] for p in TAMBAHAN]
SEMUA = SALE + BUKU + BRAND + TAMBAHAN

SLIDES = [
    dict(bg="#FDEFD8", hijau="#0B5D3B", kicker="12.12 Gramedia YEAR END SALE", atas="Diskon up to",
         besar="70%", bawah="Untuk buku terbitan Gramedia", emoji="📚",
         chips=["DISKON HINGGA 15%", "TAMBAHAN DISKON Rp5.000", "DISKON ONGKIR Rp10.000"],
         tgl="12 - 18 Desember 2026"),
    dict(bg="#E6F0FA", hijau="#0060AF", kicker="SPECIAL OFFER", atas="Beli e-Book", besar="30K",
         bawah="Buku pilihan Gramedia Digital", emoji="📱",
         chips=["100% RESMI", "BACA DI MANA SAJA"], tgl=""),
    dict(bg="#FDE8E8", hijau="#B71C1C", kicker="YEAR END SALE", atas="Plush & Tas", besar="60%",
         bawah="Eversac, Piknik, Kukiko", emoji="🎒",
         chips=["GRATIS ONGKIR", "MIN. Rp50.000"], tgl=""),
    dict(bg="#EDE7F6", hijau="#4527A0", kicker="PRE ORDER", atas="Bonus spesial", besar="PO",
         bawah="Komik & novel edisi terbatas", emoji="🎁", chips=["BONUS EKSKLUSIF"], tgl=""),
]
# bg, teks, judul, harga, tanggal, deskripsi, ket, emoji
PREORDER = [
    ("#E8DCC8", "#2B2B2B", "BU, TOLONG HIDUP SELAMANYA, YA!", "Rp 89.000", "14 - 31 Desember 2026",
     "Dapatkan bonus spesial edisi TTD penulis, Bookmark, Sticker Reminder dan Surat Spesial", "", "📖"),
    ("#161616", "#FFFFFF", "GOKURAKUGAI 6 SPECIAL SET", "Rp 265.000", "14 - 26 Desember 2026",
     "Dapatkan bonus Acrylic Standee, Acrylic Keychain, dan Bookmark setiap pembelian komik", "", "📕"),
    ("#C62828", "#FFFFFF", "AS GOOD AS DEAD", "Rp 149.000", "4 - 20 Desember 2026",
     "Dapatkan bonus Enamel Pin setiap pembelian buku", "", "📕"),
    ("#D32F2F", "#FFFFFF", "AUTUMN IN PARIS", "Rp 159.000", "28 Nov - 18 Desember 2026",
     "Dapatkan bonus Merchandise Scarf Twily setiap pembelian buku", "", "🧣"),
]
SARAN = ["Laut Bercerita", "Eversac Backpack Junio Re", "Kukiko Vinlaa Puzzle Wish", "Pulpen Estudee Chiik"]
KATEGORI = [("Bags", "👜"), ("New Arrival", "🆕"), ("Sport", "⚽"), ("English Books", "📚"),
            ("Stationery", "✏️"), ("Toys", "🧸"), ("IT", "💻"), ("Gramedia Digital", "📱")]
PETA = {"Bags": "Tas", "New Arrival": "Buku", "English Books": "Buku", "Toys": "Mainan"}

PENGIRIMAN = {
    "Hemat - J&T Economy": (8000, "4-6 hari"),
    "Reguler - JNE Reguler": (10000, "2-4 hari"),
    "Cepat - SiCepat BEST": (15000, "1-2 hari"),
    "Instan - GoSend": (25000, "hari ini"),
}
PEMBAYARAN = {
    "Transfer Bank (Virtual Account)": [("BCA Virtual Account", 0), ("Mandiri Virtual Account", 0),
                                        ("BNI Virtual Account", 0), ("BRI Virtual Account", 0)],
    "E-Wallet": [("GoPay", 1000), ("OVO", 1000), ("DANA", 1000), ("ShopeePay", 1000)],
    "Kartu Kredit / Debit": [("Kartu Kredit / Debit", 2500)],
    "Gerai Retail": [("Indomaret", 2500), ("Alfamart", 2500)],
    "Bayar di Tempat": [("COD (Bayar di Tempat)", 5000)],
}
BIAYA = {n: b for g in PEMBAYARAN.values() for n, b in g}
ALUR = ["Belum Dibayar", "Dikemas", "Dikirim", "Selesai"]
# tipe, nilai, maksimal, min. belanja, keterangan
VOUCHER = {
    "GRAMEDIA10": ("persen", 10, 25000, 100000, "Diskon 10% maks. Rp25.000, min. belanja Rp100.000"),
    "HEMAT15": ("nominal", 15000, 15000, 150000, "Potongan Rp15.000, min. belanja Rp150.000"),
    "GRATISONGKIR": ("ongkir", 15000, 15000, 50000, "Potongan ongkir maks. Rp15.000, min. belanja Rp50.000"),
}

# ---------- penyimpanan permanen ----------
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data_gramedia.json")
FOTO_DIR = os.path.join(BASE, "foto_produk")


def simpan_data(app):
    try:
        ps = []
        for o in app.pesanan:
            c = dict(o)
            c["tgl"], c["batas"] = o["tgl"].isoformat(), o["batas"].isoformat()
            ps.append(c)
        with open(DATA, "w", encoding="utf-8") as f:
            json.dump({"produk": SEMUA, "users": app.users, "pesanan": ps, "alamat": app.alamat},
                      f, ensure_ascii=False, indent=1)
    except Exception as ex:
        print("Gagal menyimpan data:", ex)


def muat_data(app):
    if not os.path.exists(DATA):
        return
    try:
        with open(DATA, encoding="utf-8") as f:
            d = json.load(f)
        for p, s in zip(SEMUA, d.get("produk", [])):
            p[:] = s
        app.users.update(d.get("users", {}))
        app.alamat = d.get("alamat", {})
        for o in d.get("pesanan", []):
            o["tgl"] = datetime.fromisoformat(o["tgl"])
            o["batas"] = datetime.fromisoformat(o["batas"])
            app.pesanan.append(o)
    except Exception as ex:
        print("Gagal memuat data:", ex)


def rp(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


def akhir(p):
    return p[2] * (100 - p[3]) // 100


def diskon_voucher(kode, sub, ongkir):
    if kode not in VOUCHER:
        return 0
    t, v, mx, mn, _ = VOUCHER[kode]
    if sub < mn:
        return 0
    if t == "persen":
        return min(sub * v // 100, mx)
    if t == "nominal":
        return min(v, sub)
    return min(ongkir, mx)


def rounded(cv, x1, y1, x2, y2, r=20, **kw):
    r = max(1, min(r, (x2 - x1) // 2, (y2 - y1) // 2))
    pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r,
           x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
           x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


class Gramedia(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Toko Buku Online Terbesar | Gramedia.com")
        self.geometry("1320x780")
        self.configure(bg="white")
        self.keranjang, self.imgs, self.ban_i, self.fav = {}, {}, 0, set()
        self.users = {"demo@gramedia.com": {"nama": "Demo Gramedia", "pw": "123456"}}
        self.user, self.pesanan, self.alamat = None, [], {}
        muat_data(self)
        self.protocol("WM_DELETE_WINDOW", lambda: (simpan_data(self), self.destroy()))
        self.view = self.home
        self.header()
        self.buat_page()
        self.home()
        self.render_auth()
        # bubble "Tanya Gita"
        b = tk.Canvas(self, width=68, height=68, bg="white", highlightthickness=0, cursor="hand2")
        b.create_oval(3, 3, 65, 65, fill="#38BDF8", outline="#1D4ED8", width=3)
        b.create_text(34, 26, text="👩", font=(FONT, 18))
        b.create_text(34, 52, text="TANYA GITA\nDI SINI", font=(FONT, 6, "bold"), fill="white", justify="center")
        b.bind("<Button-1>", lambda e: messagebox.showinfo("Tanya Gita", "Halo, aku Gita! Ada yang bisa dibantu?\nWhatsApp: +62 811-1450-436"))
        b.place(relx=1, rely=1, x=-22, y=-22, anchor="se")

    # ================= HEADER =================
    def header(self):
        top = tk.Frame(self, bg="#F0F0F0")
        top.pack(fill="x")
        ti = tk.Frame(top, bg="#F0F0F0")
        ti.pack(side="right", padx=60, pady=7)
        info = {"Hubungi Kami": lambda: messagebox.showinfo("Hubungi Kami", "WhatsApp: +62 811-1450-436"),
                "Toko Kami": lambda: messagebox.showinfo("Toko Kami", "Jl. Palmerah Selatan No.14, Jakarta Pusat"),
                "Promo": lambda: self.hasil_cari("Promo")}
        for t, f in info.items():
            l = tk.Label(ti, text=t, bg="#F0F0F0", fg=TEKS, font=(FONT, 9, "underline"), cursor="hand2")
            l.pack(side="right", padx=(18, 0))
            l.bind("<Button-1>", lambda e, f=f: f())

        h = tk.Frame(self, bg="white")
        h.pack(fill="x", padx=60, pady=(14, 8))
        lg = tk.Frame(h, bg="white", cursor="hand2")
        lg.pack(side="left")
        a = tk.Label(lg, text="G", bg="white", fg="#0B4DA2", font=(FONT, 28, "bold"))
        a.pack(side="left")
        b = tk.Label(lg, text="Gramedia.com", bg="white", fg="#12295E", font=(FONT, 16, "bold"))
        b.pack(side="left", padx=(4, 0))
        for w in (lg, a, b):
            w.bind("<Button-1>", lambda e: self.home())

        kb = tk.Menubutton(h, text="⌄  Kategori", bg="white", bd=0, font=(FONT, 11, "bold"),
                           cursor="hand2", activebackground="white")
        km = tk.Menu(kb, tearoff=0)
        km.add_command(label="Semua Produk", command=lambda: self.hasil_cari("Semua"))
        for n, _ in KATEGORI:
            km.add_command(label=n, command=lambda n=n: self.hasil_cari(n))
        kb.config(menu=km)
        kb.pack(side="left", padx=(40, 0))

        self.auth = tk.Frame(h, bg="white")
        self.auth.pack(side="right")
        cf = tk.Frame(h, bg="white")
        cf.pack(side="right", padx=(10, 16))
        tk.Button(cf, text="🛒", font=(FONT, 18), bd=0, bg="white", activebackground="white",
                  cursor="hand2", command=self.buka_keranjang).pack()
        self.badge = tk.Label(cf, text="0", bg=MERAH, fg="white", font=(FONT, 8, "bold"), padx=4)

        mid = tk.Frame(h, bg="white")
        mid.pack(side="left", fill="x", expand=True, padx=20)
        pill = tk.Canvas(mid, height=46, bg="white", highlightthickness=0)
        pill.pack(fill="x")
        self.cari = tk.Entry(pill, bd=0, bg="white", font=(FONT, 11), fg=ABU, highlightthickness=0)
        self.cari.insert(0, PH)
        self.cari.bind("<FocusIn>", self.ph_in)
        self.cari.bind("<FocusOut>", self.ph_out)
        self.cari.bind("<Return>", lambda e: self.hasil_cari())
        pw = pill.create_window(46, 23, window=self.cari, anchor="w", height=28)

        def gambar_pill(e=None):
            pill.delete("pbg")
            w = max(pill.winfo_width(), 200)
            rounded(pill, 2, 2, w - 2, 44, 22, fill="white", outline="#9CA3AF", tags="pbg")
            pill.create_text(24, 23, text="🔍", font=(FONT, 12), fill=ABU, tags=("pbg", "lupa"))
            pill.tag_lower("pbg")
            pill.tag_bind("lupa", "<Button-1>", lambda ev: self.hasil_cari())
            pill.itemconfig(pw, width=max(50, w - 80))

        pill.bind("<Configure>", gambar_pill)
        sg = tk.Frame(mid, bg="white")
        sg.pack(fill="x", pady=(4, 0))
        for t in SARAN:
            l = tk.Label(sg, text=t, bg="white", fg=ABU, font=(FONT, 9), cursor="hand2")
            l.pack(side="left", padx=(10, 16))
            l.bind("<Button-1>", lambda e, t=t: self.cari_saran(t))
        tk.Frame(self, bg=GARIS, height=1).pack(fill="x")

    def cari_saran(self, t):
        self.cari.delete(0, "end")
        self.cari.insert(0, t)
        self.cari.config(fg=TEKS)
        self.hasil_cari()

    def ph_in(self, e):
        if self.cari.get() == PH:
            self.cari.delete(0, "end")
            self.cari.config(fg=TEKS)

    def ph_out(self, e):
        if not self.cari.get():
            self.cari.insert(0, PH)
            self.cari.config(fg=ABU)

    # ================= DIALOG & HELPER =================
    def dialog(self, judul, w=380, h=420):
        d = tk.Toplevel(self)
        d.title(judul)
        d.configure(bg="white")
        d.resizable(False, False)
        x = self.winfo_x() + max(0, (self.winfo_width() - w) // 2)
        y = max(0, min(self.winfo_y() + 60, self.winfo_screenheight() - h - 80))
        d.geometry(f"{w}x{h}+{x}+{y}")
        d.transient(self)
        d.update_idletasks()
        try:
            d.wait_visibility()
            d.grab_set()
        except tk.TclError:
            pass
        return d

    def field(self, parent, label, show=None, val=""):
        tk.Label(parent, text=label, bg="white", fg=ABU, anchor="w",
                 font=(FONT, 9)).pack(fill="x", padx=25, pady=(10, 2))
        e = tk.Entry(parent, show=show, font=(FONT, 11), relief="solid", bd=1)
        e.insert(0, val)
        e.pack(fill="x", padx=25, ipady=5)
        return e

    def tombol(self, parent, teks, cmd):
        tk.Button(parent, text=teks, bg=BIRU, fg="white", bd=0, font=(FONT, 11, "bold"),
                  cursor="hand2", command=cmd).pack(fill="x", padx=25, pady=(20, 8), ipady=6)

    def pill_btn(self, parent, teks, cmd, isi=False, w=84, h=42):
        c = tk.Canvas(parent, width=w, height=h, bg=parent.cget("bg"), highlightthickness=0, cursor="hand2")
        rounded(c, 2, 2, w - 2, h - 2, 14, fill=BIRU if isi else "white", outline=BIRU if isi else "#9CA3AF")
        c.create_text(w // 2, h // 2, text=teks, fill="white" if isi else TEKS, font=(FONT, 10, "bold"))
        c.bind("<Button-1>", lambda e: cmd())
        return c

    def toast(self, teks):
        t = tk.Label(self, text=teks, bg="#323232", fg="white", font=(FONT, 10), padx=18, pady=9)
        t.place(relx=0.5, y=150, anchor="n")
        self.after(1800, t.destroy)

    @staticmethod
    def arah(e):
        n = getattr(e, "num", 0)
        if n == 4:
            return -1
        if n == 5:
            return 1
        return -1 if e.delta > 0 else 1

    def scroll_utama(self, e):
        try:
            if e.widget.winfo_toplevel() is not self:
                return
        except Exception:
            return
        self.cv.yview_scroll(self.arah(e), "units")

    # ================= LOGIN / DAFTAR / LOGOUT =================
    def render_auth(self):
        for w in self.auth.winfo_children():
            w.destroy()
        if self.user:
            mb = tk.Menubutton(self.auth, text=f"👤 {self.user['nama'].split()[0]} ▾", bg="white",
                               fg=TEKS, relief="solid", bd=1, padx=14, pady=8,
                               font=(FONT, 10, "bold"), cursor="hand2")
            m = tk.Menu(mb, tearoff=0)
            m.add_command(label="Pesanan Saya", command=self.lihat_pesanan)
            m.add_separator()
            m.add_command(label="Keluar", command=self.logout)
            mb.config(menu=m)
            mb.pack()
        else:
            self.pill_btn(self.auth, "Masuk", self.login).pack(side="left", padx=4)
            self.pill_btn(self.auth, "Daftar", self.daftar, isi=True).pack(side="left", padx=(4, 0))

    def login(self, setelah=None):
        d = self.dialog("Masuk", 380, 430)
        tk.Label(d, text="Masuk", font=(FONT, 20, "bold"), bg="white").pack(anchor="w", padx=25, pady=(22, 0))
        tk.Label(d, text="Masuk untuk lanjut belanja di Gramedia.com", bg="white", fg=ABU,
                 font=(FONT, 9)).pack(anchor="w", padx=25)
        em = self.field(d, "Email")
        pw = self.field(d, "Kata Sandi", show="•")

        def masuk(e=None):
            u = self.users.get(em.get().strip().lower())
            if not u or u["pw"] != pw.get():
                return messagebox.showerror("Gagal", "Email atau kata sandi salah", parent=d)
            self.user = u
            d.destroy()
            self.render_auth()
            self.toast(f"Selamat datang, {u['nama']}!")
            if setelah:
                setelah()

        self.tombol(d, "Masuk", masuk)
        d.bind("<Return>", masuk)
        lk = tk.Label(d, text="Belum punya akun? Daftar", fg=BIRU, bg="white", cursor="hand2", font=(FONT, 10))
        lk.pack()
        lk.bind("<Button-1>", lambda e: (d.destroy(), self.daftar(setelah)))
        tk.Label(d, text="Akun demo: demo@gramedia.com / 123456", fg=ABU, bg="white",
                 font=(FONT, 8)).pack(pady=12)

    def daftar(self, setelah=None):
        d = self.dialog("Daftar", 380, 520)
        tk.Label(d, text="Daftar", font=(FONT, 20, "bold"), bg="white").pack(anchor="w", padx=25, pady=(22, 0))
        nm = self.field(d, "Nama Lengkap")
        em = self.field(d, "Email")
        pw = self.field(d, "Kata Sandi (min. 6 karakter)", show="•")
        pw2 = self.field(d, "Ulangi Kata Sandi", show="•")

        def buat(e=None):
            n, m = nm.get().strip(), em.get().strip().lower()
            if not n or "@" not in m or "." not in m:
                return messagebox.showerror("Error", "Nama dan email harus valid", parent=d)
            if len(pw.get()) < 6 or pw.get() != pw2.get():
                return messagebox.showerror("Error", "Kata sandi min. 6 karakter dan harus sama", parent=d)
            if m in self.users:
                return messagebox.showerror("Error", "Email sudah terdaftar", parent=d)
            self.users[m] = {"nama": n, "pw": pw.get()}
            self.user = self.users[m]
            simpan_data(self)
            d.destroy()
            self.render_auth()
            self.toast("Pendaftaran berhasil, kamu sudah masuk")
            if setelah:
                setelah()

        self.tombol(d, "Daftar", buat)
        d.bind("<Return>", buat)
        lk = tk.Label(d, text="Sudah punya akun? Masuk", fg=BIRU, bg="white", cursor="hand2", font=(FONT, 10))
        lk.pack()
        lk.bind("<Button-1>", lambda e: (d.destroy(), self.login(setelah)))

    def logout(self):
        if messagebox.askyesno("Keluar", "Yakin ingin keluar dari akun?"):
            simpan_data(self)
            self.user = None
            self.render_auth()
            self.home()
            self.toast("Kamu sudah keluar")

    # ================= PAGE (scroll) =================
    def buat_page(self):
        wrap = tk.Frame(self, bg="white")
        wrap.pack(fill="both", expand=True)
        self.cv = tk.Canvas(wrap, bg="white", highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.cv.yview)
        self.page = tk.Frame(self.cv, bg="white")
        self.win = self.cv.create_window((0, 0), window=self.page, anchor="nw")
        self.page.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfig(self.win, width=e.width))
        self.cv.configure(yscrollcommand=sb.set)
        self.cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(seq, self.scroll_utama)

    def bersih(self):
        for w in self.page.winfo_children():
            w.destroy()
        self.cv.yview_moveto(0)

    # ================= HOME =================
    def home(self):
        self.view = self.home
        self.bersih()
        self.ban_i = 0
        hero = tk.Canvas(self.page, height=380, bg="white", highlightthickness=0, cursor="hand2")
        hero.pack(fill="x", padx=60, pady=(18, 8))
        self.hero = hero
        hero.bind("<Configure>", lambda e: self.gambar_hero())
        hero.bind("<Button-1>", lambda e: self.hasil_cari("Promo"))
        self.after(4000, lambda: self.putar(hero))

        self.banner_meterai()
        self.preorder()
        self.kategori_terlaris()
        self.section("Year End Sale", SALE, lambda: self.hasil_cari("Promo"))
        self.section("Buku Terlaris", BUKU, lambda: self.hasil_cari("Buku"))
        self.section("Rekomendasi Brand Pilihan", BRAND, lambda: self.hasil_cari("Stationery"),
                     self.banner_brand)
        self.footer()

    def gambar_hero(self):
        cv = self.hero
        if not cv.winfo_exists():
            return
        cv.delete("all")
        W, H = max(cv.winfo_width(), 800), 380
        s = SLIDES[self.ban_i % len(SLIDES)]
        gap = 16
        mw = int(W * 0.64)
        rx = mw + gap
        rw = W - rx
        rh = (H - gap) // 2
        # banner utama
        rounded(cv, 0, 0, mw, H, 22, fill=s["bg"], outline=s["bg"])
        cv.create_oval(24, H - 215, 234, H - 25, fill=s["hijau"], outline="")
        cv.create_text(129, H - 120, text=s["emoji"], font=(FONT, 70))
        cx = int(mw * 0.40)
        cv.create_text(cx, 36, text=s["kicker"], anchor="w", fill=MERAH, font=(FONT, 13, "bold"))
        cv.create_text(cx, 78, text=s["atas"], anchor="w", fill=s["hijau"], font=(FONT, 20, "bold"))
        cv.create_text(cx, 140, text=s["besar"], anchor="w", fill=s["hijau"], font=(FONT, 60, "bold"))
        cv.create_text(cx, 198, text=s["bawah"], anchor="w", fill=s["hijau"], font=(FONT, 14, "bold"))
        n = len(s["chips"])
        cw = (mw - cx - 24 - (n - 1) * 8) // n
        for i, t in enumerate(s["chips"]):
            x1 = cx + i * (cw + 8)
            rounded(cv, x1, 226, x1 + cw, 286, 10, fill=MERAH, outline=MERAH)
            cv.create_text(x1 + cw // 2, 256, text=t, fill="white", font=(FONT, 8, "bold"),
                           width=cw - 10, justify="center")
        if s["tgl"]:
            cv.create_text(cx, 314, text=s["tgl"], anchor="w", fill=s["hijau"], font=(FONT, 12, "bold"))
        for i in range(len(SLIDES)):
            x = cx + 6 + i * 16
            cv.create_oval(x - 5, H - 26, x + 5, H - 16, outline="#444",
                           fill="#333" if i == self.ban_i % len(SLIDES) else "")
        rounded(cv, mw - 150, H - 52, mw - 16, H - 14, 19, fill="#1F2937", outline="#1F2937")
        cv.create_text(mw - 83, H - 33, text="Semua Promo", fill="white", font=(FONT, 10, "bold"))
        # kanan atas (Pantone)
        rounded(cv, rx, 0, W, rh, 20, fill="white", outline=GARIS)
        cv.create_text(rx + 22, 22, text="PANTONE\nSPECIAL\nOFFER\n15% OFF", anchor="nw", fill="#222",
                       font=(FONT, 17, "bold"))
        cv.create_text(rx + 22, rh - 18, text="Temukan PANTONE pilihanmu di Gramedia.com!",
                       anchor="w", fill=ABU, font=(FONT, 7))
        for i, cl in enumerate(("#F9A8D4", "#FDBA74", "#FDE047", "#86EFAC", "#7DD3FC")):
            x = rx + rw - 200 + i * 34
            rounded(cv, x, 24 + i * 10, x + 28, rh - 34, 8, fill=cl, outline=cl)
        # kanan bawah (e-book)
        y0 = rh + gap
        rounded(cv, rx, y0, W, H, 20, fill="#5B2CE0", outline="#5B2CE0")
        rounded(cv, rx + 16, y0 + 14, rx + 136, y0 + 40, 8, fill="#0EA5E9", outline="#0EA5E9")
        cv.create_text(rx + 76, y0 + 27, text="Special Offer", fill="white", font=(FONT, 9, "bold"))
        cv.create_text(rx + 16, y0 + 52, text="Cuma nambah 30k\nkamu bisa dapat", anchor="nw",
                       fill="white", font=(FONT, 11, "bold"))
        cv.create_text(rx + 16, y0 + 100, text="E-book", anchor="nw", fill="white", font=(FONT, 32, "bold"))
        cv.create_text(rx + 16, y0 + 150, text="buku-buku pilihan Gramedia!", anchor="nw",
                       fill="white", font=(FONT, 9))
        cv.create_text(rx + rw - 70, y0 + rh // 2 + 10, text="📖", font=(FONT, 48))

    def putar(self, cv):
        if not cv.winfo_exists():
            return
        self.ban_i += 1
        self.gambar_hero()
        self.after(4000, lambda: self.putar(cv))

    def banner_meterai(self):
        cv = tk.Canvas(self.page, height=240, bg="white", highlightthickness=0, cursor="hand2")
        cv.pack(fill="x", padx=60, pady=(22, 4))

        def gambar(e=None):
            cv.delete("all")
            W, H = max(cv.winfo_width(), 800), 240
            rounded(cv, 0, 0, W, H, 40, fill="#3E7CD0", outline="#3E7CD0")
            teks = "Beli & Pasang\ne-Meterai Resmi\nCukup Drag & Drop\ndi Gramedia.com"
            cv.create_text(64, H // 2 + 2, text=teks, anchor="w", fill="#10256B", font=(FONT, 20, "bold"))
            cv.create_text(62, H // 2, text=teks, anchor="w", fill="white", font=(FONT, 20, "bold"))
            px = W // 2
            rounded(cv, px - 85, 14, px + 85, H + 30, 26, fill="#E5E7EB", outline="#111", width=4)
            rounded(cv, px - 58, 44, px + 58, 150, 8, fill="white", outline="#EC4899", width=3)
            cv.create_text(px, 70, text="METERAI\nELEKTRONIK", fill="#EC4899", font=(FONT, 7, "bold"),
                           justify="center")
            cv.create_text(px, 118, text="10000", fill="#EC4899", font=(FONT, 18, "bold"))
            rounded(cv, px - 92, 172, px + 92, 208, 18, fill="#FBBF24", outline="#FBBF24")
            cv.create_text(px, 190, text="Beli e-Meterai Sekarang", fill="#10256B", font=(FONT, 10, "bold"))
            for i, t in enumerate(("100% Resmi & Aman", "Fitur Drag & Drop", "Proses Kilat", "Riwayat Tersimpan")):
                y = 30 + i * 48
                rounded(cv, W - 300, y, W - 50, y + 34, 17, fill="#4ADE80", outline="#4ADE80")
                cv.create_oval(W - 312, y - 2, W - 276, y + 36, fill="#FBBF24", outline="")
                cv.create_text(W - 294, y + 17, text="✔", fill="#10256B", font=(FONT, 12, "bold"))
                cv.create_text(W - 264, y + 17, text=t, anchor="w", fill="white", font=(FONT, 11, "bold"))

        cv.bind("<Configure>", gambar)
        cv.bind("<Button-1>", lambda e: messagebox.showinfo("e-Meterai", "Fitur e-Meterai (demo)"))

    # ---------- komponen section ----------
    def head(self, judul, aksi):
        hd = tk.Frame(self.page, bg="white")
        hd.pack(fill="x", padx=60, pady=(28, 10))
        tk.Label(hd, text=judul, bg="white", fg="#222", font=(FONT, 18, "bold")).pack(side="left")
        l = tk.Label(hd, text="Lihat semua", bg="white", fg=TEKS, font=(FONT, 10, "underline"), cursor="hand2")
        l.pack(side="right")
        l.bind("<Button-1>", lambda e: aksi())

    def hrow(self, tinggi, langkah, kiri=None):
        row = tk.Frame(self.page, bg="white")
        row.pack(fill="x", padx=60, pady=(0, 6))
        if kiri:
            kiri(row).pack(side="left", padx=(0, 12))
        box = tk.Frame(row, bg="white")
        box.pack(side="left", fill="x", expand=True)
        cv = tk.Canvas(box, height=tinggi, bg="white", highlightthickness=0, xscrollincrement=langkah)
        inner = tk.Frame(cv, bg="white")
        cv.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=(0, 0, inner.winfo_reqwidth(), tinggi)))
        cv.pack(fill="x", expand=True)
        for t, relx, anch, x, d in (("‹", 0, "w", 6, -1), ("›", 1, "e", -6, 1)):
            tk.Button(box, text=t, bg="white", fg=TEKS, relief="solid", bd=1, font=(FONT, 12, "bold"),
                      width=2, cursor="hand2",
                      command=lambda d=d: cv.xview_scroll(d, "units")).place(relx=relx, x=x, rely=0.45, anchor=anch)
        return inner

    def section(self, judul, items, aksi, kiri=None):
        self.head(judul, aksi)
        inner = self.hrow(318, 188, kiri)
        for p in items:
            self.kartu(inner, p).pack(side="left", padx=(0, 10))

    def banner_brand(self, parent):
        c = tk.Canvas(parent, width=250, height=316, bg="white", highlightthickness=0, cursor="hand2")
        rounded(c, 0, 0, 250, 316, 22, fill="#0B5D3B", outline="#0B5D3B")
        c.create_text(125, 34, text="Gramedia", fill="#FDE68A", font=(FONT, 12, "bold"))
        c.create_text(125, 88, text="YEAR\nEND\nSALE", fill="#FFD9A8", font=(FONT, 22, "bold"), justify="center")
        rounded(c, 20, 156, 230, 196, 18, fill="#12805A", outline="#FDE68A")
        c.create_text(125, 176, text="Rekomendasi\nBrand Pilihan", fill="white", font=(FONT, 9, "bold"),
                      justify="center")
        c.create_text(125, 260, text="👩", font=(FONT, 56))
        c.bind("<Button-1>", lambda e: self.hasil_cari("Stationery"))
        return c

    def preorder(self):
        self.head("Serba Pre-Order", lambda: self.hasil_cari("Buku"))
        inner = self.hrow(184, 382)
        for d in PREORDER:
            self.kartu_preorder(inner, d).pack(side="left", padx=(0, 12))

    def kartu_preorder(self, parent, d):
        bg, fg, judul, harga, tgl, desc, _, emo = d
        W, H = 370, 180
        c = tk.Canvas(parent, width=W, height=H, bg="white", highlightthickness=0, cursor="hand2")
        rounded(c, 0, 0, W, H, 16, fill=bg, outline=bg)
        c.create_text(16, 16, text="G  Gramedia.com", anchor="w", fill=fg, font=(FONT, 8, "bold"))
        rounded(c, 16, 30, 86, 48, 4, fill="#0EA5E9", outline="#0EA5E9")
        c.create_text(51, 39, text="Pre Order", fill="white", font=(FONT, 7, "bold"))
        c.create_text(16, 56, text=desc, anchor="nw", width=215, fill=fg, font=(FONT, 7, "bold"))
        c.create_text(16, 94, text=judul, anchor="nw", width=215, fill=fg, font=(FONT, 14, "bold"))
        c.create_text(16, H - 44, text=harga, anchor="w", fill="#FDE047", font=(FONT, 18, "bold"))
        c.create_text(16, H - 18, text=tgl, anchor="w", fill=fg, font=(FONT, 8))
        c.create_text(W - 70, H // 2, text=emo, font=(FONT, 56))
        c.bind("<Button-1>", lambda e: self.toast("Pre-Order (demo)"))
        return c

    def kategori_terlaris(self):
        self.head("Kategori Terlaris", lambda: self.hasil_cari("Semua"))
        kf = tk.Frame(self.page, bg="white")
        kf.pack(fill="x", padx=60)
        for nama, ikon in KATEGORI:
            c = tk.Canvas(kf, width=130, height=120, bg="white", highlightthickness=0, cursor="hand2")
            rounded(c, 1, 1, 129, 119, 18, fill=BIRU_MUDA, outline=BIRU_MUDA)
            c.create_text(65, 45, text=ikon, font=(FONT, 30))
            c.create_text(65, 92, text=nama, font=(FONT, 10, "bold"), fill=TEKS)
            c.bind("<Button-1>", lambda e, n=nama: self.hasil_cari(n))
            c.pack(side="left", padx=(0, 12))

    # ================= KARTU PRODUK =================
    def muat_foto(self, path):
        if not path or not PIL_OK:
            return None
        if path not in self.imgs:
            try:
                im = ImageOps.fit(Image.open(path).convert("RGB"), (158, 110))
                self.imgs[path] = ImageTk.PhotoImage(im)
            except Exception:
                return None
        return self.imgs[path]

    def kartu(self, parent, p):
        W, H = 178, 314
        c = tk.Canvas(parent, width=W, height=H, bg=parent.cget("bg"), highlightthickness=0)
        rounded(c, 1, 1, W - 1, H - 1, 16, fill="white", outline=GARIS)
        foto = self.muat_foto(p[7])
        if foto:
            c.create_image(10, 40, image=foto, anchor="nw")
        else:
            c.create_rectangle(10, 40, W - 10, 150, fill="#F7F7F7", outline="")
            c.create_text(W // 2, 82, text=p[6], font=(FONT, 36))
            c.create_rectangle(10, 124, W - 10, 150, fill=TEAL, outline="")
            c.create_text(18, 137, text="G  Gramedia", anchor="w", fill="white", font=(FONT, 7, "bold"))
            c.create_text(W - 16, 137, text=p[4].upper(), anchor="e", fill="white", font=(FONT, 8, "bold"))

        # ikon favorit & edit
        heart = c.create_text(W - 20, 20, text="♥" if id(p) in self.fav else "♡", font=(FONT, 15),
                              fill=MERAH if id(p) in self.fav else TEKS)
        edit = c.create_text(W - 48, 20, text="✎", font=(FONT, 11), fill=ABU)

        def toggle(e):
            if id(p) in self.fav:
                self.fav.discard(id(p))
            else:
                self.fav.add(id(p))
            on = id(p) in self.fav
            c.itemconfig(heart, text="♥" if on else "♡", fill=MERAH if on else TEKS)

        for it in (heart, edit):
            c.tag_bind(it, "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind(it, "<Leave>", lambda e: c.config(cursor=""))
        c.tag_bind(heart, "<Button-1>", toggle)
        c.tag_bind(edit, "<Button-1>", lambda e: self.edit(p))

        c.create_text(14, 164, text="★", anchor="w", fill="#FBBF24", font=(FONT, 9))
        c.create_text(28, 164, text=f"5.0  •  {p[5]}", anchor="w", fill=ABU, font=(FONT, 8))
        c.create_text(14, 182, text=p[1], anchor="w", fill=ABU, font=(FONT, 8))
        c.create_text(14, 194, text=textwrap.shorten(p[0], 44, placeholder="…"), anchor="nw",
                      width=W - 28, fill=TEKS, font=(FONT, 9))
        c.create_text(14, 246, text=rp(akhir(p)), anchor="w", fill=TEKS, font=(FONT, 12, "bold"))
        if p[3]:
            c.create_text(14, 268, text=rp(p[2]), anchor="w", fill=ABU, font=(FONT, 8, "overstrike"))
            rounded(c, W - 58, 259, W - 14, 277, 5, fill="#FDE8E8", outline="#FDE8E8")
            c.create_text(W - 36, 268, text=f"{p[3]}%", fill=MERAH, font=(FONT, 8, "bold"))
        btn = tk.Button(c, text="+ Keranjang", fg=BIRU, bg="white", relief="solid", bd=1,
                        font=(FONT, 9, "bold"), cursor="hand2", command=lambda: self.tambah(p))
        c.create_window(W // 2, H - 22, window=btn, width=W - 28, height=26)
        return c

    # ================= EDIT PRODUK =================
    def edit(self, p):
        if not self.user:
            messagebox.showinfo("Masuk dulu", "Silakan masuk untuk mengedit produk")
            return self.login(setelah=lambda: self.edit(p))
        d = self.dialog("Edit Produk", 380, 520)
        tk.Label(d, text="Edit Produk", font=(FONT, 16, "bold"), bg="white").pack(anchor="w", padx=25, pady=(18, 0))
        e = {k: self.field(d, k, val=v) for k, v in (("Nama Produk", p[0]), ("Penulis / Brand", p[1]),
                                                      ("Harga Normal", p[2]), ("Diskon (%)", p[3]))}
        foto = tk.StringVar(value=p[7] or "")
        tk.Label(d, textvariable=foto, fg=ABU, bg="white", wraplength=330, font=(FONT, 8)).pack(pady=(10, 0))

        def pilih():
            if not PIL_OK:
                return messagebox.showwarning(
                    "Pillow belum terinstall", "Jalankan: pip install pillow\nlalu buka ulang program.", parent=d)
            f = filedialog.askopenfilename(parent=d, filetypes=[("Gambar", "*.png *.jpg *.jpeg *.webp")])
            if f:
                foto.set(f)

        def simpan():
            try:
                nama, brand = e["Nama Produk"].get().strip(), e["Penulis / Brand"].get()
                harga, diskon = int(e["Harga Normal"].get()), int(e["Diskon (%)"].get())
            except ValueError:
                return messagebox.showerror("Error", "Harga dan diskon harus angka", parent=d)
            if not nama or harga <= 0 or not 0 <= diskon <= 100:
                return messagebox.showerror("Error", "Nama wajib diisi, harga > 0, diskon 0-100", parent=d)
            f = foto.get()
            if f and os.path.exists(f) and os.path.dirname(os.path.abspath(f)) != FOTO_DIR:
                os.makedirs(FOTO_DIR, exist_ok=True)
                idx = next(i for i, x in enumerate(SEMUA) if x is p)
                tujuan = os.path.join(FOTO_DIR, f"{idx}_{os.path.basename(f)}")
                shutil.copy(f, tujuan)
                f = tujuan
            p[0], p[1], p[2], p[3], p[7] = nama, brand, harga, diskon, f or None
            simpan_data(self)
            d.destroy()
            self.view()
            self.toast("Produk berhasil diperbarui")

        tk.Button(d, text="📁 Pilih Foto", bd=1, relief="solid", bg="white", command=pilih).pack(pady=8)
        self.tombol(d, "Simpan", simpan)

    # ================= PENCARIAN / KATEGORI =================
    def hasil_cari(self, kat=None):
        self.view = lambda: self.hasil_cari(kat)
        if kat == "Promo":
            hasil, judul = [p for p in SEMUA if p[3] > 0], "Promo"
        elif kat == "Semua":
            hasil, judul = list(SEMUA), "Semua Produk"
        elif kat:
            hasil, judul = [p for p in SEMUA if p[4] == PETA.get(kat, kat)], kat
        else:
            kw = self.cari.get().strip().lower()
            kw = "" if kw == PH.lower() else kw
            toks = kw.split()

            def teks(p):
                return (p[0] + " " + p[1]).lower()

            hasil = [p for p in SEMUA if all(t in teks(p) for t in toks)]
            if not hasil and toks:
                hasil = [p for p in SEMUA if any(len(t) >= 3 and t in teks(p) for t in toks)]
            judul = f'"{kw}"' if kw else "Semua Produk"
        self.bersih()
        bc = tk.Label(self.page, text=f"Beranda  ›  {judul}", bg="white", fg=BIRU, font=(FONT, 9),
                      cursor="hand2")
        bc.pack(anchor="w", padx=60, pady=(18, 0))
        bc.bind("<Button-1>", lambda e: self.home())
        tk.Label(self.page, text=judul, bg="white", font=(FONT, 20, "bold")).pack(anchor="w", padx=60)
        tk.Label(self.page, text=f"{len(hasil)} produk ditemukan", bg="white", fg=ABU,
                 font=(FONT, 9)).pack(anchor="w", padx=60)
        g = tk.Frame(self.page, bg="white")
        g.pack(fill="x", padx=54, pady=12)
        if not hasil:
            tk.Label(g, text="😕\nProduk tidak ditemukan", bg="white", fg=ABU,
                     font=(FONT, 14), pady=60).pack()
        for i, p in enumerate(hasil):
            self.kartu(g, p).grid(row=i // 6, column=i % 6, padx=6, pady=6)
        self.footer()

    # ================= FOOTER =================
    def footer(self):
        tk.Frame(self.page, bg=GARIS, height=1).pack(fill="x", pady=(36, 0))
        f = tk.Frame(self.page, bg="white")
        f.pack(fill="x", padx=60, pady=20)
        k = tk.Frame(f, bg="white")
        k.grid(row=0, column=0, sticky="nw", padx=(0, 60))
        tk.Label(k, text="Gramedia.com", fg="#12295E", bg="white", font=(FONT, 18, "bold")).pack(anchor="w")
        tk.Label(k, text="Toko buku online terbesar, terlengkap\ndan terpercaya di Indonesia", justify="left",
                 bg="white", fg=ABU, font=(FONT, 9)).pack(anchor="w", pady=6)
        kol = {"Produk Gramedia": ["Gramedia Affiliate", "Mitra Gramedia"],
               "Informasi Berbelanja": ["Berbelanja", "Pembayaran", "Pengiriman"],
               "Tentang Gramedia": ["Tentang Kami", "Toko Kami"],
               "Lainnya": ["Blog", "Syarat & Ketentuan", "Kebijakan Privasi", "Hubungi Kami", "Kerja Sama"]}
        for i, (jd, isi) in enumerate(kol.items(), 1):
            c = tk.Frame(f, bg="white")
            c.grid(row=0, column=i, sticky="nw", padx=22)
            tk.Label(c, text=jd, bg="white", font=(FONT, 10, "bold")).pack(anchor="w", pady=(0, 6))
            for t in isi:
                tk.Label(c, text=t, bg="white", fg=ABU, font=(FONT, 9)).pack(anchor="w", pady=1)
        ap = tk.Frame(f, bg="white")
        ap.grid(row=0, column=5, sticky="nw", padx=22)
        tk.Label(ap, text="Aplikasi Seluler Kami", bg="white", font=(FONT, 10, "bold")).pack(anchor="w", pady=(0, 6))
        for t in ("  App Store  ", "  Google Play  "):
            tk.Label(ap, text=t, bg=TEKS, fg="white", font=(FONT, 9, "bold"), pady=5).pack(anchor="w", pady=2)
        tk.Label(ap, text="f   X   ◎   ♪", bg="white", fg=ABU, font=(FONT, 13)).pack(anchor="w", pady=8)
        tk.Label(self.page, text="© 2026 PT Gramedia Asri Media", bg="white", fg=ABU,
                 font=(FONT, 8)).pack(pady=(0, 25))

    # ================= KERANJANG =================
    def tambah(self, p):
        self.keranjang.setdefault(id(p), [p, 0])[1] += 1
        self.update_cart()
        self.toast("Produk ditambahkan ke keranjang")

    def update_cart(self):
        n = sum(v[1] for v in self.keranjang.values())
        if n:
            self.badge.config(text=n)
            self.badge.place(relx=1, x=-12, y=0)
        else:
            self.badge.place_forget()

    def total(self):
        return sum(akhir(p) * q for p, q in self.keranjang.values())

    def buka_keranjang(self):
        if not self.keranjang:
            return messagebox.showwarning("Keranjang", "Keranjang masih kosong")
        d = self.dialog("Keranjang Belanja", 680, 460)
        tk.Label(d, text="Keranjang Belanja", font=(FONT, 16, "bold"), bg="white").pack(anchor="w", padx=20, pady=12)
        cols = ("Produk", "Harga", "Qty", "Subtotal")
        tv = ttk.Treeview(d, columns=cols, show="headings", height=9)
        for c, wd in zip(cols, (310, 110, 50, 130)):
            tv.heading(c, text=c)
            tv.column(c, width=wd)
        tv.pack(fill="both", expand=True, padx=20)
        lbl = tk.Label(d, font=(FONT, 13, "bold"), fg=MERAH, bg="white")
        lbl.pack(pady=6)

        def isi(pilih=None):
            tv.delete(*tv.get_children())
            for k, (p, q) in self.keranjang.items():
                tv.insert("", "end", iid=str(k), values=(p[0], rp(akhir(p)), q, rp(akhir(p) * q)))
            if pilih in self.keranjang:
                tv.selection_set(str(pilih))
            lbl.config(text=f"Total: {rp(self.total())}")
            self.update_cart()

        def ubah(dl):
            s = tv.selection()
            if not s:
                return messagebox.showinfo("Keranjang", "Pilih produk dulu", parent=d)
            k = int(s[0])
            self.keranjang[k][1] += dl
            if self.keranjang[k][1] <= 0:
                del self.keranjang[k]
            if not self.keranjang:
                self.update_cart()
                d.destroy()
                return
            isi(k)

        def hapus():
            s = tv.selection()
            if not s:
                return messagebox.showinfo("Keranjang", "Pilih produk dulu", parent=d)
            del self.keranjang[int(s[0])]
            if not self.keranjang:
                self.update_cart()
                d.destroy()
                return
            isi()

        def lanjut():
            d.destroy()
            self.checkout()

        bf = tk.Frame(d, bg="white")
        bf.pack(pady=(0, 15))
        tk.Button(bf, text="+", width=3, command=lambda: ubah(1)).pack(side="left", padx=3)
        tk.Button(bf, text="-", width=3, command=lambda: ubah(-1)).pack(side="left", padx=3)
        tk.Button(bf, text="Hapus", command=hapus).pack(side="left", padx=3)
        tk.Button(bf, text="Checkout", bg=BIRU, fg="white", bd=0, font=(FONT, 10, "bold"),
                  padx=25, pady=4, command=lanjut).pack(side="left", padx=15)
        isi()

    # ================= CHECKOUT (ala Shopee) =================
    def checkout(self):
        if not self.keranjang:
            return
        if not self.user:
            messagebox.showinfo("Masuk dulu", "Silakan masuk atau daftar untuk melanjutkan checkout")
            return self.login(setelah=self.checkout)
        d = self.dialog("Checkout", 560, 680)
        bawah = tk.Frame(d, bg="white", highlightbackground=GARIS, highlightthickness=1)
        bawah.pack(side="bottom", fill="x")
        cv = tk.Canvas(d, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(d, orient="vertical", command=cv.yview)
        isi = tk.Frame(cv, bg=BG)
        cv.create_window((0, 0), window=isi, anchor="nw", width=525)
        isi.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.configure(yscrollcommand=sb.set)
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            d.bind(seq, lambda e: cv.yview_scroll(self.arah(e), "units"))
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        kirim = tk.StringVar(value="Reguler - JNE Reguler")
        bayar = tk.StringVar(value="BCA Virtual Account")
        kode = {"v": ""}
        lb = {}
        total_lbl = tk.Label(bawah, bg="white", fg=MERAH, font=(FONT, 14, "bold"))

        def hitung(*_):
            sub, ong, biaya = self.total(), PENGIRIMAN[kirim.get()][0], BIAYA[bayar.get()]
            dis = diskon_voucher(kode["v"], sub, ong)
            tot = sub + ong + biaya - dis
            lb["Subtotal Produk"].config(text=rp(sub))
            lb["Subtotal Pengiriman"].config(text=rp(ong))
            lb["Biaya Layanan"].config(text=rp(biaya))
            lb["Diskon Voucher"].config(text="-" + rp(dis))
            lb["Total Pembayaran"].config(text=rp(tot))
            total_lbl.config(text=rp(tot))
            return tot, ong, biaya, dis

        def kotak(judul):
            f = tk.Frame(isi, bg="white", padx=14, pady=10)
            f.pack(fill="x", pady=(0, 8))
            tk.Label(f, text=judul, bg="white", font=(FONT, 11, "bold")).pack(anchor="w", pady=(0, 6))
            return f

        def radio(parent, teks, var, val):
            tk.Radiobutton(parent, text=teks, variable=var, value=val, bg="white", anchor="w",
                           activebackground="white", font=(FONT, 9), command=hitung).pack(fill="x")

        # 1. alamat
        f = kotak("📍 Alamat Pengiriman")
        e = {}
        for k, lbl in (("nama", "Nama Penerima"), ("hp", "No. HP"),
                       ("alamat", "Alamat Lengkap (jalan, kota, kode pos)")):
            tk.Label(f, text=lbl, bg="white", fg=ABU, font=(FONT, 9)).pack(anchor="w")
            e[k] = tk.Entry(f, font=(FONT, 10), relief="solid", bd=1)
            e[k].insert(0, self.alamat.get(k) or (self.user["nama"] if k == "nama" else ""))
            e[k].pack(fill="x", ipady=3, pady=(0, 6))

        # 2. produk
        f = kotak("🛍️ Produk Dipesan")
        for p, q in self.keranjang.values():
            r = tk.Frame(f, bg="white")
            r.pack(fill="x", pady=2)
            tk.Label(r, text=f"{p[0]}\n{rp(akhir(p))} x {q}", bg="white", justify="left", anchor="w",
                     wraplength=340, font=(FONT, 9)).pack(side="left")
            tk.Label(r, text=rp(akhir(p) * q), bg="white", font=(FONT, 10, "bold")).pack(side="right")
        tk.Label(f, text="Catatan untuk penjual (opsional)", bg="white", fg=ABU,
                 font=(FONT, 9)).pack(anchor="w", pady=(8, 0))
        catatan = tk.Entry(f, font=(FONT, 10), relief="solid", bd=1)
        catatan.pack(fill="x", ipady=3)

        # 3. pengiriman
        f = kotak("🚚 Opsi Pengiriman")
        for n, (h, est) in PENGIRIMAN.items():
            radio(f, f"{n}  -  {rp(h)}  (estimasi {est})", kirim, n)

        # 4. voucher
        f = kotak("🎟️ Voucher Gramedia")
        r = tk.Frame(f, bg="white")
        info_v = "Coba: GRAMEDIA10, HEMAT15, GRATISONGKIR"
        msg = tk.Label(f, text=info_v, bg="white", fg=ABU, font=(FONT, 8), wraplength=480, justify="left")
        ev = tk.Entry(r, font=(FONT, 10), relief="solid", bd=1)

        def pakai():
            k, sub = ev.get().strip().upper(), self.total()
            kode["v"] = ""
            if not k:
                msg.config(text=info_v, fg=ABU)
            elif k not in VOUCHER:
                msg.config(text="Kode voucher tidak valid", fg=MERAH)
            elif sub < VOUCHER[k][3]:
                msg.config(text="Belum memenuhi syarat: " + VOUCHER[k][4], fg=MERAH)
            else:
                kode["v"] = k
                msg.config(text="✔ " + VOUCHER[k][4], fg="#2E7D32")
            hitung()

        r.pack(fill="x")
        ev.pack(side="left", fill="x", expand=True, ipady=3)
        tk.Button(r, text="Pakai", bg=BIRU, fg="white", bd=0, padx=14, command=pakai).pack(side="right", padx=(6, 0))
        msg.pack(anchor="w", pady=(4, 0))

        # 5. pembayaran
        f = kotak("💳 Metode Pembayaran")
        for grup, daftar in PEMBAYARAN.items():
            tk.Label(f, text=grup, bg="white", fg=ABU, font=(FONT, 9, "bold")).pack(anchor="w", pady=(6, 0))
            for n, b in daftar:
                radio(f, n + (f"   (biaya layanan {rp(b)})" if b else "   (bebas biaya layanan)"), bayar, n)

        # 6. rincian
        f = kotak("🧾 Rincian Pembayaran")
        for k in ("Subtotal Produk", "Subtotal Pengiriman", "Biaya Layanan", "Diskon Voucher", "Total Pembayaran"):
            r = tk.Frame(f, bg="white")
            r.pack(fill="x", pady=1)
            tebal = k == "Total Pembayaran"
            tk.Label(r, text=k, bg="white", font=(FONT, 9, "bold" if tebal else "normal")).pack(side="left")
            lb[k] = tk.Label(r, bg="white", font=(FONT, 10 if tebal else 9, "bold" if tebal else "normal"),
                             fg=MERAH if tebal else TEKS)
            lb[k].pack(side="right")

        # bar bawah
        tk.Label(bawah, text="Total Pembayaran", bg="white", fg=ABU,
                 font=(FONT, 9)).pack(side="left", padx=(16, 6), pady=12)
        total_lbl.pack(side="left")

        def buat():
            if not all(e[k].get().strip() for k in e):
                return messagebox.showerror("Error", "Alamat pengiriman harus diisi lengkap", parent=d)
            self.alamat = {k: e[k].get().strip() for k in e}
            tot, ong, biaya, dis = hitung()
            now = datetime.now()
            cod = bayar.get().startswith("COD")
            pre = "8808" if "Virtual" in bayar.get() else "7001"
            o = {"no": f"GM{now:%y%m%d}{random.randint(1000, 9999)}", "tgl": now,
                 "batas": now + timedelta(hours=24),
                 "items": [(p[0], akhir(p), q) for p, q in self.keranjang.values()],
                 "sub": self.total(), "ongkir": ong, "kurir": kirim.get(), "biaya": biaya,
                 "diskon": dis, "total": tot, "bayar": bayar.get(), "alamat": dict(self.alamat),
                 "catatan": catatan.get().strip(), "resi": "",
                 "kode": "" if cod else pre + str(random.randint(10 ** 11, 10 ** 12 - 1)),
                 "status": "Dikemas" if cod else "Belum Dibayar"}
            self.pesanan.insert(0, o)
            self.keranjang.clear()
            self.update_cart()
            simpan_data(self)
            d.destroy()
            if cod:
                self.detail_pesanan(o)
            else:
                self.halaman_bayar(o)

        tk.Button(bawah, text="Buat Pesanan", bg=BIRU, fg="white", bd=0, font=(FONT, 11, "bold"),
                  padx=22, pady=8, cursor="hand2", command=buat).pack(side="right", padx=16, pady=8)
        hitung()

    def halaman_bayar(self, o):
        d = self.dialog("Pembayaran", 420, 520)
        tk.Label(d, text="Selesaikan Pembayaran", font=(FONT, 16, "bold"), bg="white").pack(pady=(22, 4))
        tk.Label(d, text=f"Bayar sebelum {o['batas']:%d-%m-%Y %H:%M}", bg="white", fg=MERAH,
                 font=(FONT, 10)).pack()
        tk.Label(d, text=rp(o["total"]), bg="white", fg=MERAH, font=(FONT, 24, "bold")).pack(pady=12)
        tk.Label(d, text=o["bayar"], bg="white", fg=ABU, font=(FONT, 10)).pack()
        kd = tk.Frame(d, bg=BG, padx=20, pady=12)
        kd.pack(pady=10)
        tk.Label(kd, text="Nomor Virtual Account / Kode Bayar", bg=BG, fg=ABU, font=(FONT, 9)).pack()
        tk.Label(kd, text=o["kode"], bg=BG, font=("Consolas", 16, "bold")).pack()
        tk.Label(d, text=f"No. Pesanan: {o['no']}", bg="white", fg=ABU, font=(FONT, 9)).pack()

        def sudah():
            o["status"] = "Dikemas"
            simpan_data(self)
            d.destroy()
            self.toast("Pembayaran berhasil, pesanan dikemas")
            self.detail_pesanan(o)

        self.tombol(d, "Saya Sudah Bayar (Simulasi)", sudah)
        tk.Button(d, text="Bayar Nanti", bd=0, bg="white", fg=BIRU, cursor="hand2",
                  command=d.destroy).pack()

    # ================= PESANAN =================
    def struk(self, o):
        s = (f"No. Pesanan : {o['no']}\nTanggal     : {o['tgl']:%d-%m-%Y %H:%M}\n"
             f"Status      : {o['status']}\n")
        if o["resi"]:
            s += f"No. Resi    : {o['resi']}\n"
        s += "\nPRODUK\n"
        for n, h, q in o["items"]:
            s += f"- {n}\n  {rp(h)} x {q} = {rp(h * q)}\n"
        a = o["alamat"]
        s += (f"\nPenerima : {a['nama']} ({a['hp']})\nAlamat   : {a['alamat']}\n"
              f"Kurir    : {o['kurir']}\nBayar    : {o['bayar']}\n")
        if o["catatan"]:
            s += f"Catatan  : {o['catatan']}\n"
        s += (f"\nSubtotal Produk     : {rp(o['sub'])}\nSubtotal Pengiriman : {rp(o['ongkir'])}\n"
              f"Biaya Layanan       : {rp(o['biaya'])}\nDiskon Voucher      : -{rp(o['diskon'])}\n"
              f"TOTAL PEMBAYARAN    : {rp(o['total'])}")
        return s

    def detail_pesanan(self, o):
        d = self.dialog("Detail Pesanan", 520, 600)
        if o["status"] == "Dibatalkan":
            tk.Label(d, text="Pesanan Dibatalkan", fg=MERAH, bg="white", font=(FONT, 14, "bold")).pack(pady=14)
        else:
            i = ALUR.index(o["status"])
            tk.Label(d, text="  ›  ".join(("● " if k <= i else "○ ") + s for k, s in enumerate(ALUR)),
                     bg="white", fg=BIRU, font=(FONT, 10, "bold")).pack(pady=14)
        t = tk.Text(d, font=("Consolas", 9), relief="solid", bd=1, wrap="word", height=22)
        t.pack(fill="both", expand=True, padx=20)
        t.insert("1.0", self.struk(o))
        t.config(state="disabled")
        bf = tk.Frame(d, bg="white")
        bf.pack(pady=12)

        def ulang():
            simpan_data(self)
            d.destroy()
            self.detail_pesanan(o)

        def bayar_lagi():
            d.destroy()
            self.halaman_bayar(o)

        def maju():
            o["status"] = ALUR[ALUR.index(o["status"]) + 1]
            if o["status"] == "Dikirim":
                o["resi"] = "GMR" + str(random.randint(10 ** 9, 10 ** 10 - 1))
            ulang()

        def batal():
            if messagebox.askyesno("Batalkan", "Yakin batalkan pesanan ini?", parent=d):
                o["status"] = "Dibatalkan"
                ulang()

        if o["status"] == "Belum Dibayar":
            tk.Button(bf, text="Bayar Sekarang", bg=BIRU, fg="white", bd=0, padx=14, pady=5,
                      command=bayar_lagi).pack(side="left", padx=4)
        if o["status"] in ("Dikemas", "Dikirim"):
            tk.Button(bf, text="Lanjut Status (Simulasi)", bg=BIRU, fg="white", bd=0, padx=14, pady=5,
                      command=maju).pack(side="left", padx=4)
        if o["status"] in ("Belum Dibayar", "Dikemas"):
            tk.Button(bf, text="Batalkan", bd=1, relief="solid", bg="white", padx=14, pady=4,
                      command=batal).pack(side="left", padx=4)

    def lihat_pesanan(self):
        d = self.dialog("Pesanan Saya", 600, 420)
        tk.Label(d, text="Pesanan Saya", font=(FONT, 16, "bold"), bg="white").pack(anchor="w", padx=20, pady=12)
        cols = ("No. Pesanan", "Tanggal", "Total", "Status")
        tv = ttk.Treeview(d, columns=cols, show="headings", height=10)
        for c, wd in zip(cols, (150, 140, 130, 120)):
            tv.heading(c, text=c)
            tv.column(c, width=wd)
        tv.pack(fill="both", expand=True, padx=20)
        for o in self.pesanan:
            tv.insert("", "end", iid=o["no"],
                      values=(o["no"], f"{o['tgl']:%d-%m-%Y %H:%M}", rp(o["total"]), o["status"]))
        if not self.pesanan:
            tk.Label(d, text="Belum ada pesanan.", bg="white", fg=ABU).pack()

        def buka(e=None):
            s = tv.selection()
            if s:
                o = next(x for x in self.pesanan if x["no"] == s[0])
                d.destroy()
                self.detail_pesanan(o)

        tv.bind("<Double-1>", buka)
        tk.Button(d, text="Lihat Detail", bg=BIRU, fg="white", bd=0, padx=20, pady=5,
                  command=buka).pack(pady=12)


if __name__ == "__main__":
    Gramedia().mainloop()