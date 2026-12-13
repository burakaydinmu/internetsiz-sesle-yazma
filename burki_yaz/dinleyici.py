"""Mikrofon: konuşma bitince kendi durur (sessizlik algılama) ya da tuş bırakılınca durur.

Sessizlik algılama ek model gerektirmez: ilk 0,3 saniyede ortam gürültüsü ölçülür, eşiğin üstü konuşma sayılır,
konuşmadan sonra ayarlanan süre kadar sessizlik olunca kayıt biter.
"""
import threading
import time

import numpy as np

HZ = 16000
BLOK = 480                    # 30 ms


class Dinleyici:
    def __init__(self, cihaz=None, sessizlik_sn=1.5, en_uzun_sn=120, ses_yok_sn=8):
        self.cihaz, self.sessizlik_sn, self.en_uzun_sn, self.ses_yok_sn = cihaz, sessizlik_sn, en_uzun_sn, ses_yok_sn
        self._dur = threading.Event()

    def dur(self):
        """Elle bitir (kısayola yeniden basıldı / tuş bırakıldı)."""
        self._dur.set()

    def dinle(self, seviye=None, tus_basili=None):
        """Kaydı döndürür: (ses dizisi ya da None, bitiş anı, neden).

        seviye(0..1): her blokta çağrılır (arayüzdeki çubuk için).
        tus_basili(): kısayolla açıldıysa verilir. 0,35 sn sonra tuş hâlâ basılıysa "basılı tut" kipi (tuş bırakılınca
        biter); değilse kendi kendine biter (sessizlik algılama).
        """
        import sounddevice as sd
        self._dur.clear()
        bloklar, rms_gecmis = [], []
        konusma_basladi, sessiz_blok, ust_ust = False, 0, 0
        esik = 0.012
        bas = time.time()
        neden = "sessizlik"
        basili_tut = None             # None: henüz karar verilmedi
        with sd.InputStream(samplerate=HZ, channels=1, dtype="float32", blocksize=BLOK, device=self.cihaz) as akis:
            while True:
                veri, _ = akis.read(BLOK)
                x = veri.reshape(-1).copy()
                bloklar.append(x)
                rms = float(np.sqrt(np.mean(x * x) + 1e-12))
                gecen = time.time() - bas
                if seviye:
                    seviye(min(1.0, rms * 12))
                if len(rms_gecmis) < 10:                     # ilk 0,3 sn: ortam gürültüsü
                    rms_gecmis.append(rms)
                    if len(rms_gecmis) == 10:
                        esik = min(0.05, max(0.012, float(np.percentile(rms_gecmis, 20)) * 3.0))
                if basili_tut is None and (tus_basili is None or gecen >= 0.35):
                    basili_tut = bool(tus_basili and tus_basili())
                if self._dur.is_set():
                    neden = "elle"
                    break
                if basili_tut is None:
                    pass
                elif basili_tut:
                    if not tus_basili():
                        neden = "tuş bırakıldı"
                        break
                else:
                    if rms > esik:
                        ust_ust += 1
                        sessiz_blok = 0
                        if ust_ust >= 3:
                            konusma_basladi = True
                    else:
                        ust_ust = 0
                        if konusma_basladi:
                            sessiz_blok += 1
                    if konusma_basladi and sessiz_blok * BLOK / HZ >= self.sessizlik_sn:
                        break
                    if not konusma_basladi and gecen > self.ses_yok_sn:
                        return None, time.time(), "ses duyulmadı"
                if gecen > self.en_uzun_sn:
                    neden = "en uzun süre"
                    break
        bitis = time.time()
        ses = np.concatenate(bloklar)
        if neden == "sessizlik":
            ses = ses[: max(HZ // 2, len(ses) - int((self.sessizlik_sn - 0.3) * HZ))]   # sondaki uzun sessizliği at
        if len(ses) < HZ * 0.4 or float(np.sqrt(np.mean(ses * ses))) < 0.003:
            return None, bitis, "ses duyulmadı"
        return ses, bitis, ("basılı tut · " if basili_tut else "") + neden


def giris_cihazlari():
    """[(numara, ad)]: yalnız varsayılan ses sürücüsündeki (MME) mikrofonlar, tekrarsız."""
    try:
        import sounddevice as sd
        varsayilan_api = sd.query_hostapis(sd.default.hostapi)["name"] if sd.default.hostapi is not None else None
        sonuc, goruldu = [], set()
        for i, c in enumerate(sd.query_devices()):
            if c["max_input_channels"] > 0 and sd.query_hostapis(c["hostapi"])["name"] == varsayilan_api:
                if c["name"] not in goruldu:
                    goruldu.add(c["name"])
                    sonuc.append((i, c["name"]))
        return sonuc
    except Exception:
        return []
