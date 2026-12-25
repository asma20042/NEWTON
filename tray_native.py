"""Windows notification-area adapter using Win32 only. Tk stays on its main thread."""
import ctypes as C
from ctypes import wintypes as W
import sys
import threading
from pathlib import Path

ASSETS=Path(__file__).resolve().parent/"assets"
MENU=(("Open NEWTON","show"),("Hide to tray","hide"),("Daily tasks","tasks"),("Settings","settings"),
      ("Ambient: Charging","charging"),("Ambient: Idle","idle"),("Ambient: Off","off"),
      ("Stop microphone","mute"),("Quit NEWTON","quit"))
WM_CALLBACK=0x8001
WM_UPDATE=0x8002
WM_CLOSE=0x0010
WM_DESTROY=0x0002
WM_LBUTTONUP=0x0202
WM_LBUTTONDBLCLK=0x0203
WM_RBUTTONUP=0x0205
WM_CONTEXTMENU=0x007B

class NativeTray:
    def __init__(self,events):
        self.events=events;self.hwnd=None;self.post=None;self.mic=False;self.stopping=threading.Event();self.thread=None
    def start(self):
        if sys.platform!="win32":return False
        self.thread=threading.Thread(target=self._run,name="newton-native-tray",daemon=True);self.thread.start();return True
    def set_mic(self,active):
        self.mic=bool(active)
        if self.hwnd and self.post:self.post(self.hwnd,WM_UPDATE,0,0)
    def stop(self):
        self.stopping.set()
        if self.hwnd and self.post:self.post(self.hwnd,WM_CLOSE,0,0)

    def _run(self):
        # Every handle and pointer uses pointer-width types, not a 32-bit default.
        h=None;off=None;on=None;atom=0;registered=False
        try:
            u=C.WinDLL("user32",use_last_error=True);k=C.WinDLL("kernel32",use_last_error=True);sh=C.WinDLL("shell32",use_last_error=True)
            H=C.c_void_p;UINT=C.c_uint;DWORD=C.c_uint32;WP=C.c_size_t;LP=C.c_ssize_t;LRESULT=C.c_ssize_t
            PROC=C.WINFUNCTYPE(LRESULT,H,UINT,WP,LP)
            class GUID(C.Structure):
                _fields_=[("Data1",DWORD),("Data2",C.c_uint16),("Data3",C.c_uint16),("Data4",C.c_ubyte*8)]
            class NID(C.Structure):
                _fields_=[("cbSize",DWORD),("hWnd",H),("uID",UINT),("uFlags",UINT),("uCallbackMessage",UINT),("hIcon",H),("szTip",C.c_wchar*128),("dwState",DWORD),("dwStateMask",DWORD),("szInfo",C.c_wchar*256),("uVersion",UINT),("szInfoTitle",C.c_wchar*64),("dwInfoFlags",DWORD),("guidItem",GUID),("hBalloonIcon",H)]
            class WC(C.Structure):
                _fields_=[("style",UINT),("lpfnWndProc",PROC),("cbClsExtra",C.c_int),("cbWndExtra",C.c_int),("hInstance",H),("hIcon",H),("hCursor",H),("hbrBackground",H),("lpszMenuName",C.c_wchar_p),("lpszClassName",C.c_wchar_p)]
            class MSG(C.Structure):
                _fields_=[("hwnd",H),("message",UINT),("wParam",WP),("lParam",LP),("time",DWORD),("pt",W.POINT),("lPrivate",DWORD)]
            def bind(lib,n,args,ret):
                fn=getattr(lib,n);fn.argtypes=args;fn.restype=ret;return fn
            instance=bind(k,"GetModuleHandleW",[C.c_wchar_p],H)(None)
            reg=bind(u,"RegisterClassW",[C.POINTER(WC)],C.c_uint16)
            unreg=bind(u,"UnregisterClassW",[C.c_wchar_p,H],C.c_int)
            create=bind(u,"CreateWindowExW",[DWORD,C.c_wchar_p,C.c_wchar_p,DWORD,C.c_int,C.c_int,C.c_int,C.c_int,H,H,H,C.c_void_p],H)
            destroy=bind(u,"DestroyWindow",[H],C.c_int)
            default=bind(u,"DefWindowProcW",[H,UINT,WP,LP],LRESULT)
            self.post=bind(u,"PostMessageW",[H,UINT,WP,LP],C.c_int)
            quitmsg=bind(u,"PostQuitMessage",[C.c_int],None)
            getmsg=bind(u,"GetMessageW",[C.POINTER(MSG),H,UINT,UINT],C.c_int)
            translate=bind(u,"TranslateMessage",[C.POINTER(MSG)],C.c_int)
            dispatch=bind(u,"DispatchMessageW",[C.POINTER(MSG)],LRESULT)
            load=bind(u,"LoadImageW",[H,C.c_wchar_p,UINT,C.c_int,C.c_int,UINT],H)
            destroy_icon=bind(u,"DestroyIcon",[H],C.c_int)
            notify=bind(sh,"Shell_NotifyIconW",[DWORD,C.POINTER(NID)],C.c_int)
            taskbar=bind(u,"RegisterWindowMessageW",[C.c_wchar_p],UINT)("TaskbarCreated")
            menu_create=bind(u,"CreatePopupMenu",[],H)
            menu_add=bind(u,"AppendMenuW",[H,UINT,WP,C.c_wchar_p],C.c_int)
            menu_destroy=bind(u,"DestroyMenu",[H],C.c_int)
            cursor=bind(u,"GetCursorPos",[C.POINTER(W.POINT)],C.c_int)
            foreground=bind(u,"SetForegroundWindow",[H],C.c_int)
            track=bind(u,"TrackPopupMenu",[H,UINT,C.c_int,C.c_int,C.c_int,H,C.c_void_p],UINT)
            cls="NEWTON.NativeTray."+str(threading.get_ident())
            off=load(None,str(ASSETS/"tray-off.ico"),1,32,32,0x10)
            on=load(None,str(ASSETS/"tray-on.ico"),1,32,32,0x10)
            if not off or not on:raise OSError("Could not load notification icons")
            def data(hwnd):
                d=NID();d.cbSize=C.sizeof(NID);d.hWnd=hwnd;d.uID=1;d.uFlags=1|2|4
                d.uCallbackMessage=WM_CALLBACK;d.hIcon=on if self.mic else off;d.szTip="NEWTON | Microphone "+("ON" if self.mic else "off")
                return d
            def popup(hwnd):
                menu=menu_create()
                if not menu:return
                try:
                    for i,(label,_) in enumerate(MENU,1):
                        if not menu_add(menu,0,i,label):return
                    pt=W.POINT()
                    if not cursor(C.byref(pt)):return
                    foreground(hwnd)
                    selected=track(menu,0x100|0x2|0x80,pt.x,pt.y,0,hwnd,None)
                    if 1<=selected<=len(MENU) and not self.stopping.is_set():self.events.put(MENU[selected-1][1])
                    self.post(hwnd,0,0,0)
                finally:menu_destroy(menu)
            @PROC
            def wndproc(hwnd,msg,wp,lp):
                nonlocal registered
                try:
                    if msg==WM_CALLBACK:
                        if lp in (WM_LBUTTONUP,WM_LBUTTONDBLCLK):self.events.put("show")
                        elif lp in (WM_RBUTTONUP,WM_CONTEXTMENU):popup(hwnd)
                        return 0
                    if msg==WM_UPDATE:
                        d=data(hwnd)
                        if registered:notify(1,C.byref(d))
                        return 0
                    if taskbar and msg==taskbar:
                        d=data(hwnd);registered=bool(notify(0,C.byref(d)))
                        self.events.put("ready" if registered else "failed");return 0
                    if msg==WM_CLOSE:
                        destroy(hwnd);return 0
                    if msg==WM_DESTROY:
                        if registered:
                            d=data(hwnd);notify(2,C.byref(d));registered=False
                        quitmsg(0);return 0
                except Exception:
                    # A callback must never let a Python exception cross the Win32 ABI.
                    self.events.put("failed")
                return default(hwnd,msg,wp,lp)
            wc=WC();wc.lpfnWndProc=wndproc;wc.hInstance=instance;wc.lpszClassName=cls
            atom=reg(C.byref(wc))
            if not atom:raise C.WinError(C.get_last_error())
            h=create(0,cls,"NEWTON notification window",0,0,0,0,0,None,None,instance,None)
            if not h:raise C.WinError(C.get_last_error())
            self.hwnd=h
            if self.stopping.is_set():return
            d=data(h);registered=bool(notify(0,C.byref(d)))
            if not registered:raise OSError("Shell notification unavailable")
            self.events.put("ready")
            msg=MSG()
            while True:
                result=getmsg(C.byref(msg),None,0,0)
                if result<=0:break
                translate(C.byref(msg));dispatch(C.byref(msg))
        except (OSError,ValueError,AttributeError) as exc:
            print("[NEWTON TRAY ERROR]",exc,flush=True)
        finally:
            self.hwnd=None
            if h:
                try:
                    if registered:
                        d=data(h);notify(2,C.byref(d))
                    destroy(h)
                except Exception:pass
            if atom:
                try:unreg(cls,instance)
                except Exception:pass
            for icon in (off,on):
                if icon:
                    try:destroy_icon(icon)
                    except Exception:pass
            self.events.put("failed")
