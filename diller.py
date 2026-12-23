"""Arayüz çevirileri. Sıra: tr, en, de, ru, fr, it"""
import ctypes
import locale
import os
from pathlib import Path

KODLAR = ["tr", "en", "de", "ru", "fr", "it"]
ADLAR = ["Türkçe", "English", "Deutsch", "Русский", "Français", "Italiano"]
M = """
baslik|İndirilenler Dedektifi|Downloads Detective|Download-Detektiv|Детектив загрузок|Détective des téléchargements|Detective dei download
toplam|Toplam boyut|Total size|Gesamtgröße|Общий размер|Taille totale|Dimensione totale
adet|Dosya sayısı|Number of files|Anzahl Dateien|Количество файлов|Nombre de fichiers|Numero di file
kopyayer|Kopyaların kapladığı yer|Space used by duplicates|Von Duplikaten belegt|Место, занятое копиями|Espace pris par les doublons|Spazio occupato dai duplicati
kopyalar|Kopyalar|Duplicates|Duplikate|Копии|Doublons|Duplicati
buyukler|En büyükler|Largest|Größte|Самые большие|Les plus gros|I più grandi
fazlalik|Fazlalık|Extra copy|Überzählig|Лишняя копия|En trop|Copia in più
kalacak|Kalacak olan|Will be kept|Bleibt erhalten|Останется|Conservé|Da tenere
boyut|Boyut|Size|Größe|Размер|Taille|Dimensione
dosya|Dosya|File|Datei|Файл|Fichier|File
sec|Klasör seç|Choose folder|Ordner wählen|Выбрать папку|Choisir un dossier|Scegli cartella
tara|Yeniden tara|Rescan|Neu scannen|Сканировать снова|Analyser à nouveau|Ripeti scansione
tumu|Tümünü seç / bırak|Select all / none|Alle / keine wählen|Выбрать всё / снять|Tout / rien|Seleziona tutto / niente
cop|Çöpe gönder|Move to Recycle Bin|In den Papierkorb|В корзину|Mettre à la corbeille|Sposta nel Cestino
gerial|Geri al|Undo|Rückgängig|Отменить|Annuler|Annulla
toparla|Toparla|Organize|Aufräumen|Разложить|Ranger|Riordina
hata|Hata|Error|Fehler|Ошибка|Erreur|Errore
beklenmeyen|Beklenmeyen hata|Unexpected error|Unerwarteter Fehler|Непредвиденная ошибка|Erreur inattendue|Errore imprevisto
secimyok|Silmek istediklerini seç.|Select the files to delete.|Wähle die zu löschenden Dateien.|Выберите файлы для удаления.|Sélectionnez les fichiers à supprimer.|Seleziona i file da eliminare.
emin|Emin misin?|Are you sure?|Bist du sicher?|Вы уверены?|Confirmer ?|Sei sicuro?
copsoru|Çöpe gidecek dosya: {n} ({b})|Files to be moved to the Recycle Bin: {n} ({b})|Dateien für den Papierkorb: {n} ({b})|Файлов в корзину: {n} ({b})|Fichiers à mettre à la corbeille : {n} ({b})|File da spostare nel Cestino: {n} ({b})
dikkat|DİKKAT: Bunlar kopya değil, dosyaların kendisi.|WARNING: These are not copies but the files themselves.|ACHTUNG: Das sind keine Kopien, sondern die Dateien selbst.|ВНИМАНИЕ: это не копии, а сами файлы.|ATTENTION : ce ne sont pas des copies, mais les fichiers eux-mêmes.|ATTENZIONE: non sono copie, ma i file veri e propri.
gerisoru|Son toparlama geri alınsın mı?|Undo the last organization?|Letztes Aufräumen rückgängig machen?|Отменить последнюю сортировку?|Annuler le dernier rangement ?|Annullare l'ultimo riordino?
topsoru|Ana klasördeki dosyalar türlerine göre taşınsın mı?|Sort the files in the main folder by type?|Dateien im Hauptordner nach Typ sortieren?|Разложить файлы в главной папке по типам?|Trier par type les fichiers du dossier principal ?|Ordinare per tipo i file della cartella principale?
bitti|Bitti|Done|Fertig|Готово|Terminé|Fatto
islenen|İşlenen dosya: {n}|Files processed: {n}|Verarbeitete Dateien: {n}|Обработано файлов: {n}|Fichiers traités : {n}|File elaborati: {n}
windows|Silme yalnızca Windows'ta çalışır.|Deleting works on Windows only.|Löschen funktioniert nur unter Windows.|Удаление работает только в Windows.|La suppression ne fonctionne que sous Windows.|L'eliminazione funziona solo su Windows.
silinemedi|Silinemedi (hata kodu {n}).|Could not delete (error code {n}).|Löschen fehlgeschlagen (Fehlercode {n}).|Не удалось удалить (код ошибки {n}).|Suppression impossible (code {n}).|Impossibile eliminare (codice {n}).
Resimler|Resimler|Images|Bilder|Изображения|Images|Immagini
Videolar|Videolar|Videos|Videos|Видео|Vidéos|Video
Müzik|Müzik|Music|Musik|Музыка|Musique|Musica
Belgeler|Belgeler|Documents|Dokumente|Документы|Documents|Documenti
Arşivler|Arşivler|Archives|Archive|Архивы|Archives|Archivi
Programlar|Programlar|Programs|Programme|Программы|Programmes|Programmi
Diğer|Diğer|Other|Sonstiges|Другое|Autres|Altro
"""
SOZLUK = {p[0]: p[1:] for p in (s.split("|") for s in M.strip().splitlines())}
AYAR = ".dedektif_dil"
secili = "tr"


def yukle():
    """Kayıtlı dili, yoksa Windows dilini, o da yoksa İngilizceyi seçer."""
    global secili
    try:
        kod = (Path.home() / AYAR).read_text(encoding="utf-8").strip()
    except OSError:
        if os.name == "nt":
            kod = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "en")[:2]
        else:
            kod = (locale.getlocale()[0] or "en")[:2]
    secili = kod if kod in KODLAR else "en"


def kaydet(kod):
    global secili
    secili = kod
    try:
        (Path.home() / AYAR).write_text(kod, encoding="utf-8")
    except OSError:
        pass


def T(anahtar, **k):
    return SOZLUK[anahtar][KODLAR.index(secili)].format(**k)
