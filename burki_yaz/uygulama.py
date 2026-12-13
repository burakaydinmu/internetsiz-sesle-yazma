"""Burki Yaz: kısayola basılı tut, konuş, bırak; yazı imlecin olduğu yere yazılır. İnternetsiz, Türkçe.

  pythonw uygulama.py                 normal açılış (tepsi simgesi + küçük pencere)
Deneme seçenekleri (geliştirme):
  --sahte "metin"    ses modelini yüklemeden hep bu metni "duyar"
  --wav dosya        mikrofon yerine bu ses dosyasını kullanır
  --oto              hazır olunca bir tur yapar ve kapanır
  --kuru             yazıyı pencereye göndermez (yalnız günlüğe / --cikti dosyasına yazar)
  --cikti dosya      --oto turunun sonucunu JSON olarak yazar
  --model ad         ayarı geçici olarak ezer (base / small / medium)
Senaryo kipi (kayıtlı ses dosyalarıyla baştan sona deneme):
  --senaryo dosya    [{"wav": "...", "once": 1.5}, ...] adımlarını sırayla, GERÇEK SÜRESİNDE dinler gibi yapar, sonra kapanır
  --hedef "başlık"   yazıyı yalnız başlığında bu geçen pencere öndeyse gönderir (yanlış pencereye yazmasın)
  --olaylar dosya    senaryo olaylarının zamanlarını JSON olarak yazar
"""
import argparse
import ctypes
import json
import os
import queue
import sys
import threading
import time
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))

import metin as mt            # noqa: E402
import yazici                 # noqa: E402
from dinleyici import Dinleyici, giris_cihazlari, HZ     # noqa: E402
from kulak import MODELLER    # noqa: E402
from tepsi import TUSLAR, Tepsi, kisayol_coz, tus_basili, zaten_acik_mi   # noqa: E402

AD = "Burki Yaz"
VERI = Path(os.environ.get("BURKI_YAZ_VERI") or (Path(os.environ.get("APPDATA", str(KOK))) / "BurkiYaz"))
VARSAYILAN = {"model": "small", "kisayol": "Ctrl + Shift + Y", "mikrofon": None, "sona_bosluk": True,
              "komutlar_acik": True, "noktalama_komutlari": False, "yeni_satir": "enter", "izlek": 4,
              "metni_gunlukle": False}
KISAYOLLAR = ["Ctrl + Shift + Y", "Ctrl + Shift + D", "Ctrl + Shift + K", "Ctrl + Shift + Boşluk", "F9", "F8"]
LACIVERT, SARI, KIRMIZI, TURUNCU, YESIL, GRI = "#0d1a33", "#ffce2e", "#ef4444", "#f0884a", "#34d399", "#94a3b8"
DURUMLAR = {"yukleniyor": ("Ses modeli yükleniyor…", GRI), "hazir": ("Hazırım", SARI),
            "dinliyor": ("Dinliyorum…", KIRMIZI), "dusunuyor": ("Yazıya çeviriyorum…", TURUNCU),
            "konusuyor": ("Yazıyorum…", YESIL)}
u32 = ctypes.WinDLL("user32", use_last_error=True)


def ayar_oku():
    a = dict(VARSAYILAN)
    try:
        a.update(json.loads((VERI / "ayarlar.json").read_text(encoding="utf-8-sig")))
    except (OSError, ValueError):
        pass
    return a


def ayar_yaz(a):
    VERI.mkdir(parents=True, exist_ok=True)
    (VERI / "ayarlar.json").write_text(json.dumps(a, ensure_ascii=False, indent=2), encoding="utf-8")


