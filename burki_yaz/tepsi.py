"""Windows tepsi simgesi + genel kısayol (ek paket gerektirmez; yalnız ctypes).

Kendi iş parçacığında gizli bir pencere ve mesaj döngüsü çalıştırır. Olayları geri_cagir(ad, veri) ile bildirir:
  "kisayol"   kısayola basıldı (veri: None)
  "goster"    simgeye tıklandı / ikinci kopya açılmak istendi
  "menu"      menüden seçim (veri: komut adı)
"""
import ctypes
import threading
from ctypes import wintypes

u32 = ctypes.WinDLL("user32", use_last_error=True)
s32 = ctypes.WinDLL("shell32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

WM_DESTROY, WM_CLOSE, WM_COMMAND, WM_HOTKEY, WM_APP = 0x0002, 0x0010, 0x0111, 0x0312, 0x8000
WM_LBUTTONUP, WM_RBUTTONUP, WM_LBUTTONDBLCLK = 0x0202, 0x0205, 0x0203
WM_TEPSI, WM_GOSTER, WM_KISAYOL_DEGIS, WM_SIMGE = WM_APP + 1, WM_APP + 2, WM_APP + 3, WM_APP + 4
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
IMAGE_ICON, LR_LOADFROMFILE, LR_DEFAULTSIZE = 1, 0x10, 0x40
MF_STRING, MF_SEPARATOR = 0x0, 0x800
TPM_RIGHTBUTTON, TPM_RETURNCMD = 0x2, 0x100
SINIF = "BurkiYaz"

TUSLAR = {"Y": 0x59, "D": 0x44, "K": 0x4B, "Boşluk": 0x20, "F8": 0x77, "F9": 0x78, "F10": 0x79}
YEDEK_KISAYOLLAR = ["Ctrl + Shift + Y", "Ctrl + Shift + D", "Ctrl + Shift + K", "F9", "F8"]
DEGISTIRICI = {"Ctrl": MOD_CONTROL, "Alt": MOD_ALT, "Shift": MOD_SHIFT, "Win": MOD_WIN}
VK = {"Ctrl": 0x11, "Alt": 0x12, "Shift": 0x10, "Win": 0x5B}


def kisayol_coz(metin):
    """'Ctrl + Shift + Y' -> (değiştirici, tuş kodu, [tüm sanal tuşlar])."""
    parca = [p.strip() for p in metin.split("+")]
    mod, vks = 0, []
    for p in parca[:-1]:
        mod |= DEGISTIRICI[p]
        vks.append(VK[p])
    tus = TUSLAR[parca[-1]]
    return mod, tus, vks + [tus]


def tus_basili(vk):
    return bool(u32.GetAsyncKeyState(vk) & 0x8000)


class GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                ("szTip", ctypes.c_wchar * 128), ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
                ("szInfo", ctypes.c_wchar * 256), ("uVersion", wintypes.UINT), ("szInfoTitle", ctypes.c_wchar * 64),
                ("dwInfoFlags", wintypes.DWORD), ("guidItem", GUID), ("hBalloonIcon", wintypes.HICON)]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR)]


u32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.DefWindowProcW.restype = LRESULT
u32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU,
                                wintypes.HINSTANCE, wintypes.LPVOID]
u32.CreateWindowExW.restype = wintypes.HWND
u32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
u32.LoadImageW.restype = wintypes.HANDLE
u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
u32.FindWindowW.restype = wintypes.HWND
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                               wintypes.HWND, wintypes.LPVOID]
u32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
u32.CreatePopupMenu.restype = wintypes.HMENU
s32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
k32.CreateMutexW.restype = wintypes.HANDLE


def zaten_acik_mi():
    """Tek kopya: ikinci açılışta ilk kopyanın penceresini öne getirir ve True döner."""
    k32.CreateMutexW(None, False, "Local\\" + SINIF)
    if ctypes.get_last_error() == 183:          # ERROR_ALREADY_EXISTS
        h = u32.FindWindowW(SINIF, None)
        if h:
            u32.PostMessageW(h, WM_GOSTER, 0, 0)
        return True
    return False


