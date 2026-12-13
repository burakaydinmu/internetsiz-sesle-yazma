"""Metin işleme denemeleri (ses modeli gerekmez):  python denemeler/metin_denemesi.py"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "burki_yaz"))
import metin as mt

D = [(re.compile(mt._desen("oto ket")), "AutoCAD"), (re.compile(mt._desen("solid works")), "SolidWorks")]
DENEMELER = [
    ("Merhaba, nasılsın?", {}, "Merhaba, nasılsın? "),
    ("Rapor bitti. Yeni satır. şimdi gönderiyorum.", None, "Rapor bitti.\nŞimdi gönderiyorum. "),
    ("Rapor bitti, yeni satır, ikinci madde", None, "Rapor bitti\nİkinci madde "),
    ("Birinci bölüm. Yeni paragraf. ikinci bölüm.", None, "Birinci bölüm.\n\nİkinci bölüm. "),
    ("Bin iki yüz elli, sonraki hücre, yüzde on sekiz", None, "Bin iki yüz elli\tyüzde on sekiz "),
    ("YENİ SATIR", None, "\n"),
    ("Yeni satırlar ekledim.", None, "Yeni satırlar ekledim. "),
    ("Oto ket'te çizdim, Solid Works'e aktardım.", None, "AutoCAD'te çizdim, SolidWorks'e aktardım. "),
    ("ığdır   ve  İstanbul", None, "ığdır ve İstanbul "),
    ("Bitti nokta yeni satır", {**mt.VARSAYILAN_KOMUTLAR, **mt.NOKTALAMA_KOMUTLARI}, "Bitti.\n"),
]
hata = 0
for ham, komut, beklenen in DENEMELER:
    cikan = mt.isle(ham, komut, D)
    ok = cikan == beklenen
    hata += not ok
    print(("TAMAM " if ok else "HATA  ") + repr(ham) + " -> " + repr(cikan) + ("" if ok else "   beklenen " + repr(beklenen)))
for s, b in [("Bunu sil.", True), ("bunu sil", True), ("Bunu silme", False), ("Şunu sil!", True)]:
    ok = mt.sil_komutu_mu(s) == b
    hata += not ok
    print(("TAMAM " if ok else "HATA  ") + "sil komutu " + repr(s) + " -> " + str(mt.sil_komutu_mu(s)))
print(f"{len(DENEMELER) + 4 - hata}/{len(DENEMELER) + 4} geçti")
sys.exit(1 if hata else 0)
