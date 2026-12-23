"""İndirilenler Dedektifi: kopyaları ve yer kaplayanları bulur, klasörü toparlar."""
import ctypes
import hashlib
import os
import re
import threading
import traceback
from pathlib import Path

import diller
import toparla as t
from diller import T

ARKA, KART, YAZI, SOLUK, VURGU = "#0f1117", "#1a1d27", "#e8eaf0", "#8b90a0", "#7c6cff"
RENKLER = ["#7c6cff", "#ff6b8a", "#2dd4bf", "#fbbf24", "#60a5fa", "#a3e635", "#94a3b8"]


def boyut(n):
    for birim in ("B", "KB", "MB", "GB"):
        if n < 1024 or birim == "GB":
            return f"{n:.0f} {birim}" if birim == "B" else f"{n:.1f} {birim}"
        n /= 1024


def ozet(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


def dosyalar(klasor):
    """Ana klasör ve toparlanmış kategori klasörleri. Diğer alt klasörlere girilmez."""
    kok = Path(klasor)
    yerler = [kok] + [kok / k for k in [*t.KATEGORILER, "Diğer"] if (kok / k).is_dir() and not (kok / k).is_symlink()]
    for yer in yerler:
        for d in yer.iterdir():
            if (d.is_file() and not d.is_symlink() and not d.name.startswith((".", "~$"))
                    and d.suffix.lower() not in t.ATLA_UZANTI):
                yield d


def tara(klasor):
    """(tüm dosyalar [(yol, boyut)], kopyalar [(fazlalık, asıl, boyut)]) döndürür."""
    hepsi, gruplar = [], {}
    for d in dosyalar(klasor):
        try:
            b = d.stat().st_size
        except OSError:
            continue
        hepsi.append((d, b))
        gruplar.setdefault(b, []).append(d)
    kopyalar = []
    for b, grup in gruplar.items():
        if b == 0 or len(grup) < 2:
            continue
        ayni = {}
        for d in grup:
            try:
                ayni.setdefault(ozet(d), []).append(d)
            except OSError:
                pass
        for liste in ayni.values():
            # Asıl dosya: adında "(1)" olmayan, en eski olan
            liste.sort(key=lambda p: (bool(re.search(r"\(\d+\)$", p.stem)), p.stat().st_mtime, p.name))
            kopyalar += [(d, liste[0], b) for d in liste[1:]]
    hepsi.sort(key=lambda x: -x[1])
    kopyalar.sort(key=lambda x: -x[2])
    return hepsi, kopyalar


def cope_at(yollar):
    """Windows Geri Dönüşüm Kutusu'na gönderir. Kalıcı silinecekse Windows ayrıca sorar."""
    if os.name != "nt":
        raise OSError(T("windows"))
    from ctypes import wintypes

    class Islem(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", wintypes.WORD), ("iptal", wintypes.BOOL),
                    ("eslemeler", ctypes.c_void_p), ("baslik", wintypes.LPCWSTR)]

    liste = ctypes.create_unicode_buffer("\0".join(str(Path(y).resolve()) for y in yollar) + "\0\0")
    # 3 = sil; bayraklar: geri alınabilir | onay sorma | kalıcı silmeden önce uyar
    islem = Islem(None, 3, ctypes.cast(liste, wintypes.LPCWSTR), None, 0x40 | 0x10 | 0x4000)
    kod = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(islem))
    if kod:
        raise OSError(T("silinemedi", n=kod))


