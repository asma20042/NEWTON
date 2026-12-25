"""Bounded analytic grayscale rendering; no third-party image library."""
import math, struct
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import sys
import ctypes

ASSETS=Path(__file__).resolve().parent/"assets"

@dataclass(frozen=True)
class Raster:
    width:int
    height:int
    rgb:bytes
    def ppm(self):
        return f"P6\n{self.width} {self.height}\n255\n".encode("ascii")+self.rgb

@lru_cache(maxsize=32)
def render_eye(width,height,glow,alpha=16):
    width=max(1,min(200,int(width)));height=max(1,min(440,int(height)))
    strength=max(0,min(1.5,glow/100));opacity=max(0,min(16,int(alpha)))/16
    openness=min(1,height/width);sigma=max(1,width*.145)*math.sqrt(openness);pad=max(3,math.ceil(sigma*3.5))
    w,h=width+2*pad,height+2*pad;rad=min(width,height)/2
    # Rounded capsule signed distance: antialiased edge and Gaussian-like halo.
    dx=[max(0,abs(i+.5-w/2)-max(0,width/2-rad)) for i in range((w+1)//2)]
    rows=[]
    for j in range((h+1)//2):
        dy=max(0,abs(j+.5-h/2)-max(0,height/2-rad))
        half=bytearray()
        for x in dx:
            distance=math.hypot(x,dy)-rad
            coverage=max(0.,min(1.,.5-distance))
            halo=33*strength*openness*math.erfc(max(0,distance)/(math.sqrt(2)*sigma)) if strength else 0
            v=round(min(255,(255*coverage+halo*(1-coverage))*opacity));half.append(v)
        row=bytes(half)+bytes(half[:w//2][::-1]);rows.append(row)
    gray=b"".join(rows+rows[:h//2][::-1])
    rgb=bytearray(len(gray)*3);rgb[::3]=gray;rgb[1::3]=gray;rgb[2::3]=gray
    return Raster(w,h,bytes(rgb))

def png_dimensions(path):
    with open(path,"rb") as stream:header=stream.read(24)
    if len(header)!=24 or header[:8]!=b"\x89PNG\r\n\x1a\n" or header[12:16]!=b"IHDR":raise ValueError("Invalid PNG header")
    return struct.unpack(">II",header[16:24])

def ico_sizes(path):
    with open(path,"rb") as stream:
        data=stream.read(512*1024+1)
    if len(data)<6 or len(data)>512*1024:raise ValueError("Unexpected ICO size")
    reserved,kind,count=struct.unpack_from("<HHH",data)
    if reserved or kind!=1 or not 1<=count<=64 or len(data)<6+16*count:raise ValueError("Invalid ICO")
    sizes=set()
    for i in range(count):
        w,h,_,_,_,_,length,offset=struct.unpack_from("<BBBBHHII",data,6+16*i)
        if offset<6+16*count or length==0 or offset+length>len(data):raise ValueError("Invalid ICO entry")
        sizes.add((w or 256,h or 256))
    return sizes

def private_font(add=True):
    """Load/remove the bundled font for this process only; no installation."""
    if sys.platform!="win32":return False
    try:
        dll=ctypes.WinDLL("gdi32",use_last_error=True)
        f=dll.AddFontResourceExW if add else dll.RemoveFontResourceExW
        f.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_void_p];f.restype=ctypes.c_int
        return bool(f(str(ASSETS/"FocusFont.ttf"),0x10,None))
    except (OSError,AttributeError):return False
