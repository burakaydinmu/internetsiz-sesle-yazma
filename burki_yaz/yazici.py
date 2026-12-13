"""Yazıyı imlecin olduğu yere gönderir (Windows SendInput, Unicode). Panoya dokunmaz.

Her harf "Unicode tuş" olarak gider; klavye düzeni ne olursa olsun ı, İ, ş, ğ doğru çıkar.
Yeni satır Enter, sekme Tab tuşu olarak gönderilir.
"""
import ctypes
import time
from ctypes import wintypes

u32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

INPUT_KEYBOARD, KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 1, 0x2, 0x4
VK_BACK, VK_TAB, VK_RETURN, VK_SHIFT, VK_SPACE = 0x08, 0x09, 0x0D, 0x10, 0x20
DEGISTIRICILER = [0x10, 0x11, 0x12, 0x5B, 0x5C]        # Shift, Ctrl, Alt, sol Win, sağ Win
ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


u32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
u32.SendInput.restype = wintypes.UINT
u32.GetForegroundWindow.restype = wintypes.HWND
u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
k32.GetTickCount.restype = wintypes.DWORD


def _tus(vk=0, scan=0, bayrak=0):
    g = INPUT()
    g.type = INPUT_KEYBOARD
    g.u.ki = KEYBDINPUT(vk, scan, bayrak, 0, 0)
    return g


def _gonder(girdiler):
    if not girdiler:
        return 0
    dizi = (INPUT * len(girdiler))(*girdiler)
    return u32.SendInput(len(girdiler), dizi, ctypes.sizeof(INPUT))


def _bas_birak(vk, shift=False):
    g = []
    if shift:
        g.append(_tus(VK_SHIFT))
    g += [_tus(vk), _tus(vk, bayrak=KEYEVENTF_KEYUP)]
    if shift:
        g.append(_tus(VK_SHIFT, bayrak=KEYEVENTF_KEYUP))
    return g


def tuslar_kalksin(ek_tuslar=(), en_cok_sn=3.0):
    """Kısayolun tuşları (Ctrl, Shift…) gerçekten bırakılana kadar bekler.

    Beklemeden yazılırsa program harfleri kısayol sanar (Ctrl + harf). Süre dolarsa False döner.
    """
    bitis = time.time() + en_cok_sn
    while time.time() < bitis:
        if not any(u32.GetAsyncKeyState(vk) & 0x8000 for vk in list(DEGISTIRICILER) + list(ek_tuslar)):
            return True
        time.sleep(0.01)
    return False


YAVAS_SINIFLAR = ("Notepad",)        # hızlı gelen harfleri karıştıran programların pencere sınıfı


def on_sinif():
    tampon = ctypes.create_unicode_buffer(256)
    u32.GetClassNameW(u32.GetForegroundWindow(), tampon, 256)
    return tampon.value


def yaz(metin, yeni_satir="enter", parca=None, ara_sn=None):
    """Metni öndeki pencereye yazar; gönderilen tuş olayı sayısını döndürür.

    parca / ara_sn verilmezse öndeki programa göre seçilir: Windows 11 Not Defteri harfler hızlı gelince
    karıştırıyor (ölçüldü: harf arası 4 ms bozuk, 12 ms sağlam), ona harf harf ve 20 ms arayla yazılır;
    diğer programlara 24'er harf, 4 ms arayla.

    yeni_satir: "enter" (Word, Not Defteri, Excel) ya da "shift+enter" (Enter'ın mesajı gönderdiği sohbet kutuları).
    """
    yavas = on_sinif() in YAVAS_SINIFLAR
    if parca is None:
        parca = 1 if yavas else 24
    if ara_sn is None:
        ara_sn = 0.02 if yavas else 0.004
    toplam, sira = 0, []

    def bosalt():
        nonlocal toplam, sira
        if sira:
            toplam += _gonder(sira)
            sira = []
            time.sleep(ara_sn)

    for harf in metin.replace("\r\n", "\n"):
        if harf == "\n":
            bosalt()
            sira = _bas_birak(VK_RETURN, shift=(yeni_satir == "shift+enter"))
            bosalt()
            time.sleep(0.02)
        elif harf == "\t":
            bosalt()
            sira = _bas_birak(VK_TAB)
            bosalt()
            time.sleep(0.02)
        elif harf == " ":
            # Boşluk gerçek tuş olarak ve tek başına gider: Windows 11 Not Defteri, toplu gönderilen
            # "Unicode boşluk"tan sonraki harfleri bozuyor (ilk kelimeden sonrası boşluk / aynı harf oluyor).
            bosalt()
            sira = _bas_birak(VK_SPACE)
            bosalt()
        else:
            b = harf.encode("utf-16-le")
            for i in range(0, len(b), 2):                # BMP dışı harfler iki parça gider
                kod = int.from_bytes(b[i:i + 2], "little")
                sira.append(_tus(scan=kod, bayrak=KEYEVENTF_UNICODE))
                sira.append(_tus(scan=kod, bayrak=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
            if len(sira) >= parca * 2:
                bosalt()
    bosalt()
    return toplam


def geri_sil(adet):
    """Son yazılanı geri alır: adet kadar Backspace."""
    for i in range(0, adet, 20):
        g = []
        for _ in range(min(20, adet - i)):
            g += _bas_birak(VK_BACK)
        _gonder(g)
        time.sleep(0.004)


def on_pencere():
    """(pencere tanıtıcısı, başlık) — yazının gideceği pencere."""
    h = u32.GetForegroundWindow()
    tampon = ctypes.create_unicode_buffer(256)
    u32.GetWindowTextW(h, tampon, 256)
    return h, tampon.value


def bosta_sn():
    """Klavye / fareye en son dokunulalı kaç saniye oldu."""
    b = LASTINPUTINFO()
    b.cbSize = ctypes.sizeof(LASTINPUTINFO)
    u32.GetLastInputInfo(ctypes.byref(b))
    return ((k32.GetTickCount() - b.dwTime) & 0xFFFFFFFF) / 1000.0
