"""Kulak: sesi yazıya çeviren yerel model (whisper). İnternet kullanmaz; ses bilgisayardan çıkmaz."""
import numpy as np

HZ = 16000
MODELLER = {"base": "hızlı (145 MB)", "small": "dengeli (484 MB)", "medium": "doğru, yavaş (1,5 GB)"}


class Kulak:
    def __init__(self, boy="small", izlek=4):
        import torch
        import whisper
        torch.set_num_threads(izlek)
        self.m = whisper.load_model(boy, device="cpu")
        self.ad = f"whisper {boy}"

    def coz(self, ses16k, ipucu=None):
        r = self.m.transcribe(ses16k.astype(np.float32), language="tr", fp16=False, temperature=0.0,
                              condition_on_previous_text=False, initial_prompt=ipucu)
        # "konuşma yok" dediği parçaları at: sessizlikte cümle uydurmasın
        parcalar = [p["text"] for p in r.get("segments", []) if p.get("no_speech_prob", 0.0) < 0.6]
        return " ".join("".join(parcalar).split())


class SahteKulak:
    """Deneme için: ses modelini yüklemeden hep aynı metni döndürür."""

    def __init__(self, metin):
        self.metin, self.ad = metin, "sahte"

    def coz(self, ses16k, ipucu=None):
        return self.metin


def ses_dosyasi_oku(yol):
    """wav / mp3 / flac -> 16 kHz tek kanal float32."""
    import soundfile as sf
    veri, hz = sf.read(str(yol), dtype="float32", always_2d=True)
    x = veri.mean(axis=1)
    if hz != HZ:
        n = int(round(len(x) * HZ / hz))
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x
