"""Model ölçümü: kayıtlı cümleleri her modelle yazıya çevirir; süre ve kelime hata oranını yazar.

  python olcum/olc.py --ses <klasör ya da tek dosya> --dogru cumleler.txt --cikti <klasör> [--model base small medium]
                      [--sozluk sozluk.txt] [--izlek 4]

--ses klasörse dosyalar ada göre sıralanır (1.mp3, 2.mp3 … → cumleler.txt satırları).
Tek dosyaysa cümleler sessizliklerden bölünür (cümle arası en az 1 sn boşluk).
AĞIR İŞ: modeller sırayla, tek tek yüklenir; aynı anda başka ağır iş çalıştırma.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "burki_yaz"))
sys.path.insert(0, str(KOK / "olcum"))
import metin as mt            # noqa: E402
from kho import esdeger_oku, esdeger_uygula, kho           # noqa: E402
from kulak import HZ, Kulak, ses_dosyasi_oku   # noqa: E402


def dogal_sira(yol):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", yol.name)]


def sessizlikten_bol(x, bosluk_sn=1.0, esik=0.01):
    """Tek dosyadaki cümleleri ayırır: en az bosluk_sn süren sessizlikler sınırdır."""
    blok = int(0.03 * HZ)
    rms = np.array([np.sqrt(np.mean(x[i:i + blok] ** 2)) for i in range(0, len(x) - blok, blok)])
    sesli = rms > max(esik, np.percentile(rms, 20) * 3)
    parcalar, bas, sessiz = [], None, 0
    for i, s in enumerate(sesli):
        if s:
            if bas is None:
                bas = i
            sessiz = 0
        elif bas is not None:
            sessiz += 1
            if sessiz * 0.03 >= bosluk_sn:
                parcalar.append((bas, i - sessiz + 1))
                bas, sessiz = None, 0
    if bas is not None:
        parcalar.append((bas, len(sesli)))
    pay = int(0.25 * HZ)
    return [x[max(0, a * blok - pay): min(len(x), b * blok + pay)] for a, b in parcalar if (b - a) * 0.03 > 0.4]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--ses", required=True)
    a.add_argument("--dogru", required=True)
    a.add_argument("--cikti", required=True)
    a.add_argument("--model", nargs="+", default=["base", "small", "medium"])
    a.add_argument("--sozluk")
    a.add_argument("--esdeger", help="sayı yazımı eşdeğerleri (kho.py)")
    a.add_argument("--izlek", type=int, default=4)
    s = a.parse_args()

    dogru = [x.strip() for x in Path(s.dogru).read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    ses_yol = Path(s.ses)
    if ses_yol.is_dir():
        dosyalar = sorted([p for p in ses_yol.iterdir() if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".flac", ".ogg")], key=dogal_sira)
        sesler = [ses_dosyasi_oku(p) for p in dosyalar]
    else:
        sesler = sessizlikten_bol(ses_dosyasi_oku(ses_yol))
    print(f"{len(sesler)} ses parçası, {len(dogru)} doğru cümle")
    if len(sesler) != len(dogru):
        print("UYARI: sayılar tutmuyor; kıyas tek parça yapılacak.")
    ipucu_kelimeleri, duzeltmeler = mt.sozluk_oku(s.sozluk) if s.sozluk else ([], [])
    ipucu = mt.ipucu_metni(ipucu_kelimeleri)
    es = esdeger_oku(s.esdeger) if s.esdeger else []
    cikti = Path(s.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    ek = "-sozluklu" if s.sozluk else ""

    ozet = []
    for boy in s.model:
        t = time.time()
        kulak = Kulak(boy, s.izlek)
        yukleme = time.time() - t
        satirlar, kayit = [], []
        for i, ses in enumerate(sesler):
            t = time.time()
            ham = kulak.coz(ses, ipucu)
            sure = time.time() - t
            yazilan = mt.isle(ham, {}, duzeltmeler, sona_bosluk=False)
            satirlar.append(yazilan)
            kayit.append({"no": i + 1, "ses_sn": round(len(ses) / HZ, 2), "cozme_sn": round(sure, 2), "ham": ham, "yazilan": yazilan})
            print(f"[{boy}] {i + 1:2d}. {len(ses) / HZ:5.1f} sn ses · {sure:5.1f} sn · {yazilan}")
        (cikti / f"{boy}{ek}.txt").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        kiyas = [esdeger_uygula(x, es) for x in satirlar]
        if len(satirlar) == len(dogru):
            k = [kho(d, c) for d, c in zip(dogru, kiyas)]
            tam = [kho(d, c, tam=True) for d, c in zip(dogru, kiyas)]
        else:
            k, tam = [kho(" ".join(dogru), " ".join(kiyas))], [kho(" ".join(dogru), " ".join(kiyas), tam=True)]
        o = {"model": boy, "sozluk": bool(s.sozluk), "yukleme_sn": round(yukleme, 1),
             "kelime": sum(x["kelime"] for x in k), "hata": sum(x["hata"] for x in k),
             "tam_hata": sum(x["hata"] for x in tam),
             "ses_sn": round(sum(x["ses_sn"] for x in kayit), 1), "cozme_sn": round(sum(x["cozme_sn"] for x in kayit), 1),
             "en_uzun_cozme_sn": max(x["cozme_sn"] for x in kayit), "cumleler": kayit}
        o["kho"] = round(100 * o["hata"] / max(1, o["kelime"]), 1)
        o["kho_tam"] = round(100 * o["tam_hata"] / max(1, o["kelime"]), 1)
        o["hiz"] = round(o["cozme_sn"] / max(0.1, o["ses_sn"]), 2)        # 1 sn ses kaç sn'de çözülüyor
        (cikti / f"{boy}{ek}.json").write_text(json.dumps(o, ensure_ascii=False, indent=2), encoding="utf-8")
        ozet.append(o)
        del kulak
    print("\nmodel   yükleme  hata oranı  noktalama dahil  1 sn ses için  en uzun bekleme")
    for o in ozet:
        print(f"{o['model']:7s} {o['yukleme_sn']:5.1f} sn   %{o['kho']:5.1f}      %{o['kho_tam']:5.1f}          {o['hiz']:.2f} sn       {o['en_uzun_cozme_sn']:.1f} sn")


if __name__ == "__main__":
    main()