def arayuz(baslangic=None):
    """Dil değişirse açık klasörü döndürür, böylece pencere yeni dille yeniden açılır."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    if os.name == "nt":
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    diller.yukle()
    p = tk.Tk()
    tekrar = []
    p.title(T("baslik"))
    p.geometry("1150x720")

    def hata_yakala(tur, deger, iz):
        metin = "".join(traceback.format_exception(tur, deger, iz))
        (Path.home() / "dedektif-hata.txt").write_text(metin, encoding="utf-8")
        messagebox.showerror(T("beklenmeyen"), metin[-1500:])

    p.report_callback_exception = hata_yakala
    p.configure(bg=ARKA)
    s = ttk.Style()
    s.theme_use("clam")
    s.configure("Treeview", background=KART, fieldbackground=KART, foreground=YAZI, rowheight=30, borderwidth=0)
    s.configure("Treeview.Heading", background=ARKA, foreground=SOLUK, borderwidth=0)
    s.map("Treeview", background=[("selected", VURGU)])
    s.configure("TNotebook", background=ARKA, borderwidth=0)
    s.configure("TNotebook.Tab", background=KART, foreground=SOLUK, padding=(16, 8))
    s.map("TNotebook.Tab", background=[("selected", VURGU)], foreground=[("selected", "white")])

    klasor = tk.StringVar(value=baslangic or str(Path.home() / "Downloads"))
    veri = {"kopya": [], "hepsi": [], "mesgul": False}

    def yazi(ana, metin="", boy=10, renk=YAZI, **k):
        return tk.Label(ana, text=metin, bg=ana["bg"], fg=renk, font=("Segoe UI", boy), **k)

    def dugme(ana, metin, komut, renk=KART):
        b = tk.Button(ana, text=metin, command=komut, bg=renk, fg=YAZI, activebackground=VURGU,
                      activeforeground="white", relief="flat", padx=14, pady=7, cursor="hand2")
        b.pack(side="left", padx=(0, 8))
        return b

    ust = tk.Frame(p, bg=ARKA)
    ust.pack(fill="x", padx=20, pady=(16, 8))
    dil = ttk.Combobox(ust, values=diller.ADLAR, state="readonly", width=10)
    dil.current(diller.KODLAR.index(diller.secili))
    dil.pack(side="right", anchor="n")

    def dil_degis(e):
        if veri["mesgul"]:
            dil.current(diller.KODLAR.index(diller.secili))
            return
        diller.kaydet(diller.KODLAR[dil.current()])
        tekrar.append(klasor.get())
        p.destroy()

    dil.bind("<<ComboboxSelected>>", dil_degis)
    yazi(ust, "🕵️ " + T("baslik"), 18).pack(anchor="w")
    yazi(ust, boy=9, renk=SOLUK, textvariable=klasor).pack(anchor="w")

    kartlar = tk.Frame(p, bg=ARKA)
    kartlar.pack(fill="x", padx=20)
    sayilar = []
    for ad in (T("toplam"), T("adet"), T("kopyayer")):
        k = tk.Frame(kartlar, bg=KART, padx=16, pady=10)
        k.pack(side="left", fill="x", expand=True, padx=4)
        yazi(k, ad, 9, SOLUK).pack(anchor="w")
        sayilar.append(yazi(k, "…", 20))
        sayilar[-1].pack(anchor="w")

    grafik = tk.Canvas(p, height=80, bg=ARKA, highlightthickness=0)
    grafik.pack(fill="x", padx=24, pady=10)

    alt = tk.Frame(p, bg=ARKA)
    alt.pack(side="bottom", fill="x", padx=20, pady=12)

    sekmeler = ttk.Notebook(p)
    sekmeler.pack(fill="both", expand=True, padx=20)

    def tablo(baslik, sutunlar):
        tb = ttk.Treeview(sekmeler, columns=sutunlar, show="headings")
        for i, ad in enumerate(sutunlar):
            tb.heading(ad, text=ad)
            tb.column(ad, width=110 if ad == T("boyut") else 380, stretch=ad != T("boyut"))
        def tikla(e):
            satir = tb.identify_row(e.y)
            if satir:  # tıkla: seç, tekrar tıkla: bırak (Ctrl gerekmez)
                tb.selection_toggle(satir)
                return "break"

        for olay in ("<Button-1>", "<Double-Button-1>"):
            tb.bind(olay, tikla)
        sekmeler.add(tb, text=baslik)
        return tb

    kopya_tb = tablo(T("kopyalar"), (T("fazlalik"), T("kalacak"), T("boyut")))
    buyuk_tb = tablo(T("buyukler"), (T("dosya"), T("boyut")))

    def ciz():
        grafik.delete("all")
        toplam = {}
        for d, b in veri["hepsi"]:
            k = t.UZANTILAR.get(d.suffix.lower(), "Diğer")
            toplam[k] = toplam.get(k, 0) + b
        tum, x, en = sum(toplam.values()), 0, grafik.winfo_width()
        for i, (k, b) in enumerate(sorted(toplam.items(), key=lambda v: -v[1])):
            w = en * b / tum if tum else 0
            grafik.create_rectangle(x, 4, x + w, 30, fill=RENKLER[i], width=0)
            x += w
            sx, sy = (i % 4) * en / 4, 46 + (i // 4) * 22
            grafik.create_text(sx, sy, text=f"● {T(k)}  {boyut(b)}", fill=RENKLER[i], anchor="w")

    grafik.bind("<Configure>", lambda e: ciz())

    def yenile():
        veri.update(mesgul=True, hepsi=[], kopya=[])
        for tb in (kopya_tb, buyuk_tb):
            tb.delete(*tb.get_children())
        ciz()
        for s_ in sayilar:
            s_.config(text="…")
        sonuc = {}

        def is_parcasi():
            try:
                sonuc["tamam"] = tara(klasor.get())
            except OSError as e:
                sonuc["hata"] = str(e)

        is_ = threading.Thread(target=is_parcasi, daemon=True)
        is_.start()

        def bekle():
            if is_.is_alive():
                p.after(100, bekle)
                return
            veri["mesgul"] = False
            if "tamam" not in sonuc:
                messagebox.showerror(T("hata"), sonuc.get("hata", T("hata")))
                return
            hepsi, kopya = veri["hepsi"], veri["kopya"] = sonuc["tamam"]
            for i, (d, asil, b) in enumerate(kopya):
                kopya_tb.insert("", "end", iid=str(i), values=(d.name, asil.name, boyut(b)))
            for i, (d, b) in enumerate(hepsi[:100]):
                buyuk_tb.insert("", "end", iid=str(i), values=(d.name, boyut(b)))
            for s_, m in zip(sayilar, (boyut(sum(b for _, b in hepsi)), str(len(hepsi)),
                                       boyut(sum(k[2] for k in kopya)))):
                s_.config(text=m)
            ciz()

        bekle()

    def sil():
        if veri["mesgul"]:
            return
        if sekmeler.index("current") == 0:
            secim = kopya_tb.selection()
            adaylar = [veri["kopya"][int(i)] for i in secim]
        else:
            adaylar = [(veri["hepsi"][int(i)][0], None, veri["hepsi"][int(i)][1]) for i in buyuk_tb.selection()]
        if not adaylar:
            messagebox.showinfo(T("cop"), T("secimyok"))
            return
        soru = T("copsoru", n=len(adaylar), b=boyut(sum(x[2] for x in adaylar)))
        if sekmeler.index("current") == 1:
            soru += "\n\n" + T("dikkat")
        if not messagebox.askyesno(T("emin"), soru):
            return
        try:
            # Taramadan sonra değişmiş olabilir: kopyaları silmeden önce tekrar karşılaştır
            yollar = [d for d, asil, _ in adaylar if asil is None or ozet(d) == ozet(asil)]
            if yollar:
                cope_at(yollar)
        except OSError as e:
            messagebox.showerror(T("hata"), str(e))
        yenile()

    def tumunu_sec():
        tb = (kopya_tb, buyuk_tb)[sekmeler.index("current")]
        satirlar = tb.get_children()
        tb.selection_set(() if len(tb.selection()) == len(satirlar) else satirlar)

    def islem(islev, soru):
        if veri["mesgul"] or not messagebox.askyesno(T("emin"), soru):
            return
        try:
            sayi, hatalar = islev(klasor.get())
            messagebox.showinfo(T("bitti"), "\n".join([T("islenen", n=sayi), *hatalar[:10]]))
        except (OSError, ValueError) as e:
            messagebox.showerror(T("hata"), str(e))
        yenile()

    def sec():
        yol = not veri["mesgul"] and filedialog.askdirectory(initialdir=klasor.get())
        if yol:
            klasor.set(yol)
            yenile()

    dugme(alt, T("sec"), sec)
    dugme(alt, T("tara"), lambda: veri["mesgul"] or yenile())
    dugme(alt, "☑ " + T("tumu"), tumunu_sec)
    dugme(alt, "🗑 " + T("cop"), sil, "#b83253")
    dugme(alt, T("gerial"), lambda: islem(t.geri_al, T("gerisoru")))
    dugme(alt, "✨ " + T("toparla"), lambda: islem(t.toparla, T("topsoru")), VURGU)
    yenile()
    p.mainloop()
    return tekrar[0] if tekrar else None


def calistir():
    klasor = arayuz()
    while klasor:
        klasor = arayuz(klasor)


if __name__ == "__main__":
    calistir()