class Tepsi(threading.Thread):
    def __init__(self, simgeler, ipucu, kisayol, menu, geri_cagir):
        """simgeler: {durum: .ico yolu}; menu: [(komut, yazı) ya da None (ayraç)]."""
        super().__init__(daemon=True)
        self.simge_yollari, self.ipucu, self.kisayol, self.menu, self.geri = simgeler, ipucu, kisayol, menu, geri_cagir
        self.hwnd, self.simgeler, self.hazir = None, {}, threading.Event()
        self.kisayol_tamam, self.taskbar_yeniden, self._durum_adi = False, None, "hazir"
        self._proc = WNDPROC(self._wndproc)       # referans tutulmalı, yoksa çöker

    # -- dışarıdan çağrılanlar (her iş parçacığından güvenli: yalnız PostMessage)
    def durum(self, ad):
        if self.hwnd:
            self._durum_adi = ad
            u32.PostMessageW(self.hwnd, WM_SIMGE, 0, 0)

    def kisayol_degistir(self, metin):
        self.kisayol = metin
        if self.hwnd:
            u32.PostMessageW(self.hwnd, WM_KISAYOL_DEGIS, 0, 0)

    def kapat(self):
        if self.hwnd:
            u32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)

    # -- iş parçacığı
    def run(self):
        hinst = k32.GetModuleHandleW(None)
        wc = WNDCLASSW()
        wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = self._proc, hinst, SINIF
        u32.RegisterClassW(ctypes.byref(wc))
        self.hwnd = u32.CreateWindowExW(0, SINIF, "Burki Yaz tepsi", 0, 0, 0, 0, 0, None, None, hinst, None)
        self.taskbar_yeniden = u32.RegisterWindowMessageW("TaskbarCreated")
        for ad, yol in self.simge_yollari.items():
            self.simgeler[ad] = u32.LoadImageW(None, str(yol), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
        self._durum_adi = "hazir"
        self._simge(NIM_ADD)
        self._kisayol_kaydet()
        self.hazir.set()
        msg = wintypes.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u32.TranslateMessage(ctypes.byref(msg))
            u32.DispatchMessageW(ctypes.byref(msg))

    def _nid(self):
        n = NOTIFYICONDATAW()
        n.cbSize, n.hWnd, n.uID = ctypes.sizeof(NOTIFYICONDATAW), self.hwnd, 1
        return n

    def _simge(self, islem):
        n = self._nid()
        n.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        n.uCallbackMessage = WM_TEPSI
        n.hIcon = self.simgeler.get(self._durum_adi) or self.simgeler.get("hazir")
        ipucu = {"hazir": "hazır", "dinliyor": "dinliyor", "dusunuyor": "yazıya çeviriyor", "konusuyor": "yazıyor",
                 "yukleniyor": "yükleniyor"}.get(self._durum_adi, "")
        n.szTip = f"{self.ipucu} · {ipucu} · {self.kisayol}"[:127]
        s32.Shell_NotifyIconW(islem, ctypes.byref(n))

    def _kisayol_kaydet(self):
        u32.UnregisterHotKey(self.hwnd, 1)
        try:
            mod, tus, _ = kisayol_coz(self.kisayol)
            self.kisayol_tamam = bool(u32.RegisterHotKey(self.hwnd, 1, mod | MOD_NOREPEAT, tus))
        except KeyError:
            self.kisayol_tamam = False
        if not self.kisayol_tamam:                     # başka program kullanıyorsa ilk boş yedeğe geç
            istenen = self.kisayol
            for k in YEDEK_KISAYOLLAR:
                if k == istenen:
                    continue
                mod, tus, _ = kisayol_coz(k)
                if u32.RegisterHotKey(self.hwnd, 1, mod | MOD_NOREPEAT, tus):
                    self.kisayol, self.kisayol_tamam = k, True
                    self.geri("kisayol_degisti", (istenen, k))
                    return
            self.geri("kisayol_hatasi", istenen)

    def _menu_ac(self):
        m = u32.CreatePopupMenu()
        for i, oge in enumerate(self.menu, start=1):
            if oge is None:
                u32.AppendMenuW(m, MF_SEPARATOR, 0, None)
            else:
                u32.AppendMenuW(m, MF_STRING, i, oge[1])
        p = wintypes.POINT()
        u32.GetCursorPos(ctypes.byref(p))
        u32.SetForegroundWindow(self.hwnd)
        secim = u32.TrackPopupMenu(m, TPM_RIGHTBUTTON | TPM_RETURNCMD, p.x, p.y, 0, self.hwnd, None)
        u32.DestroyMenu(m)
        if secim:
            self.geri("menu", self.menu[secim - 1][0])

    def _wndproc(self, hwnd, msg, wp, lp):
        try:
            if msg == WM_HOTKEY:
                self.geri("kisayol", None)
                return 0
            if msg == WM_TEPSI:
                if lp & 0xFFFF in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                    self.geri("goster", None)
                elif lp & 0xFFFF == WM_RBUTTONUP:
                    self._menu_ac()
                return 0
            if msg == WM_GOSTER:
                self.geri("goster", None)
                return 0
            if msg == WM_SIMGE:
                self._simge(NIM_MODIFY)
                return 0
            if msg == WM_KISAYOL_DEGIS:
                self._kisayol_kaydet()
                self._simge(NIM_MODIFY)
                return 0
            if msg == self.taskbar_yeniden:          # Gezgin yeniden başladıysa simgeyi geri koy
                self._simge(NIM_ADD)
                return 0
            if msg == WM_CLOSE:
                u32.UnregisterHotKey(hwnd, 1)
                s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid()))
                u32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                u32.PostQuitMessage(0)
                return 0
        except Exception as e:                         # pencere işlevinde hata süreci çökertmesin
            self.geri("hata", str(e))
        return u32.DefWindowProcW(hwnd, msg, wp, lp)
