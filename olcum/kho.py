"""Kelime hata oranı (KHO): söylenen metin ile yazılan metin arasındaki fark. Ek paket gerektirmez.

  python olcum/kho.py dogru.txt cikan.txt [esdeger.txt]     iki dosyayı satır satır kıyaslar
  esdeger.txt verilirse sayının rakamla yazılması ("1.250" = "bin iki yüz elli") hata sayılmaz.
KHO = (yanlış + eksik + fazla kelime) / doğru metindeki kelime sayısı.
İki sayım yapılır: "kelime" (noktalama ve büyük / küçük harf sayılmaz) ve "tam" (her şey sayılır).
"""
import re
import sys
from pathlib import Path


def tr_kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def kelimeler(metin, tam=False):
    if tam:
        return metin.split()
    return re.sub(r"[^\w\s']", " ", tr_kucuk(metin)).replace("'", "").split()


def esdeger_oku(yol):
    """esdeger.txt -> [(desen, söyleniş)]: "1.250 => bin iki yüz elli" gibi; sayının rakamla yazılması hata sayılmasın."""
    ciftler = []
    for satir in Path(yol).read_text(encoding="utf-8-sig").splitlines():
        satir = satir.strip()
        if satir and not satir.startswith("#") and "=>" in satir:
            a, b = [x.strip() for x in satir.split("=>", 1)]
            ciftler.append((a, b))
    ciftler.sort(key=lambda c: len(c[0]), reverse=True)
    return [(re.compile(r"(?<![\w%])" + re.escape(a) + r"(?!\w)", re.IGNORECASE), b) for a, b in ciftler]


def esdeger_uygula(metin, esdeger):
    for desen, soylenis in esdeger or ():
        metin = desen.sub(soylenis, metin)
    return metin


def fark(dogru, cikan):
    """(yanlış, eksik, fazla) kelime sayıları: en kısa düzenleme yolu."""
    n, m = len(dogru), len(cikan)
    t = [[None] * (m + 1) for _ in range(n + 1)]
    t[0][0] = (0, 0, 0, 0)
    for i in range(1, n + 1):
        t[i][0] = (i, 0, i, 0)
    for j in range(1, m + 1):
        t[0][j] = (j, 0, 0, j)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if dogru[i - 1] == cikan[j - 1]:
                t[i][j] = t[i - 1][j - 1]
                continue
            a, b, c = t[i - 1][j - 1], t[i - 1][j], t[i][j - 1]
            secenek = [(a[0] + 1, a[1] + 1, a[2], a[3]), (b[0] + 1, b[1], b[2] + 1, b[3]), (c[0] + 1, c[1], c[2], c[3] + 1)]
            t[i][j] = min(secenek)
    return t[n][m][1:]


def kho(dogru_metin, cikan_metin, tam=False):
    d, c = kelimeler(dogru_metin, tam), kelimeler(cikan_metin, tam)
    y, e, f = fark(d, c)
    return {"kelime": len(d), "yanlis": y, "eksik": e, "fazla": f, "hata": y + e + f,
            "oran": round(100 * (y + e + f) / max(1, len(d)), 1)}


def dosya_kiyasla(dogru_yol, cikan_yol, esdeger_yol=None):
    es = esdeger_oku(esdeger_yol) if esdeger_yol else []
    d = [s.strip() for s in Path(dogru_yol).read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    c = [esdeger_uygula(s.strip(), es) for s in Path(cikan_yol).read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    if len(d) != len(c):                       # satır sayısı tutmuyorsa tek parça kıyasla
        d, c = [" ".join(d)], [" ".join(c)]
    top = {"kelime": 0, "hata": 0, "tam_kelime": 0, "tam_hata": 0}
    for i, (a, b) in enumerate(zip(d, c), start=1):
        k, t = kho(a, b), kho(a, b, tam=True)
        top["kelime"] += k["kelime"]; top["hata"] += k["hata"]
        top["tam_kelime"] += t["kelime"]; top["tam_hata"] += t["hata"]
        print(f"{i:2d}. kelime {k['hata']}/{k['kelime']} · noktalama dahil {t['hata']}/{t['kelime']}\n    doğru: {a}\n    çıkan: {b}")
    print(f"TOPLAM  kelime hata oranı %{100 * top['hata'] / max(1, top['kelime']):.1f} ({top['hata']}/{top['kelime']})"
          f" · noktalama ve büyük harf dahil %{100 * top['tam_hata'] / max(1, top['tam_kelime']):.1f} ({top['tam_hata']}/{top['tam_kelime']})")
    return top


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        sys.exit(1)
    dosya_kiyasla(*sys.argv[1:])
