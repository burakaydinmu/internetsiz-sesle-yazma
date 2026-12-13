"""Yazı gönderme denemesi: kendi küçük penceresini açar, içine SendInput ile yazar, yazılanı geri okur.

  python denemeler/yazma_denemesi.py [--bosta 60]
Güvenlik: klavye / fare son --bosta saniyedir kullanılıyorsa HİÇBİR ŞEY göndermez (yazı yanlış pencereye gitmesin).
Gönderimden hemen önce öndeki pencerenin kendi penceresi olduğunu da denetler.
"""
import ctypes
import sys
import time
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "burki_yaz"))
import yazici

BOSTA = float(sys.argv[sys.argv.index("--bosta") + 1]) if "--bosta" in sys.argv else 60
METINLER = [
    "Şişli'deki ığdır ağacının gölgesinde çay içtik; öğle güneşi çok güzeldi. ",
    "Fiyat 1.250 ₺, artış %18 (geçen aya göre) – \"tamam\" mı? ",
    "Birinci satır.\nİkinci satır.\n\nYeni paragraf: ÇĞİÖŞÜ çğıöşü.",
    "a\tb\tc",
]
sonuc = {"durum": "başlamadı"}
if yazici.bosta_sn() < BOSTA:
    print(f"ATLANDI: bilgisayar kullanılıyor (boşta {yazici.bosta_sn():.0f} sn < {BOSTA:.0f} sn). Sonra yeniden dene.")
    sys.exit(2)

p = tk.Tk()
p.title("Burki Yaz deneme penceresi")
p.geometry("700x300+200+200")
kutu = tk.Text(p, font=("Segoe UI", 13), wrap="word")
kutu.pack(fill="both", expand=True)
u32 = ctypes.WinDLL("user32")
hatalar = []


def calis():
    p.lift(); p.attributes("-topmost", True); p.update()
    # Windows, arka plandaki programın öne geçmesini engeller; Alt'a bir kez dokunmak izni açar.
    u32.keybd_event(0x12, 0, 0, 0); u32.keybd_event(0x12, 0, 2, 0)
    u32.SetForegroundWindow(u32.GetAncestor(p.winfo_id(), 2))
    p.focus_force(); kutu.focus_force(); p.update()
    time.sleep(0.4)
    for m in METINLER:
        kutu.delete("1.0", "end"); p.update()
        if not yazici.on_pencere()[1].startswith("Burki Yaz deneme"):
            print("ATLANDI: deneme penceresi öne gelemedi (önde: başka pencere). Hiçbir şey gönderilmedi.")
            p.destroy(); sys.exit(2)
        t = time.time()
        yazici.yaz(m)
        bitis = time.time() + 3
        while time.time() < bitis:                       # tuş olayları işlensin
            p.update(); time.sleep(0.02)
            if kutu.get("1.0", "end-1c") == m:
                break
        cikan = kutu.get("1.0", "end-1c")
        ok = cikan == m
        if not ok:
            hatalar.append(m)
        print(("TAMAM " if ok else "HATA  ") + f"{len(m)} harf, {time.time() - t:.2f} sn: " + repr(cikan))
    # geri silme
    kutu.delete("1.0", "end"); p.update()
    yazici.yaz("kalsın silinecek"); yazici.geri_sil(len(" silinecek"))
    bitis = time.time() + 1.5
    while time.time() < bitis:
        p.update(); time.sleep(0.02)
    ok = kutu.get("1.0", "end-1c") == "kalsın"
    if not ok:
        hatalar.append("geri sil")
    print(("TAMAM " if ok else "HATA  ") + "geri silme: " + repr(kutu.get("1.0", "end-1c")))
    p.destroy()


p.after(300, calis)
p.mainloop()
print("SONUÇ:", "hepsi geçti" if not hatalar else f"{len(hatalar)} hata")
sys.exit(1 if hatalar else 0)
