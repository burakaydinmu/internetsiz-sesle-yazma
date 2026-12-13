"""Yazıya çevrilen metni son hâline getirir: sözlü komutlar, kişisel sözlük.

Buradaki her şey saf metin işlemidir (ses modeli gerekmez); denemeleri `denemeler\\metin_denemesi.py`.
"""
import json
import re
from pathlib import Path

# söylenen -> yazılan. Kullanıcı kendi dosyasında (komutlar.json) değiştirir / ekler.
VARSAYILAN_KOMUTLAR = {
    "yeni satır": "\n",
    "yeni paragraf": "\n\n",
    "sonraki hücre": "\t",
}
# Kapalı gelir: açarsan bu kelimeleri yazı olarak yazamazsın (ses modeli noktalamayı zaten kendi koyuyor).
NOKTALAMA_KOMUTLARI = {"nokta": ".", "virgül": ",", "soru işareti": "?", "ünlem işareti": "!", "iki nokta": ":"}
SIL_KOMUTLARI = ("bunu sil", "şunu sil", "son yazdığını sil")

VARSAYILAN_SOZLUK = """# Burki Yaz · kişisel sözlük
# Her satıra bir kelime: ses modeline "bu kelimeler geçebilir" diye ipucu verilir.
#   AutoCAD
# Yanlış duyulanı düzeltmek için:  duyulan => doğrusu
#   oto ket => AutoCAD
"""


def tr_kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def tr_buyuk_harf(h):
    return {"i": "İ", "ı": "I"}.get(h, h.upper())


def _desen(soz):
    """Büyük / küçük harfe (Türkçe ı-I, i-İ dahil) bakmadan, tam kelime olarak eşleşen desen."""
    parcalar = []
    for h in soz.strip():
        if h == " ":
            parcalar.append(r"\s+")
        elif h.isalpha():
            k = tr_kucuk(h)
            parcalar.append("[" + re.escape(k) + re.escape(tr_buyuk_harf(k)) + "]")
        else:
            parcalar.append(re.escape(h))
    return r"(?<!\w)" + "".join(parcalar) + r"(?!\w)"


def sozluk_oku(yol):
    """sozluk.txt -> (ipucu kelimeleri, [(desen, doğrusu)])."""
    ipucu, duzeltme = [], []
    yol = Path(yol)
    if not yol.exists():
        return ipucu, duzeltme
    for satir in yol.read_text(encoding="utf-8-sig").splitlines():
        satir = satir.strip()
        if not satir or satir.startswith("#"):
            continue
        if "=>" in satir:
            duyulan, dogru = [x.strip() for x in satir.split("=>", 1)]
            if duyulan and dogru:
                duzeltme.append((re.compile(_desen(duyulan)), dogru))
                if dogru not in ipucu:
                    ipucu.append(dogru)
        elif satir not in ipucu:
            ipucu.append(satir)
    return ipucu, duzeltme


def ipucu_metni(kelimeler, komutlar=()):
    """Ses modeline verilen ipucu cümlesi (boşsa None).

    Sözlü komutların adları da ipucuna girer: ipucusuz "sonraki hücre" -> "SONLAKİ HÜCRE" çıkıyordu (ölçüldü).
    """
    parca = []
    if komutlar:
        parca.append("Komutlar: " + ", ".join(komutlar) + ".")
    if kelimeler:
        parca.append("Sözlük: " + ", ".join(kelimeler) + ".")
    return " ".join(parca) or None


def komutlari_oku(yol):
    yol = Path(yol)
    if yol.exists():
        try:
            veri = json.loads(yol.read_text(encoding="utf-8-sig"))
            return {str(k): str(v) for k, v in veri.items() if not str(k).startswith("_")}
        except (ValueError, AttributeError):
            pass
    return dict(VARSAYILAN_KOMUTLAR)


def sil_komutu_mu(metin):
    yalin = tr_kucuk(re.sub(r"[^\w\s]", "", metin)).strip()
    return yalin in SIL_KOMUTLARI


def isle(metin, komutlar=None, duzeltmeler=(), sona_bosluk=True):
    """Ham dökümü yazılacak metne çevirir."""
    m = " ".join(metin.split())
    for desen, dogru in duzeltmeler:
        m = desen.sub(dogru, m)
    komutlar = VARSAYILAN_KOMUTLAR if komutlar is None else komutlar
    # uzun komut önce ("yeni paragraf", "yeni satır"dan önce denensin diye uzunluğa göre)
    for soz in sorted(komutlar, key=len, reverse=True):
        karsilik = komutlar[soz]
        if karsilik in ("\n", "\n\n", "\t"):
            # komutun çevresindeki virgül / nokta komuta aittir: "bitti. Yeni satır. Şimdi" -> "bitti.\nŞimdi"
            m = re.sub(r"[ ,]*" + _desen(soz) + r"[ ,.;:!?]*", lambda _: karsilik, m)
        else:
            m = re.sub(r"[ ,]*" + _desen(soz) + r"[ ,.]*", lambda _: karsilik + " ", m)
    # satır başı / sekmeden sonra büyük harf, satır sonu boşluklarını at
    m = re.sub(r"[ ]+(?=[\n\t])", "", m)
    m = re.sub(r"(\n)([a-zçğıöşü])", lambda e: e.group(1) + tr_buyuk_harf(e.group(2)), m)
    m = re.sub(r"[ ]{2,}", " ", m).strip(" ")
    if sona_bosluk and m and not m.endswith(("\n", "\t")):
        m += " "
    return m