class Uygulama:
    def __init__(self, sec):
        import customtkinter as ctk
        self.ctk, self.sec = ctk, sec
        self.ayar = ayar_oku()
        if sec.model:
            self.ayar["model"] = sec.model
        VERI.mkdir(parents=True, exist_ok=True)
        if not (VERI / "sozluk.txt").exists():
            (VERI / "sozluk.txt").write_text(mt.VARSAYILAN_SOZLUK, encoding="utf-8")
        if not (VERI / "komutlar.json").exists():
            (VERI / "komutlar.json").write_text(json.dumps(
                {"_aciklama": "söylenen: yazılan. \\n = Enter, \\t = Tab.", **mt.VARSAYILAN_KOMUTLAR},
                ensure_ascii=False, indent=2), encoding="utf-8")
        self.q, self.kulak, self.mesgul, self.son_harf, self.olaylar = queue.Queue(), None, False, 0, []
        self.dinleyici = Dinleyici(cihaz=self.ayar["mikrofon"])
        self.durum_adi = "yukleniyor"

        ctk.set_appearance_mode("dark")
        self.p = p = ctk.CTk()
        p.title(f"{AD} · sesle yazma")
        p.geometry("520x470")
        p.configure(fg_color=LACIVERT)
        try:
            p.iconbitmap(str(KOK / "simgeler" / "hazir.ico"))
        except Exception:
            pass
        p.protocol("WM_DELETE_WINDOW", p.withdraw)          # çarpı: tepsiye iner
        self._arayuz()
        self._gosterge_kur()

        menu = [("goster", "Pencereyi göster"), ("sozluk", "Sözlüğü aç"), None, ("cikis", "Çıkış")]
        simgeler = {a: KOK / "simgeler" / f"{a}.ico" for a in ("hazir", "dinliyor", "dusunuyor", "konusuyor", "yukleniyor")}
        self.tepsi = Tepsi(simgeler, AD, self.ayar["kisayol"], menu, lambda ad, veri=None: self.q.put((ad, veri)))
        self.tepsi.start()
        self.tepsi.hazir.wait(5)
        self.kisayol_yaz.configure(text=self._kisayol_yazisi())
        threading.Thread(target=self._kulak_yukle, daemon=True).start()
        p.after(50, self._kuyruk)

    # ------------------------------------------------------------ arayüz
    def _arayuz(self):
        ctk, p = self.ctk, self.p
        ust = ctk.CTkFrame(p, fg_color="transparent")
        ust.pack(fill="x", padx=18, pady=(16, 4))
        self.nokta = ctk.CTkLabel(ust, text="●", text_color=GRI, font=("Segoe UI", 30))
        self.nokta.pack(side="left")
        self.durum_yaz = ctk.CTkLabel(ust, text=DURUMLAR["yukleniyor"][0], font=("Segoe UI Semibold", 22))
        self.durum_yaz.pack(side="left", padx=10)
        self.seviye = ctk.CTkProgressBar(p, height=8, progress_color=KIRMIZI)
        self.seviye.set(0)
        self.seviye.pack(fill="x", padx=18, pady=(2, 8))
        self.kisayol_yaz = ctk.CTkLabel(p, text="", font=("Segoe UI", 15), text_color=SARI, justify="left")
        self.kisayol_yaz.pack(anchor="w", padx=18)
        ctk.CTkLabel(p, text="Son yazılan", font=("Segoe UI", 13), text_color=GRI).pack(anchor="w", padx=18, pady=(10, 0))
        self.son = ctk.CTkTextbox(p, height=110, font=("Segoe UI", 15), wrap="word")
        self.son.pack(fill="x", padx=18)
        self.son.configure(state="disabled")
        self.bilgi = ctk.CTkLabel(p, text="", font=("Segoe UI", 13), text_color=GRI)
        self.bilgi.pack(anchor="w", padx=18, pady=(2, 6))

        ayar = ctk.CTkFrame(p, fg_color="#132446")
        ayar.pack(fill="x", padx=18, pady=4)
        ayar.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(ayar, text="Model").grid(row=0, column=0, padx=10, pady=6, sticky="w")
        self.model_sec = ctk.CTkOptionMenu(ayar, values=[f"{k} · {v}" for k, v in MODELLER.items()], command=self._model_degis)
        self.model_sec.set(f"{self.ayar['model']} · {MODELLER.get(self.ayar['model'], '')}")
        self.model_sec.grid(row=0, column=1, padx=10, pady=6, sticky="ew")
        ctk.CTkLabel(ayar, text="Kısayol").grid(row=1, column=0, padx=10, pady=6, sticky="w")
        self.kisayol_sec = ctk.CTkOptionMenu(ayar, values=KISAYOLLAR, command=self._kisayol_degis)
        self.kisayol_sec.set(self.ayar["kisayol"])
        self.kisayol_sec.grid(row=1, column=1, padx=10, pady=6, sticky="ew")
        ctk.CTkLabel(ayar, text="Mikrofon").grid(row=2, column=0, padx=10, pady=6, sticky="w")
        self.cihazlar = giris_cihazlari()
        adlar = ["Windows varsayılanı"] + [ad for _, ad in self.cihazlar]
        self.mik_sec = ctk.CTkOptionMenu(ayar, values=adlar, command=self._mik_degis)
        secili = next((ad for no, ad in self.cihazlar if no == self.ayar["mikrofon"]), adlar[0])
        self.mik_sec.set(secili)
        self.mik_sec.grid(row=2, column=1, padx=10, pady=6, sticky="ew")

        alt = ctk.CTkFrame(p, fg_color="transparent")
        alt.pack(fill="x", padx=18, pady=8)
        ctk.CTkButton(alt, text="Sözlüğü aç", width=120, command=lambda: os.startfile(VERI / "sozluk.txt")).pack(side="left")
        ctk.CTkButton(alt, text="Sözlü komutlar", width=130, command=lambda: os.startfile(VERI / "komutlar.json")).pack(side="left", padx=8)
        ctk.CTkButton(alt, text="Çıkış", width=80, fg_color="#334155", command=self.kapat).pack(side="right")

    def _gosterge_kur(self):
        """Yazarken ekranın altında görünen küçük şerit. Odağı ALMAZ (yoksa yazı ona giderdi)."""
        import tkinter as tk
        g = self.g = tk.Toplevel(self.p)
        g.title("Burki Yaz gösterge")
        g.overrideredirect(True)
        g.attributes("-topmost", True)
        g.configure(bg=LACIVERT)
        self.g_yazi = tk.Label(g, text="", bg=LACIVERT, fg="white", font=("Segoe UI Semibold", 14), padx=18, pady=8)
        self.g_yazi.pack()
        g.update_idletasks()
        en, boy = 330, 44
        g.geometry(f"{en}x{boy}+{(g.winfo_screenwidth() - en) // 2}+{g.winfo_screenheight() - boy - 90}")
        g.update_idletasks()
        self.g_hwnd = u32.GetAncestor(g.winfo_id(), 2)
        get, sett = u32.GetWindowLongPtrW, u32.SetWindowLongPtrW
        get.restype, sett.restype = ctypes.c_ssize_t, ctypes.c_ssize_t
        get.argtypes = [ctypes.c_void_p, ctypes.c_int]
        sett.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        sett(self.g_hwnd, -20, get(self.g_hwnd, -20) | 0x08000000 | 0x80 | 0x8)   # NOACTIVATE | TOOLWINDOW | TOPMOST
        u32.ShowWindow(ctypes.c_void_p(self.g_hwnd), 0)

    def _kisayol_yazisi(self):
        return f"{self.tepsi.kisayol} tuşlarına BASILI TUT, konuş, bırak.\nKısa basarsan konuşman bitince kendi durur."

    # ------------------------------------------------------------ durum
    def durum(self, ad, ek=""):
        self.durum_adi = ad
        yazi, renk = DURUMLAR[ad]
        self.nokta.configure(text_color=renk)
        self.durum_yaz.configure(text=yazi)
        self.tepsi.durum(ad)
        if ad in ("dinliyor", "dusunuyor", "konusuyor"):
            self.g_yazi.configure(text="●  " + yazi, fg=renk)
            u32.ShowWindow(ctypes.c_void_p(self.g_hwnd), 4)            # SW_SHOWNOACTIVATE
        else:
            u32.ShowWindow(ctypes.c_void_p(self.g_hwnd), 0)
            self.seviye.set(0)
        if ek:
            self.bilgi.configure(text=ek)

    def _kuyruk(self):
        try:
            while True:
                ad, veri = self.q.get_nowait()
                self._olay(ad, veri)
        except queue.Empty:
            pass
        self.p.after(40, self._kuyruk)

    def _olay(self, ad, veri):
        if ad == "kisayol":
            self.tur_baslat()
        elif ad == "goster" or (ad == "menu" and veri == "goster"):
            self.p.deiconify()
            self.p.lift()
        elif ad == "menu" and veri == "sozluk":
            os.startfile(VERI / "sozluk.txt")
        elif ad == "menu" and veri == "cikis":
            self.kapat()
        elif ad == "kisayol_degisti":
            self.ayar["kisayol"] = veri[1]
            self.kisayol_sec.set(veri[1])
            self.kisayol_yaz.configure(text=self._kisayol_yazisi())
            self.bilgi.configure(text=f"{veri[0]} başka bir programda; {veri[1]} kullanılıyor.")
        elif ad == "kisayol_hatasi":
            self.bilgi.configure(text=f"Kısayol alınamadı: {veri}. Ayarlardan başka bir kısayol seç.")
        elif ad == "durum":
            self.durum(*veri)
        elif ad == "seviye":
            self.seviye.set(veri)
        elif ad == "son":
            self.son.configure(state="normal")
            self.son.delete("1.0", "end")
            self.son.insert("1.0", veri)
            self.son.configure(state="disabled")
        elif ad == "hazir":
            self.durum("hazir", veri)
            if self.sec.senaryo and not getattr(self, "_senaryo_basladi", False):
                self._senaryo_basladi = True
                threading.Thread(target=self._senaryo, daemon=True).start()
            elif self.sec.oto:
                self.p.after(300, self.tur_baslat)
        elif ad == "bitti_oto":
            self.p.after(300, self.kapat)

    # ------------------------------------------------------------ ayarlar
    def _model_degis(self, secim):
        boy = secim.split(" · ")[0]
        if boy != self.ayar["model"] and not self.mesgul:
            self.ayar["model"] = boy
            ayar_yaz(self.ayar)
            self.kulak = None
            self.durum("yukleniyor")
            threading.Thread(target=self._kulak_yukle, daemon=True).start()

    def _kisayol_degis(self, secim):
        self.ayar["kisayol"] = secim
        ayar_yaz(self.ayar)
        self.tepsi.kisayol_degistir(secim)
        self.p.after(200, lambda: self.kisayol_yaz.configure(text=self._kisayol_yazisi()))

    def _mik_degis(self, secim):
        self.ayar["mikrofon"] = next((no for no, ad in self.cihazlar if ad == secim), None)
        ayar_yaz(self.ayar)
        self.dinleyici.cihaz = self.ayar["mikrofon"]

    # ------------------------------------------------------------ iş
    def _kulak_yukle(self):
        t = time.time()
        try:
            if self.sec.sahte is not None:
                from kulak import SahteKulak
                self.kulak = SahteKulak(self.sec.sahte)
            else:
                from kulak import Kulak
                self.kulak = Kulak(self.ayar["model"], self.ayar["izlek"])
            self.yukleme_sn = round(time.time() - t, 1)
            self.q.put(("hazir", f"{self.kulak.ad} · {self.yukleme_sn} sn'de yüklendi · internet kullanılmıyor"))
        except Exception as e:
            self.q.put(("durum", ("yukleniyor", f"Ses modeli yüklenemedi: {e}")))

    def tur_baslat(self):
        if self.mesgul or self.kulak is None:
            return
        self.mesgul = True
        threading.Thread(target=self._tur, daemon=True).start()

    def _isaret(self, ad, **v):
        if self.sec.senaryo:
            self.olaylar.append({"t": round(time.time(), 3), "ad": ad, **v})

    def _senaryo(self):
        """Ekran kaydı: adımları sırayla oynatır. Her adımda ses dosyası gerçek süresi kadar 'dinlenir'."""
        adimlar = json.loads(Path(self.sec.senaryo).read_text(encoding="utf-8-sig"))
        self._isaret("hazir", model=getattr(self.kulak, "ad", ""), yukleme_sn=getattr(self, "yukleme_sn", None))
        for i, adim in enumerate(adimlar, start=1):
            time.sleep(float(adim.get("once", 1.5)))
            self.mesgul = True
            self._tur(wav=adim["wav"], gercek_sure=True, no=i)
        time.sleep(2.5)
        if self.sec.olaylar:
            Path(self.sec.olaylar).write_text(json.dumps(self.olaylar, ensure_ascii=False, indent=1), encoding="utf-8")
        self.q.put(("bitti_oto", None))

    def _tur(self, wav=None, gercek_sure=False, no=None):
        kayit = {"zaman": time.strftime("%Y-%m-%d %H:%M:%S"), "model": getattr(self.kulak, "ad", "")}
        wav = wav or self.sec.wav
        try:
            _, tus, tum_tuslar = kisayol_coz(self.tepsi.kisayol)
            if wav:
                from kulak import ses_dosyasi_oku
                self.q.put(("durum", ("dinliyor", "")))
                ses, neden = ses_dosyasi_oku(wav), "dosya"
                self._isaret("dinleme_basladi", no=no, wav=Path(wav).name, ses_sn=round(len(ses) / HZ, 2))
                if gercek_sure:                      # konuşma süresi kadar bekle; ses düzeyi çubuğu gerçek sesle oynasın
                    bas, blok = time.time(), HZ // 20
                    for k in range(0, len(ses), blok):
                        rms = float(np.sqrt(np.mean(ses[k:k + blok] ** 2) + 1e-12))
                        self.q.put(("seviye", min(1.0, rms * 12)))
                        time.sleep(max(0.0, bas + (k + blok) / HZ - time.time()))
                bitis = time.time()
                self._isaret("dinleme_bitti", no=no)
            elif self.sec.sahte is not None and self.sec.oto:
                ses, bitis, neden = np.zeros(HZ, dtype=np.float32), time.time(), "sahte"
            else:
                self.q.put(("durum", ("dinliyor", "")))
                ses, bitis, neden = self.dinleyici.dinle(seviye=lambda s: self.q.put(("seviye", s)),
                                                         tus_basili=lambda: tus_basili(tus))
            kayit["neden"] = neden
            if ses is None:
                self.q.put(("durum", ("hazir", "Ses duyulmadı; mikrofonu ve kısayolu kontrol et.")))
                return
            kayit["ses_sn"] = round(len(ses) / HZ, 2)
            self.q.put(("durum", ("dusunuyor", "")))
            ipucu_kelimeleri, duzeltmeler = mt.sozluk_oku(VERI / "sozluk.txt")
            t = time.time()
            komut_adlari = (list(mt.komutlari_oku(VERI / "komutlar.json")) + [mt.SIL_KOMUTLARI[0]]) if self.ayar["komutlar_acik"] else []
            ham = self.kulak.coz(ses, mt.ipucu_metni(ipucu_kelimeleri, komut_adlari))
            kayit["cozme_sn"] = round(time.time() - t, 2)
            if not ham:
                self.q.put(("durum", ("hazir", "Konuşma anlaşılmadı.")))
                return
            self.q.put(("durum", ("konusuyor", "")))
            if not self.sec.kuru:
                kayit["tuslar_kalkti"] = yazici.tuslar_kalksin(tum_tuslar)
                onde = yazici.on_pencere()[1]
                kayit["pencere"] = "kendi penceremiz" if onde.startswith(AD) else "başka pencere"
                if self.sec.hedef and self.sec.hedef.lower() not in onde.lower():
                    kayit["atlandi"] = "hedef pencere önde değil"
                    self._isaret("atlandi", no=no, neden=kayit["atlandi"], ham=ham)
                    self.q.put(("durum", ("hazir", "Hedef pencere önde değil; yazılmadı.")))
                    return
            if mt.sil_komutu_mu(ham):
                if not self.sec.kuru:
                    yazici.geri_sil(self.son_harf)
                kayit["komut"], yazilan, self.son_harf = "sil", "", 0
            else:
                komutlar = mt.komutlari_oku(VERI / "komutlar.json") if self.ayar["komutlar_acik"] else {}
                if self.ayar["noktalama_komutlari"]:
                    komutlar = {**komutlar, **mt.NOKTALAMA_KOMUTLARI}
                yazilan = mt.isle(ham, komutlar, duzeltmeler, self.ayar["sona_bosluk"])
                t = time.time()
                self._isaret("yazi_basladi", no=no, cozme_sn=kayit["cozme_sn"])
                if not self.sec.kuru:
                    yazici.yaz(yazilan, self.ayar["yeni_satir"])
                kayit["yazma_sn"] = round(time.time() - t, 3)
                self._isaret("yazi_bitti", no=no, ham=ham, yazilan=yazilan)
                self.son_harf = len(yazilan)
            kayit["gecikme_sn"] = round(time.time() - bitis, 2)       # konuşma bitti -> son harf yazıldı
            kayit["harf"], kayit["kelime"] = len(yazilan), len(yazilan.split())
            if self.ayar["metni_gunlukle"] or self.sec.cikti:
                kayit["ham"], kayit["yazilan"] = ham, yazilan
            self.q.put(("son", yazilan or "(son yazılan silindi)"))
            self.q.put(("durum", ("hazir", f"{kayit['ses_sn']} sn konuşma · {kayit['gecikme_sn']} sn'de yazıldı · {kayit['kelime']} kelime")))
        except Exception as e:
            kayit["hata"] = str(e)
            self.q.put(("durum", ("hazir", f"Hata: {e}")))
        finally:
            self.mesgul = False
            try:
                with open(VERI / "gunluk.jsonl", "a", encoding="utf-8") as f:
                    gunluk = {k: v for k, v in kayit.items() if k not in ("ham", "yazilan") or self.ayar["metni_gunlukle"]}
                    f.write(json.dumps(gunluk, ensure_ascii=False) + "\n")
                if self.sec.cikti:
                    kayit["kisayol"], kayit["kisayol_tamam"] = self.tepsi.kisayol, self.tepsi.kisayol_tamam
                    kayit["yukleme_sn"] = getattr(self, "yukleme_sn", None)
                    Path(self.sec.cikti).write_text(json.dumps(kayit, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError:
                pass
            if self.sec.oto and not self.sec.senaryo:
                self.q.put(("bitti_oto", None))

    def kapat(self):
        self.dinleyici.dur()
        self.tepsi.kapat()
        self.p.after(150, self.p.destroy)

    def calis(self):
        self.p.mainloop()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--sahte")
    a.add_argument("--wav")
    a.add_argument("--oto", action="store_true")
    a.add_argument("--kuru", action="store_true")
    a.add_argument("--cikti")
    a.add_argument("--model", choices=list(MODELLER))
    a.add_argument("--senaryo")
    a.add_argument("--hedef")
    a.add_argument("--olaylar")
    sec = a.parse_args()
    if zaten_acik_mi():
        return
    Uygulama(sec).calis()


if __name__ == "__main__":
    main()
