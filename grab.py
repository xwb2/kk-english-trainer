import tkinter as tk, sys, ctypes, ctypes.wintypes as wt
import app as appmod
from PIL import Image
root = tk.Tk(); a = appmod.App(root); root.update()
hwnd = root.winfo_id(); w, h = root.winfo_width(), root.winfo_height()
user32, gdi = ctypes.windll.user32, ctypes.windll.gdi32
hdc = user32.GetWindowDC(hwnd); mem = gdi.CreateCompatibleDC(hdc)
bmp = gdi.CreateCompatibleBitmap(hdc, w, h); gdi.SelectObject(mem, bmp)
user32.PrintWindow(hwnd, mem, 2)
class BIH(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG), ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD), ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
class BI(ctypes.Structure):
    _fields_ = [('bmiHeader', BIH), ('bmiColors', wt.DWORD*3)]
bi = BI(); bi.bmiHeader.biSize = ctypes.sizeof(BIH); bi.bmiHeader.biWidth = w
bi.bmiHeader.biHeight = -h; bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 32
buf = ctypes.create_string_buffer(w*h*4)
gdi.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
Image.frombuffer('RGBA', (w, h), buf, 'raw', 'BGRA').convert('RGB').save('docs/screenshot.png')
root.destroy()
print('saved', w, h)
