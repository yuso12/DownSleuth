"""İndirilenler Toparlayıcı: dosyaları türlerine göre klasörlere ayırır, geri de alır."""
import json
import os
from pathlib import Path

KATEGORILER = {
    "Resimler": "jpg jpeg png gif webp bmp svg heic ico tif tiff",
    "Videolar": "mp4 mkv avi mov wmv webm flv m4v",
    "Müzik": "mp3 wav flac aac ogg m4a wma",
    "Belgeler": "pdf doc docx xls xlsx ppt pptx txt md csv odt rtf epub",
    "Arşivler": "zip rar 7z tar gz bz2 xz iso",
    "Programlar": "exe msi apk bat jar",
}
UZANTILAR = {"." + u: k for k, liste in KATEGORILER.items() for u in liste.split()}
GUNLUK = ".toparlayici_gecmis.json"
# Yarım inen dosyalara, kısayollara ve sistem dosyalarına dokunulmaz
ATLA_UZANTI = {".crdownload", ".part", ".partial", ".tmp", ".opdownload", ".download", ".lnk", ".url", ".ini"}


def planla(klasor):
    """Taşınacak (dosya, kategori) listesini döndürür; hiçbir şeyi değiştirmez."""
    kendisi = Path(__file__).resolve()
    plan = []
    for d in sorted(Path(klasor).iterdir(), key=lambda p: p.name.lower()):
        if not d.is_file() or d.is_symlink() or d.name.startswith((".", "~$")):
            continue
        if d.suffix.lower() in ATLA_UZANTI or d.resolve() == kendisi:
            continue
        plan.append((d, UZANTILAR.get(d.suffix.lower(), "Diğer")))
    return plan


def bos_isim(yol):
    """Aynı isim varsa 'ad (1).uzantı' yapar, böylece hiçbir dosyanın üstüne yazılmaz."""
    aday, n = yol, 1
    while aday.exists():
        aday = yol.with_name(f"{yol.stem} ({n}){yol.suffix}")
        n += 1
    return aday


def _oku(klasor):
    yol = Path(klasor) / GUNLUK
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else []


def _yaz(klasor, gecmis):
    yol = Path(klasor) / GUNLUK
    gecici = yol.with_name(GUNLUK + ".tmp")
    gecici.write_text(json.dumps(gecmis, ensure_ascii=False), encoding="utf-8")
    os.replace(gecici, yol)


def toparla(klasor):
    klasor = Path(klasor)
    gecmis, islem, hatalar, sayi = _oku(klasor), [], [], 0
    gecmis.append(islem)
    for dosya, kategori in planla(klasor):
        try:
            (klasor / kategori).mkdir(exist_ok=True)
            hedef = bos_isim(klasor / kategori / dosya.name)
            # Önce kaydet, sonra taşı: program yarıda kapanırsa da geri alınabilir
            islem.append([dosya.name, hedef.relative_to(klasor).as_posix()])
            _yaz(klasor, gecmis)
            try:
                dosya.rename(hedef)
                sayi += 1
            except OSError:
                islem.pop()
                _yaz(klasor, gecmis)
                raise
        except OSError as e:
            hatalar.append(f"{dosya.name}: {e.strerror}")
    if not islem:
        gecmis.pop()
        if gecmis:
            _yaz(klasor, gecmis)
    return sayi, hatalar


def geri_al(klasor):
    """Son toparlama işlemini geri alır."""
    klasor = Path(klasor)
    gecmis, kalan, hatalar, sayi = _oku(klasor), [], [], 0
    if not gecmis:
        return 0, []
    for eski, yeni in reversed(gecmis.pop()):
        kaynak = klasor / yeni
        if not kaynak.exists():
            continue
        try:
            kaynak.rename(bos_isim(klasor / eski))
            sayi += 1
        except OSError as e:
            kalan.append([eski, yeni])
            hatalar.append(f"{eski}: {e.strerror}")
    if kalan:
        gecmis.append(kalan[::-1])
    _yaz(klasor, gecmis)
    for k in [*KATEGORILER, "Diğer"]:  # boş kalan kategori klasörlerini sil
        try:
            (klasor / k).rmdir()
        except OSError:
            pass
    return sayi, hatalar


def arayuz():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    pencere = tk.Tk()
    pencere.title("İndirilenler Toparlayıcı")
    pencere.geometry("640x460")
    secili = tk.StringVar(value=str(Path.home() / "Downloads"))
    durum = tk.StringVar()

    ust = ttk.Frame(pencere, padding=8)
    ust.pack(fill="x")
    ttk.Entry(ust, textvariable=secili, state="readonly").pack(side="left", fill="x", expand=True)

    alt = ttk.Frame(pencere, padding=8)
    alt.pack(side="bottom", fill="x")
    tablo = ttk.Treeview(pencere, columns=("dosya", "hedef"), show="headings")
    tablo.heading("dosya", text="Dosya")
    tablo.heading("hedef", text="Gideceği klasör")
    tablo.column("dosya", width=450)
    tablo.column("hedef", width=150)
    kaydir = ttk.Scrollbar(pencere, command=tablo.yview)
    tablo.configure(yscrollcommand=kaydir.set)
    kaydir.pack(side="right", fill="y")
    tablo.pack(fill="both", expand=True)

    def yenile():
        tablo.delete(*tablo.get_children())
        try:
            plan = planla(secili.get())
        except OSError as e:
            durum.set(f"Klasör okunamadı: {e.strerror}")
            return
        for d, k in plan:
            tablo.insert("", "end", values=(d.name, k))
        durum.set(f"{len(plan)} dosya taşınacak")

    def sec():
        yol = filedialog.askdirectory(initialdir=secili.get())
        if yol:
            secili.set(yol)
            yenile()

    def calistir(islev, soru, sonuc):
        if not messagebox.askyesno("Emin misin?", soru):
            return
        try:
            sayi, hatalar = islev(secili.get())
        except (OSError, ValueError) as e:
            messagebox.showerror("Hata", str(e))
            return
        yenile()
        mesaj = f"{sayi} dosya {sonuc}."
        if hatalar:
            mesaj += "\n\nTaşınamayanlar:\n" + "\n".join(hatalar[:10])
        messagebox.showinfo("Bitti", mesaj)

    ttk.Button(ust, text="Klasör seç", command=sec).pack(side="left", padx=(8, 0))
    ttk.Label(alt, textvariable=durum).pack(side="left")
    ttk.Button(alt, text="Toparla", command=lambda: calistir(
        toparla, "Listedeki dosyalar klasörlere taşınsın mı?", "taşındı")).pack(side="right")
    ttk.Button(alt, text="Geri al", command=lambda: calistir(
        geri_al, "Son toparlama geri alınsın mı?", "geri alındı")).pack(side="right", padx=8)
    yenile()
    pencere.mainloop()


if __name__ == "__main__":
    arayuz()
