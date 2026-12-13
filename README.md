# Burki Yaz · internetsiz, ücretsiz, Türkçe sesle yazma

Kısayola **basılı tut**, konuş, bırak: söylediğin yazı imlecin olduğu yere yazılır.
Word, Excel, Not Defteri, tarayıcı… yazı yazabildiğin her pencerede çalışır.

- **İnternetsiz:** ses bilgisayarından çıkmaz; kurulumdan sonra internet gerekmez.
- **Ücretsiz ve açık kaynak:** MIT lisansı. Ses modeli OpenAI'nin açık kaynak `whisper` modelidir (MIT).
- **Türkçe:** noktalama ve büyük harfi model kendi koyar; ı, İ, ş, ğ klavye düzeninden bağımsız doğru yazılır.
- **Panona dokunmaz:** yazıyı yapıştırmaz, tuş olayı olarak gönderir.

## Kurulum (Windows 10 / 11)

1. Bu klasörü indir, istediğin yere çıkar.
2. `KUR.bat` dosyasına çift tıkla. Python yoksa sorar ve kurar; paketleri ve ses modelini indirir (diskte yaklaşık 1,5 GB).
3. Masaüstündeki **Burki Yaz** simgesine çift tıkla.

Önce ne yapacağını görmek istersen: `KUR.bat -Dene` (hiçbir şey indirmez).
Zayıf bilgisayarda: `KUR.bat -Model base`. En doğrusu (yavaş): `KUR.bat -Model medium`.

## Kullanım

1. İmleci yazacağın yere koy (Word sayfası, Excel hücresi, arama kutusu…).
2. **Ctrl + Shift + Y** tuşlarına basılı tut, konuş, bırak. Ekranın altında "Dinliyorum" şeridi çıkar.
3. Birkaç saniye sonra yazı imlecin olduğu yere yazılır.

Kısa basıp bırakırsan konuşman bitince (1,5 saniye sessizlik) kendi durur; uzun yazdırmalar için.
Kısayol başka bir programdaysa Burki Yaz boş olan bir yedeğe geçer ve penceresinde yazar; ayarlardan değiştirebilirsin.

### Sözlü komutlar

| Söyle | Olur |
|---|---|
| yeni satır | Enter |
| yeni paragraf | iki Enter |
| sonraki hücre | Tab (Excel'de yan hücre) |
| bunu sil (tek başına) | son yazdırdığını geri siler |

Penceredeki **Sözlü komutlar** düğmesi `komutlar.json` dosyasını açar; kendi komutunu ekleyebilirsin
(`"söylenen": "yazılan"`, `\n` = Enter, `\t` = Tab). "nokta", "virgül" gibi noktalama komutları kapalı gelir,
çünkü model noktalamayı kendi koyar; açmak için `ayarlar.json` içinde `"noktalama_komutlari": true`.

### Kişisel sözlük

**Sözlüğü aç** düğmesi `sozluk.txt` dosyasını açar. Her satıra bir kelime yaz (program adı, terim, özel ad):
model bu kelimeleri ipucu olarak alır. Yanlış duyulanı düzeltmek için `duyulan => doğrusu` yaz:

```
AutoCAD
SolidWorks
oto ket => AutoCAD
```

### Model seçimi

| Model | Boyut | Ne zaman |
|---|---|---|
| base | 145 MB | zayıf bilgisayar, kısa notlar |
| small | 484 MB | varsayılan |
| medium | 1,5 GB | en doğru; yavaş |

Kendi bilgisayarında hangisinin ne kadar sürdüğü pencerenin altında yazar ("… sn'de yazıldı").

## Bilmen gerekenler

- Yönetici olarak açılmış pencerelere yazamaz (Windows izin vermez).
- Sohbet kutularında Enter mesajı gönderir; "yeni satır" komutunun Shift + Enter göndermesi için
  `ayarlar.json` içinde `"yeni_satir": "shift+enter"`.
- Ses modeli sessizlikte ya da gürültüde nadiren olmayan bir cümle yazabilir; program "konuşma yok" dediği
  parçaları atar, ama yazdırdığını gözden geçir.
- Ayarlar, sözlük ve günlük: `%APPDATA%\BurkiYaz\`. Günlükte yalnız süreler tutulur, yazdırdığın metin tutulmaz.

## Ölçüm araçları

- `olcum\kho.py dogru.txt cikan.txt`: kelime hata oranı.
- `olcum\olc.py --ses <klasör> --dogru cumleler.txt --cikti <klasör>`: kayıtlı cümleleri her modelle çevirir, süre ve hata oranı tablosu verir.
- `denemeler\metin_denemesi.py`, `denemeler\yazma_denemesi.py`: ses modeli gerektirmeyen denemeler.

## Kaldırma

`KALDIR.bat`: kısayolları ve (sorarak) Python ortamını, ayarları siler.

## Dosyalar

| Dosya | İş |
|---|---|
| `burki_yaz\uygulama.py` | pencere, akış |
| `burki_yaz\kulak.py` | sesi yazıya çevirme (whisper) |
| `burki_yaz\dinleyici.py` | mikrofon, basılı tut / sessizlikte dur |
| `burki_yaz\metin.py` | sözlü komutlar, sözlük |
| `burki_yaz\yazici.py` | yazıyı imlece gönderme |
| `burki_yaz\tepsi.py` | tepsi simgesi, genel kısayol |

## Bilinen durum: Windows 11 Not Defteri
Yeni Not Defteri hızlı gelen harfleri karıştırıyor. Burki Yaz bunu tanır ve Not Defteri öndeyken harf harf, 20 ms arayla yazar (100 harf yaklaşık 2 saniye). Diğer programlarda yazı bir anda gelir.
