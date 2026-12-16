"""
\u684c\u9762\u4e09\u82b1\u8c93 CatPet v4.1  (PySide6 / Qt, \u6297\u92f8\u9f52 + \u5f48\u7c27\u7269\u7406\u52d5\u756b)
- \u6253\u5b57\uff1a\u5de6\u624b\u8ca0\u8cac\u5de6\u534a\u908a\u9375\u3001\u53f3\u624b\u8ca0\u8cac\u53f3\u534a\u908a\u9375\uff0c\u6309\u5230\u7684\u90a3\u9846\u9375\u6703\u4eae\u8d77\u4e26\u4e0b\u6c89
- \u6ed1\u9f20\uff1a\u5c0f\u6ed1\u9f20\u8ddf\u8457\u4f60\u7684\u6e38\u6a19\u6ed1\u52d5\uff0c\u8c93\u54aa\u4f38\u624b\u63a8\uff1b\u9ede\u64ca\u6703\u6309\u4e0b\uff1b\u773c\u775b\u8207\u982d\u8ddf\u8457\u6e38\u6a19
- \u9592\u7f6e 90 \u79d2\u6703\u7761\u8457\uff0c\u4e00\u52d5\u5c31\u9192
- \u5de6\u9375\u62d6\u66f3\u79fb\u52d5\uff5c\u6ed1\u9f20\u6efe\u8f2a\u63db\u88dd\uff5c\u53f3\u9375\u6216\u7cfb\u7d71\u5323\u5716\u793a\u958b\u9078\u55ae
"""
import collections
import datetime
import json
import math
import os
import random
import sys
import tempfile
import time
import traceback

from PySide6.QtCore import QLockFile, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QAction, QActionGroup, QBrush, QColor, QCursor, QFont, QIcon,
                           QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
                           QRadialGradient)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

VERSION = "4.1"
IS_WIN = sys.platform.startswith("win")
pk = pm = None
if not IS_WIN:  # Windows \u6539\u7528\u5167\u5efa\u7684 Win32 \u8f2a\u8a62\uff0c\u4e0d\u9700\u8981 pynput
    try:
        from pynput import keyboard as pk
        from pynput import mouse as pm
    except Exception:  # pragma: no cover
        pk = pm = None

LOG = os.path.join(os.path.expanduser("~"), ".cat_pet.log")


def log(msg):
    """\u5beb\u5165\u8a3a\u65b7\u7d00\u9304\uff08~/.cat_pet.log\uff09\uff0c\u6c38\u9060\u4e0d\u6703\u4e1f\u51fa\u4f8b\u5916"""
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200000:
            os.remove(LOG)
        with open(LOG, "a", encoding="utf-8", errors="replace") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(msg) + "\n")
    except Exception:
        pass

W, H = 320, 300
# \u4e09\u82b1\u8c93\u914d\u8272\uff08\u5976\u6cb9\u767d + \u6a58 + \u9ed1\uff0c\u6df1\u68d5\u63cf\u908a\uff09
FUR, RIM = "#fff4e2", "#4b2b2b"
ORANGE, ORANGE_D, BLACK = "#f2a24c", "#e58a2f", "#3b2f34"
PINK = "#f19ab0"
CFG = os.path.join(os.path.expanduser("~"), ".cat_pet.json")


# ============================== \u4e09\u82b1\u8c93\uff08\u9592\u7f6e\u6642\u767b\u5834\uff09==============================
def resource_path(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


# \u540d\u7a31: \u985e\u578b\uff08calm \u5b89\u975c\uff0fplay \u6d3b\u6f51\uff0fgrumpy \u9b27\u813e\u6c23\uff09
SPRITES = {"lie_heart": "calm", "curl_heart": "calm", "sit_happy": "calm",
           "sit_dizzy": "play", "wink_wave": "play", "happy_wave": "play",
           "grumpy": "grumpy", "angry_stand": "grumpy"}
SLEEPERS = ("lie_heart", "curl_heart")
IDLE_DELAYS = (("10 \u79d2", 10), ("30 \u79d2", 30), ("1 \u5206\u9418", 60), ("3 \u5206\u9418", 180))
SPRITE_SCALE = 0.88


def load_sprites():
    d = {}
    for name in SPRITES:
        pm = QPixmap(resource_path("sprites", name + ".png"))
        if not pm.isNull():
            d[name] = pm
    return d


# ============================== \u5c0f\u5de5\u5177 ==============================
def clamp(v, a, b):
    return a if v < a else b if v > b else v


def style(p, fill=None, line=None, w=1.0):
    p.setBrush(QBrush(QColor(fill)) if fill else QBrush(Qt.BrushStyle.NoBrush))
    if line:
        pen = QPen(QColor(line), w)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
    else:
        p.setPen(Qt.PenStyle.NoPen)


def ell(p, x, y, rx, ry):
    p.drawEllipse(QPointF(x, y), rx, ry)


def poly(p, pts):
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))


def rrect(p, x, y, w, h, r):
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def path_of(start, *segs, close=False):
    """segs: ('l',x,y) | ('q',cx,cy,x,y) | ('c',x1,y1,x2,y2,x,y)"""
    pa = QPainterPath(QPointF(*start))
    for s in segs:
        if s[0] == "l":
            pa.lineTo(s[1], s[2])
        elif s[0] == "q":
            pa.quadTo(s[1], s[2], s[3], s[4])
        else:
            pa.cubicTo(*s[1:])
    if close:
        pa.closeSubpath()
    return pa


def stroke2(p, path, w, fill, rim, rim_w=3.0):
    """\u5148\u756b\u5916\u6846\u518d\u756b\u672c\u9ad4\uff0c\u5f97\u5230\u6709\u63cf\u908a\u7684\u7c97\u7dda"""
    for col, ww in ((rim, w + rim_w), (fill, w)):
        pen = QPen(QColor(col), ww)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.strokePath(path, pen)


def heart(p, x, y, s, fill, line=None):
    style(p, fill, line, 1.2)
    p.drawPath(path_of((x, y + 0.9 * s),
                       ("c", x - 1.25 * s, y + 0.05 * s, x - 0.75 * s, y - 0.9 * s, x, y - 0.35 * s),
                       ("c", x + 0.75 * s, y - 0.9 * s, x + 1.25 * s, y + 0.05 * s, x, y + 0.9 * s),
                       close=True))


def star4(p, x, y, r, fill, rot=0.0):
    pts = []
    for i in range(8):
        a = rot + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.3
        pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
    style(p, fill)
    poly(p, pts)


# ============================== \u5f48\u7c27 ==============================
class Spring:
    def __init__(self, x=0.0, k=300.0, z=0.7):
        self.x, self.v, self.t, self.k = x, 0.0, x, k
        self.c = 2 * z * math.sqrt(k)

    def step(self, dt):
        n = int(dt / 0.006) + 1
        h = dt / n
        for _ in range(n):
            self.v += (self.k * (self.t - self.x) - self.c * self.v) * h
            self.x += self.v * h


# ============================== \u9375\u76e4\u7248\u9762 / \u6309\u9375\u5c0d\u61c9 ==============================
KX0, PITCH, KW, KH = 84.0, 20.2, 17.0, 10.0
ROW_Y = (240.0, 252.0, 264.0)
ROW_OFF = (0.0, 6.0, 16.0)
ROWS = ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")
SPACE = (130.0, 273.0, 120.0, 10.0)  # x, y, w, h


def letter_pos(row, col):
    return (KX0 + ROW_OFF[row] + col * PITCH + KW / 2, ROW_Y[row] + KH / 2)


def build_keys():
    keys = []
    for r, letters in enumerate(ROWS):
        for c, _ in enumerate(letters):
            x = KX0 + ROW_OFF[r] + c * PITCH
            keys.append((QRectF(x, ROW_Y[r], KW, KH), (r + c) % 5 == 0))
    keys.append((QRectF(*SPACE), False))
    return keys


KEYS = build_keys()


def key_info(key, alt=[0]):
    """pynput \u6309\u9375 -> (x, y, paw)\uff1bpaw 0=\u5de6\u624b 1=\u53f3\u624b"""
    vk = getattr(key, "vk", None)
    if vk is None and hasattr(key, "value"):
        vk = getattr(key.value, "vk", None)
    ch = getattr(key, "char", None)
    name = getattr(key, "name", None) or ""
    letter = None
    if isinstance(vk, int) and 65 <= vk <= 90:
        letter = chr(vk)
    elif isinstance(vk, int) and 97 <= vk <= 122:
        letter = chr(vk).upper()
    elif ch and len(ch) == 1 and ch.isascii() and ch.isalpha():
        letter = ch.upper()
    if letter:
        for r, letters in enumerate(ROWS):
            if letter in letters:
                x, y = letter_pos(r, letters.index(letter))
                return x, y, 0 if x < 160 else 1
    digit = None
    if isinstance(vk, int) and 48 <= vk <= 57:
        digit = vk - 48
    elif ch and len(ch) == 1 and ch.isascii() and ch.isdigit():
        digit = int(ch)
    if digit is not None:
        x, y = letter_pos(0, (digit - 1) % 10)
        return x, y, 0 if x < 160 else 1
    if name == "space":
        alt[0] = 1 - alt[0]
        return SPACE[0] + SPACE[2] / 2, SPACE[1] + 5, alt[0]
    if name in ("enter", "backspace", "delete"):
        return 284.0, 252.0 + 4, 1
    if name.startswith(("shift", "ctrl", "alt", "cmd", "tab", "caps", "esc")):
        return 94.0, 268.0, 0
    if name in ("up", "down", "left", "right"):
        return 272.0, 278.0, 1
    seed = vk if isinstance(vk, int) else sum(ord(c) for c in str(name or key))
    x, y = letter_pos(0, abs(seed) % 10)
    return x, y, 0 if x < 160 else 1


# ============================== Windows \u8f38\u5165\u5075\u6e2c\uff08\u8f2a\u8a62\uff0c\u4e0d\u7528 hook\uff09 ==============================
VKNAME = {0x20: "space", 0x0D: "enter", 0x08: "backspace", 0x2E: "delete", 0x10: "shift",
          0x11: "ctrl", 0x12: "alt", 0x09: "tab", 0x14: "caps_lock", 0x1B: "esc",
          0x25: "left", 0x26: "up", 0x27: "right", 0x28: "down"}
MON_VKS = sorted(set(list(range(0x30, 0x3A)) + list(range(0x41, 0x5B)) + list(VKNAME) +
                     list(range(0x60, 0x7C)) + [0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0,
                                                0xDB, 0xDC, 0xDD, 0xDE]))


class _FakeKey:
    def __init__(self, vk):
        self.vk, self.char, self.name = vk, None, VKNAME.get(vk, "")


class WinInput:
    """\u7528 GetAsyncKeyState \u8f2a\u8a62\u5168\u57df\u9375\u76e4/\u6ed1\u9f20\u6309\u9375\uff08\u4e0d\u9700\u8981\u7cfb\u7d71 hook\u3001\u4e0d\u9700\u7cfb\u7d71\u7ba1\u7406\u54e1\uff09"""
    BTN = (0x01, 0x02, 0x04)

    def __init__(self, user32=None):
        if user32 is None:
            import ctypes
            user32 = ctypes.windll.user32
            user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
            user32.GetAsyncKeyState.restype = ctypes.c_short
        self.u = user32
        self.kdown, self.bdown = set(), set()

    def selftest(self):
        """\u78ba\u8a8d API \u771f\u7684\u53ef\u547c\u53eb\u4e14\u56de\u50b3\u6574\u6578\uff08\u555f\u52d5\u6642\u9a57\u8b49\u4e00\u6b21\uff09"""
        v = self.u.GetAsyncKeyState(0x41)
        return isinstance(v, int)

    def poll(self, emit, pos):
        gk = self.u.GetAsyncKeyState
        for vk in MON_VKS:
            d = bool(gk(vk) & 0x8000)
            if d and vk not in self.kdown:
                self.kdown.add(vk)
                emit("kd", str(vk), key_info(_FakeKey(vk)))
            elif not d and vk in self.kdown:
                self.kdown.discard(vk)
                emit("ku", str(vk), None)
        for vk in self.BTN:
            d = bool(gk(vk) & 0x8000)
            if d and vk not in self.bdown:
                self.bdown.add(vk)
                emit("md", pos[0], pos[1])
            elif not d and vk in self.bdown:
                self.bdown.discard(vk)
                emit("mu", pos[0], pos[1])


# ============================== \u7bc0\u6176\u81ea\u52d5\u63db\u88dd ==============================
CNY = {2026: (2, 17), 2027: (2, 6), 2028: (1, 26), 2029: (2, 13), 2030: (2, 3)}
MID = {2026: (9, 25), 2027: (9, 15), 2028: (10, 3), 2029: (9, 22), 2030: (9, 12)}
DRG = {2026: (6, 19), 2027: (6, 9), 2028: (5, 28), 2029: (6, 16), 2030: (6, 5)}
EAS = {2026: (4, 5), 2027: (3, 28), 2028: (4, 16), 2029: (4, 1), 2030: (4, 21)}


def near(table, d, before, after):
    if d.year not in table:
        return False
    m, dd = table[d.year]
    delta = (d - datetime.date(d.year, m, dd)).days
    return -before <= delta <= after


def auto_costume(d=None):
    d = d or datetime.date.today()
    if d.month == 2 and d.day in (13, 14):  # \u60c5\u4eba\u7bc0\u7576\u5929\u512a\u5148
        return "valentine"
    if near(CNY, d, 5, 10) or (d.month == 1 and d.day <= 3):
        return "newyear"
    if d.month == 2 and 8 <= d.day <= 14:
        return "valentine"
    if near(EAS, d, 5, 1):
        return "easter"
    if near(DRG, d, 5, 1):
        return "dragon"
    if near(MID, d, 5, 1):
        return "midautumn"
    if (d.month == 10 and d.day >= 22) or (d.month == 11 and d.day == 1):
        return "halloween"
    if d.month == 12 and d.day <= 26:
        return "christmas"
    return "none"


# ============================== \u670d\u88dd\u7e6a\u88fd ==============================
# \u6bcf\u5957\u670d\u88dd = (\u540d\u7a31, back(p,t), head(p,cat,t), front(p,cat,t))
def snow(p, t, col="#ffffff", n=18):
    for i in range(n):
        x = (i * 37.3 + 12 * math.sin(t * 0.8 + i)) % W
        y = (t * (24 + (i % 4) * 8) + i * 41) % (H + 20) - 10
        style(p, col)
        ell(p, x, y, 1.4 + (i % 3) * 0.7, 1.4 + (i % 3) * 0.7)


def petals(p, t):
    for i in range(16):
        x = (i * 23.7 + t * 14 + 14 * math.sin(t * 0.9 + i)) % W
        y = (t * (22 + (i % 3) * 7) + i * 37) % (H + 20) - 10
        p.save()
        p.translate(x, y)
        p.rotate(t * 60 + i * 40)
        style(p, "#ffb7c9")
        ell(p, 0, 0, 5, 2.6)
        p.restore()


def confetti(p, t):
    cols = ["#ff6b6b", "#ffd43b", "#51cf66", "#4dabf7", "#da77f2"]
    for i in range(22):
        x = (i * 29.3 + 10 * math.sin(t + i)) % W
        y = (t * (34 + (i % 4) * 8) + i * 43) % (H + 20) - 10
        p.save()
        p.translate(x, y)
        p.rotate(t * 120 + i * 50)
        style(p, cols[i % 5])
        p.drawRect(QRectF(-2.5, -1.5, 5, 3))
        p.restore()


def hearts_up(p, t):
    for i in range(7):
        ph = (t * 0.32 + i / 7.0) % 1.0
        x = 160 + math.sin(t * 1.6 + i * 1.9) * 62
        y = 120 - ph * 125
        a = int(255 * min(1, ph * 6) * (1 - ph) ** 0.6)
        heart(p, x, y, 5 + (i % 3) * 2.5, QColor(255, 107, 138, a).name(QColor.NameFormat.HexArgb))


def lantern(p, x, t):
    s = math.sin(t * 1.8 + x) * 3.5
    cx = x + s
    p.setPen(QPen(QColor("#a33"), 1.6))
    p.drawLine(QPointF(x, 0), QPointF(cx, 16))
    style(p, "#ffd24a")
    rrect(p, cx - 9, 13, 18, 6, 2)
    style(p, "#e0262b", "#ffd24a", 1.6)
    ell(p, cx, 38, 19, 21)
    style(p, None, "#b81a1f", 1.2)
    for k in (-9, 0, 9):
        p.drawArc(QRectF(cx + k - 5 if k else cx - 5, 17, 10, 42), 90 * 16, 180 * 16)
    style(p, "#ffd24a")
    rrect(p, cx - 9, 57, 18, 6, 2)
    p.setPen(QPen(QColor("#ffd24a"), 2))
    p.drawLine(QPointF(cx, 63), QPointF(cx + s * 0.3, 82))
    for k in (-3, 0, 3):
        p.drawLine(QPointF(cx + s * 0.3, 82), QPointF(cx + s * 0.3 + k, 90))


def coin(p, x, y, t):
    p.setPen(QPen(QColor("#a33"), 1.6))
    p.drawLine(QPointF(x, y - 22), QPointF(x, y - 10))
    style(p, "#ffd24a", "#c9962a", 1.5)
    ell(p, x, y, 11, 11)
    style(p, "#9a2b1d")
    p.drawRect(QRectF(x - 3.5, y - 3.5, 7, 7))
    p.setPen(QPen(QColor("#e0262b"), 2.2))
    p.drawLine(QPointF(x, y + 11), QPointF(x + math.sin(t * 2) * 1.5, y + 22))


def bat(p, x, y, flap, s=1.0):
    p.save()
    p.translate(x, y)
    p.scale(s, s)
    style(p, "#2a1b3d")
    w = 10 + flap * 5
    p.drawPath(path_of((0, 0), ("q", -6, -w, -18, -4), ("q", -12, 2, -16, 8), ("q", -8, -2, -8, 2),
                       ("q", -3, -1, 0, 5), close=True))
    p.drawPath(path_of((0, 0), ("q", 6, -w, 18, -4), ("q", 12, 2, 16, 8), ("q", 8, -2, 8, 2),
                       ("q", 3, -1, 0, 5), close=True))
    ell(p, 0, 2, 4.5, 5.5)
    style(p, "#ffd43b")
    ell(p, -1.6, 1, 1, 1)
    ell(p, 1.6, 1, 1, 1)
    p.restore()


def h_antlers(p, cat, t):
    for d in (-1, 1):
        a = path_of((160 + d * 15, 60), ("q", 160 + d * 27, 38, 160 + d * 31, 16))
        b = path_of((160 + d * 24, 40), ("q", 160 + d * 35, 37, 160 + d * 45, 29))
        c2 = path_of((160 + d * 28, 26), ("q", 160 + d * 33, 24, 160 + d * 38, 17))
        for pa, w in ((a, 6.5), (b, 5), (c2, 4)):
            stroke2(p, pa, w, "#a8793f", "#6b4a22", 2.4)


def h_santa(p, cat, t):
    hat = path_of((108, 70), ("c", 110, 40, 140, 22, 172, 24), ("c", 192, 25, 210, 34, 220, 52),
                  ("c", 206, 52, 204, 62, 212, 70), close=True)
    style(p, "#d93a3a", "#8c1f1f", 2.2)
    p.drawPath(hat)
    style(p, "#ffffff", "#d9d9e6", 1.6)
    rrect(p, 100, 62, 120, 16, 8)
    style(p, "#ffffff", "#d9d9e6", 1.6)
    ell(p, 222, 54 + math.sin(t * 2.2) * 1.5, 9, 9)


def f_snow(p, cat, t):
    snow(p, t)


def f_newyear(p, cat, t):
    lantern(p, 30, t)
    lantern(p, 290, t + 1.2)
    coin(p, 160, 176, t)


def f_valentine(p, cat, t):
    hearts_up(p, t)
    heart(p, 160, 176, 11 + math.sin(t * 5) * 1.2, "#ff5d7e", "#c93657")


def h_bunny(p, cat, t):
    for d in (-1, 1):
        p.save()
        p.translate(160 + d * 32, 64)
        p.rotate(d * (9 + math.sin(t * 1.3 + d) * 2))
        style(p, "#fbfbff", "#cfcfe0", 2)
        ell(p, 0, -26, 12.5, 30)
        style(p, "#ffc2d1")
        ell(p, 0, -24, 6.5, 22)
        p.restore()


def h_dragon(p, cat, t):
    band = path_of((105, 80), ("q", 160, 58, 215, 80))
    stroke2(p, band, 8, "#e0262b", "#8c1318", 2.4)
    style(p, "#ffd24a", "#c9962a", 1.4)
    ell(p, 160, 68, 7, 7)
    for k, off in ((0, 0), (1, 6)):
        rb = path_of((212, 80 + k * 3), ("q", 232 + math.sin(t * 3 + k) * 4, 88 + off, 244, 108 + off))
        stroke2(p, rb, 5, "#e0262b", "#8c1318", 1.8)


def f_dragon(p, cat, t):
    x, y = 36, 218
    style(p, "#6aa84f", "#3d6b2a", 2)
    p.drawPath(path_of((x, y - 24), ("q", x + 9, y - 10, x + 22, y + 14), ("q", x, y + 24, x - 22, y + 14),
                       ("q", x - 9, y - 10, x, y - 24), close=True))
    p.setPen(QPen(QColor("#c9a227"), 2))
    for k in (-4, 4, 12):
        p.drawLine(QPointF(x - 16 + abs(k) * 0.3, y + k), QPointF(x + 16 - abs(k) * 0.3, y + k))
    style(p, "#ffffff80")
    for i in range(3):
        ph = (t * 0.5 + i / 3) % 1
        ell(p, x - 4 + math.sin(t * 2 + i * 2) * 5, y - 30 - ph * 20, 3 + ph * 2, 3 + ph * 2)


def b_midautumn(p, t):
    g = QRadialGradient(QPointF(272, 54), 58)
    g.setColorAt(0, QColor(255, 240, 170, 150))
    g.setColorAt(1, QColor(255, 240, 170, 0))
    p.setBrush(QBrush(g))
    p.setPen(Qt.PenStyle.NoPen)
    ell(p, 272, 54, 58, 58)
    style(p, "#fff4b8", "#f2d46a", 2)
    ell(p, 272, 54, 32, 32)
    style(p, "#f0e29a")
    ell(p, 260, 44, 7, 6)
    ell(p, 284, 62, 9, 8)
    ell(p, 268, 70, 4, 4)


def f_midautumn(p, cat, t):
    x, y = 36, 222
    style(p, "#c98a3b", "#8a5a1c", 2)
    ell(p, x, y, 20, 14)
    style(p, None, "#8a5a1c", 1.4)
    ell(p, x, y, 12, 8)
    p.drawLine(QPointF(x - 20, y), QPointF(x + 20, y))
    star4(p, x, y - 24 + math.sin(t * 3) * 2, 5, "#ffe08a", t)


def h_witch(p, cat, t):
    style(p, "#3f2569", "#24143f", 2.2)
    ell(p, 160, 66, 64, 11)
    cone = path_of((122, 64), ("c", 130, 38, 150, 18, 176, 8), ("c", 186, 18, 194, 38, 198, 64), close=True)
    style(p, "#4b2a7a", "#24143f", 2.2)
    p.drawPath(cone)
    style(p, "#f58a1f")
    poly(p, [(125, 58), (195, 58), (194, 48), (128, 48)])
    style(p, "#ffd43b")
    rrect(p, 152, 46, 16, 13, 2)
    style(p, "#4b2a7a")
    rrect(p, 156, 49, 8, 7, 1)


def f_halloween(p, cat, t):
    x, y = 40, 220
    style(p, "#f58a1f", "#b85c00", 2)
    ell(p, x, y, 23, 18)
    style(p, "#f9a03f", "#b85c00", 1.4)
    ell(p, x - 11, y, 10, 17)
    ell(p, x + 11, y, 10, 17)
    style(p, "#f9a03f", "#b85c00", 1.4)
    ell(p, x, y, 8, 18)
    stroke2(p, path_of((x, y - 17), ("q", x + 1, y - 24, x + 5, y - 27)), 5, "#4c8a2b", "#2d5a18", 1.4)
    style(p, "#4a2000")
    poly(p, [(x - 12, y - 4), (x - 5, y - 4), (x - 9, y + 3)])
    poly(p, [(x + 5, y - 4), (x + 12, y - 4), (x + 9, y + 3)])
    p.drawPath(path_of((x - 12, y + 7), ("l", x - 6, y + 12), ("l", x, y + 8), ("l", x + 6, y + 12),
                       ("l", x + 12, y + 7), ("l", x + 8, y + 14), ("l", x - 8, y + 14), close=True))
    for k in range(2):
        bx = ((t * 26 + k * 190) % 400) - 40
        by = 36 + k * 30 + math.sin(t * 2 + k) * 8
        bat(p, bx, by, math.sin(t * 14 + k), 0.9)


def h_party(p, cat, t):
    cone = path_of((128, 68), ("l", 160, 8), ("l", 192, 68), close=True)
    p.save()
    p.setClipPath(cone)
    style(p, "#ff7eb6")
    p.drawRect(QRectF(120, 0, 80, 80))
    for k, col in enumerate(("#ffd43b", "#4dabf7", "#ffd43b", "#4dabf7")):
        style(p, col)
        poly(p, [(110, 70 - k * 15), (210, 40 - k * 15), (210, 48 - k * 15), (110, 78 - k * 15)])
    p.restore()
    style(p, None, "#c2417f", 2.2)
    p.drawPath(cone)
    style(p, "#ffd43b", "#e0a800", 1.4)
    ell(p, 160, 8, 7, 7)


def f_party(p, cat, t):
    confetti(p, t)
    for x, col, ph in ((22, "#ff6b6b", 0), (298, "#4dabf7", 1.7)):
        y = 82 + math.sin(t * 1.4 + ph) * 5
        p.setPen(QPen(QColor("#999"), 1.2))
        p.drawLine(QPointF(x, y + 22), QPointF(x + math.sin(t + ph) * 3, y + 78))
        style(p, col, None)
        ell(p, x, y, 14, 17)
        style(p, "#ffffff80")
        ell(p, x - 5, y - 6, 3, 5)


def b_summer(p, t):
    p.setPen(QPen(QColor("#ffd43b"), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for k in range(10):
        a = k * math.pi / 5 + t * 0.5
        p.drawLine(QPointF(268 + 28 * math.cos(a), 44 + 28 * math.sin(a)),
                   QPointF(268 + 38 * math.cos(a), 44 + 38 * math.sin(a)))
    style(p, "#ffd43b", "#f0a500", 2)
    ell(p, 268, 44, 21, 21)


def h_shades(p, cat, t):
    for ex in (136, 184):
        style(p, "#0d0d14", "#ffffff", 2.2)
        rrect(p, ex - 18, 86, 36, 27, 10)
        style(p, "#7fb8ff80")
        p.drawPath(path_of((ex - 12, 94), ("l", ex - 4, 90), ("l", ex - 9, 100), close=True))
    p.setPen(QPen(QColor("#ffffff"), 3))
    p.drawLine(QPointF(154, 96), QPointF(166, 96))
    p.drawLine(QPointF(118, 94), QPointF(106, 90))
    p.drawLine(QPointF(202, 94), QPointF(214, 90))


def h_sakura(p, cat, t):
    x, y = 120, 54
    for k in range(5):
        a = k * 2 * math.pi / 5 - 1.57
        style(p, "#ffb7c9", "#ff8fa8", 1.2)
        ell(p, x + 7 * math.cos(a), y + 7 * math.sin(a), 6, 6)
    style(p, "#ffd43b")
    ell(p, x, y, 3.4, 3.4)


def f_petals(p, cat, t):
    petals(p, t)


def h_crown(p, cat, t):
    style(p, "#ffd24a", "#c9962a", 2.2)
    poly(p, [(124, 66), (118, 34), (140, 52), (160, 28), (180, 52), (202, 34), (196, 66)])
    style(p, "#f2b92e", "#c9962a", 1.6)
    rrect(p, 124, 56, 72, 10, 3)
    style(p, "#e0405a")
    ell(p, 160, 61, 4, 4)
    style(p, "#4dabf7")
    ell(p, 138, 61, 3, 3)
    ell(p, 182, 61, 3, 3)
    style(p, "#fff3b0", "#c9962a", 1.2)
    for x, y in ((118, 34), (160, 28), (202, 34)):
        ell(p, x, y, 3.6, 3.6)


def h_headphones(p, cat, t):
    stroke2(p, path_of((102, 94), ("q", 160, 6, 218, 94)), 7, "#4a4663", "#25233a", 2.4)
    for x in (94, 208):
        style(p, "#ff8fb1", "#a8456a", 2)
        rrect(p, x, 84, 18, 34, 8)
        style(p, "#ffc2d6")
        rrect(p, x + 4, 92, 10, 18, 5)


def f_notes(p, cat, t):
    for i in range(3):
        ph = (t * 0.35 + i / 3.0) % 1.0
        x = 236 + math.sin(t * 2 + i * 2) * 9
        y = 100 - ph * 78
        col = QColor(255, 143, 177, int(255 * min(1, ph * 5) * (1 - ph))).name(QColor.NameFormat.HexArgb)
        style(p, col)
        ell(p, x, y, 4, 3)
        p.setPen(QPen(QColor(col), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(x + 3.5, y), QPointF(x + 3.5, y - 13))
        p.drawLine(QPointF(x + 3.5, y - 13), QPointF(x + 8, y - 9))


def h_strawhat(p, cat, t):
    style(p, "#f3d78f", "#b8923a", 2.2)
    ell(p, 160, 64, 68, 13)
    dome = path_of((122, 64), ("c", 124, 22, 196, 22, 198, 64), close=True)
    style(p, "#f3d78f")
    p.drawPath(dome)
    p.save()
    p.setClipPath(dome)
    style(p, "#e0526a")
    p.drawRect(QRectF(110, 48, 100, 11))
    p.restore()
    style(p, None, "#b8923a", 2.2)
    p.drawPath(dome)
    p.setPen(QPen(QColor("#d9b862"), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for k in (-1, 0, 1):
        p.drawLine(QPointF(160 + k * 22, 66), QPointF(160 + k * 34, 74))


def h_scarf(p, cat, t):
    band = path_of((108, 134), ("q", 160, 170, 212, 134))
    tail = path_of((196, 146), ("q", 210, 168, 200, 192))
    for pa, w in ((band, 15), (tail, 12)):
        stroke2(p, pa, w, "#5b8def", "#2f56a8", 2.4)
        stripes = QPen(QColor("#ffffff"), w)
        stripes.setCapStyle(Qt.PenCapStyle.FlatCap)
        stripes.setDashPattern([0.4, 1.7])
        p.strokePath(pa, stripes)


COSTUMES = {
    "none": ("\u5e73\u5e38\u9ed1\u8c93", None, None, None),
    "christmas": ("\u8056\u8a95\u9e8b\u9e7f\uff08\u98c4\u96ea\uff09", None, h_antlers, f_snow),
    "santa": ("\u8056\u8a95\u5e3d", None, h_santa, f_snow),
    "newyear": ("\u65b0\u5e74\uff08\u71c8\u7c60\uff0b\u91d1\u5e63\uff09", None, None, f_newyear),
    "valentine": ("\u60c5\u4eba\u7bc0", None, None, f_valentine),
    "easter": ("\u5fa9\u6d3b\u7bc0\u5154\u8033", None, h_bunny, None),
    "dragon": ("\u7aef\u5348\u7bc0\uff08\u7cbd\u5b50\uff09", None, h_dragon, f_dragon),
    "midautumn": ("\u4e2d\u79cb\u7bc0\uff08\u6708\u4eae\u6708\u9905\uff09", b_midautumn, None, f_midautumn),
    "halloween": ("\u842c\u8056\u7bc0\uff08\u5973\u5deb\u5e3d\uff0b\u8759\u8760\uff09", None, h_witch, f_halloween),
    "birthday": ("\u751f\u65e5\u6d3e\u5c0d", None, h_party, f_party),
    "summer": ("\u590f\u65e5\u58a8\u93e1", b_summer, h_shades, None),
    "sakura": ("\u6afb\u82b1", None, h_sakura, f_petals),
    "crown": ("\u5c0f\u7687\u51a0", None, h_crown, None),
    "headphones": ("\u8033\u6a5f\uff08\u98c4\u97f3\u7b26\uff09", None, h_headphones, f_notes),
    "strawhat": ("\u8349\u5e3d", None, h_strawhat, None),
    "scarf": ("\u570d\u5dfe", None, h_scarf, None),
}
# \u975e\u7bc0\u6176\u65e5\u81ea\u52d5\u8f2a\u6d41\u7a7f\u7684\u670d\u88dd
CASUAL = ["none", "sakura", "crown", "summer", "headphones", "birthday", "strawhat", "scarf"]
ROT_CHOICES = (("\u95dc\u9589\uff08\u5e73\u5e38\u65e5\u4e0d\u63db\uff09", 0), ("\u6bcf 5 \u5206\u9418", 5), ("\u6bcf 15 \u5206\u9418", 15),
               ("\u6bcf 30 \u5206\u9418", 30), ("\u6bcf 1 \u5c0f\u6642", 60))
ORDER = list(COSTUMES)
TWINKLES = [(34, 66, 0.0), (292, 98, 1.3), (22, 150, 2.1), (300, 190, 0.7), (60, 20, 1.9)]


# ============================== \u8a2d\u5b9a ==============================
def cfg_get(cfg, key, default, cast=float):
    """\u8a2d\u5b9a\u503c\u58de\u6389\uff08\u88ab\u624b\u52d5\u6539\u58de\u3001\u578b\u5225\u4e0d\u5c0d\uff09\u6642\u9000\u56de\u9810\u8a2d\u503c\uff0c\u4e0d\u8b93\u7a0b\u5f0f\u5d29\u6f70"""
    try:
        return cast(cfg.get(key, default))
    except Exception:
        return default


def load_cfg():
    try:
        with open(CFG, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


# ============================== \u4e3b\u89d2 ==============================
class Cat(QWidget):
    def __init__(self, cfg, listeners=True):
        super().__init__()
        self.cfg = cfg
        self.choice = cfg.get("costume", "auto")
        if not isinstance(self.choice, str) or (self.choice != "auto" and self.choice not in COSTUMES):
            self.choice = "auto"
        self.scale = clamp(cfg_get(cfg, "scale", 1.0), 0.5, 2.0)
        self.opacity = clamp(cfg_get(cfg, "opacity", 1.0), 0.3, 1.0)
        self.fps30 = bool(cfg_get(cfg, "fps30", False, bool))
        self.autostart = bool(cfg_get(cfg, "autostart", False, bool))
        self.passthrough = False
        self.setWindowTitle("CatPet")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFlags()
        self.apply_size()
        self.setWindowOpacity(self.opacity)
        scr = QApplication.primaryScreen().availableGeometry()
        x = clamp(cfg_get(cfg, "x", scr.right() - self.width() - 40, int), scr.left(), scr.right() - self.width())
        y = clamp(cfg_get(cfg, "y", scr.bottom() - self.height() - 20, int), scr.top(), scr.bottom() - self.height())
        self.move(x, y)

        # \u72c0\u614b
        self.t = 0.0
        self.ev = collections.deque()
        self.held = {}
        self.last_input = 0.0
        self.last_key_t = [-9.0, -9.0]
        self.last_key_pos = [(125.0, 238.0), (195.0, 238.0)]
        self.mouse_t, self.mbtn, self.click_t = -9.0, False, -9.0
        self.cur_xy = (0, 0)
        self.paw_x = [Spring(118, 380, 0.62), Spring(202, 380, 0.62)]
        self.paw_y = [Spring(214, 650, 0.58), Spring(214, 650, 0.58)]
        self.mox, self.moy = Spring(0, 70, 0.5), Spring(0, 70, 0.5)
        self.mwheel = Spring(0, 200, 0.3)
        self.bounce = Spring(0, 420, 0.33)
        self.pop = Spring(0, 260, 0.3)
        self.gaze_x, self.gaze_y = Spring(0, 110, 0.85), Spring(0, 110, 0.85)
        self.tilt = Spring(0, 90, 0.7)
        self.act = 0.0
        self.tail_phase = 0.0
        self.sleep = 0.0
        self.next_blink = 2.0
        self.blink_t = -1.0
        self.next_twitch = 5.0
        self.twitch_t = -1.0
        self.sparks = []
        self.kdepth = [0.0] * len(KEYS)
        self.cur = "none"
        self.auto_cache = (0.0, "none")
        self.drag_off = None
        self.sprites = load_sprites()
        self.idle_on = bool(cfg_get(cfg, "idle_on", True, bool))
        self.idle_delay = clamp(cfg_get(cfg, "idle_delay", 30, int), 3, 3600)
        self.calico = 0.0
        self.pose, self.prev_pose = "sit_happy", None
        self.pose_t, self.pose_dur, self.xfade = 0.0, 9.0, 1.0
        self.hop = Spring(0, 320, 0.3)
        self.rot_min = clamp(cfg_get(cfg, "rot_min", 15, int), 0, 1440)
        self.rot_seed = random.randrange(len(CASUAL))
        self.yawn_t, self.next_yawn = -1.0, random.uniform(12, 30)
        self.wander, self.wander_next = (0.0, 0.0), 0.0
        self.build_menu()
        self.build_tray()
        self.cur = self.current()

        self.last_tick = time.perf_counter()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.on_timer)
        self.timer.start(33 if self.fps30 else 16)

        self.listeners = []
        self.notice, self.notice_until = "", 0.0
        self.poll_fail = 0
        self.win = None
        self.backend = "none"
        self.debug = False
        self.stat = {"keys": 0, "moves": 0, "clicks": 0, "err": 0, "last": "-", "fps": 0.0}
        self.poll_xy = None
        self.fps_n, self.fps_t0 = 0, time.perf_counter()
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.poll_input)
        if listeners:
            self.start_input()

    def start_input(self):
        if IS_WIN:
            try:
                w = WinInput()
                if not w.selftest():
                    raise RuntimeError("GetAsyncKeyState selftest failed")
                self.win = w
                self.backend = "win32-poll"
            except Exception:
                log("WinInput failed: " + traceback.format_exc())
                self.win = None
        if self.win is None and pk and pm:
            self.start_pynput(pk, pm)
        if self.backend == "none":
            if IS_WIN and self.try_fallback():
                pass
            else:
                self.show_notice("\u627e\u4e0d\u5230\u53ef\u7528\u7684\u9375\u76e4\u5075\u6e2c\uff0c\u76ee\u524d\u53ea\u6709\u6ed1\u9f20\u6e38\u6a19\u6703\u52d5\u3002"
                                 "\u53f3\u9375\u958b\u555f\u300c\u8a3a\u65b7\u986f\u793a\u300d\u67e5\u770b\u3002")
        log(f"CatPet {VERSION} input backend={self.backend} platform={sys.platform} "
            f"python={sys.version.split()[0]}")
        self.poll_timer.start(10)

    def start_pynput(self, pk_mod, pm_mod):
        try:
            kl = pk_mod.Listener(on_press=self.k_down, on_release=self.k_up)
            ml = pm_mod.Listener(on_move=self.m_move, on_click=self.m_click, on_scroll=self.m_scroll)
            for l in (kl, ml):
                l.daemon = True
                l.start()
                self.listeners.append(l)
            self.backend = "pynput"
            return True
        except Exception:
            log("pynput failed: " + traceback.format_exc())
            return False

    def try_fallback(self):
        """Win32 \u8f2a\u8a62\u5931\u6557\u6642\uff0c\u5617\u8a66\u6539\u7528 pynput\uff08\u6709\u5b89\u88dd\u624d\u884c\uff09"""
        if self.listeners:
            return False
        try:
            from pynput import keyboard as pk2
            from pynput import mouse as pm2
        except Exception:
            return False
        self.win = None
        ok = self.start_pynput(pk2, pm2)
        if ok:
            self.backend = "pynput(fallback)"
            log("switched to pynput fallback")
        return ok

    def show_notice(self, text, secs=12.0):
        """\u5728\u8c93\u54aa\u4e0a\u65b9\u986f\u793a\u63d0\u793a\u6c23\u6ce1\uff0c\u4e26\u5617\u8a66\u767c\u7cfb\u7d71\u5323\u901a\u77e5"""
        self.notice, self.notice_until = text, self.t + secs
        log("NOTICE: " + text)
        try:
            if self.tray.isVisible():
                self.tray.showMessage("CatPet", text, QSystemTrayIcon.MessageIcon.Warning, 8000)
        except Exception:
            pass

    def poll_input(self):
        """\u6bcf 10ms\uff1a\u6e38\u6a19\u4f4d\u7f6e\uff08Qt\uff09\uff0b Windows \u6309\u9375\u8f2a\u8a62"""
        try:
            q = QCursor.pos()
            xy = (q.x(), q.y())
            if self.win is not None:
                self.win.poll(lambda k, a, b: self.ev.append((k, a, b)), xy)
            if self.backend in ("win32-poll", "none") and xy != self.poll_xy:
                if self.poll_xy is not None:
                    self.ev.append(("mv", xy[0], xy[1]))
                self.poll_xy = xy
            self.poll_fail = 0
        except Exception:
            self.stat["err"] += 1
            self.poll_fail += 1
            if self.stat["err"] <= 3:
                log("poll_input: " + traceback.format_exc())
            if self.poll_fail == 5:  # \u9023\u7e8c\u5931\u6557 5 \u6b21\uff1a\u63d0\u793a\u4e26\u5617\u8a66\u5099\u63f4
                if self.try_fallback():
                    self.show_notice("\u9375\u76e4\u5075\u6e2c\u767c\u751f\u554f\u984c\uff0c\u5df2\u81ea\u52d5\u6539\u7528\u5099\u63f4\u6a21\u5f0f\u3002")
                else:
                    self.show_notice("\u8f38\u5165\u5075\u6e2c\u767c\u751f\u554f\u984c\uff0c\u8acb\u53f3\u9375\u958b\u555f\u300c\u8a3a\u65b7\u986f\u793a\u300d\u67e5\u770b\u3002")

    # ---------- \u8996\u7a97\u5c6c\u6027 ----------
    def setFlags(self):
        f = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint |
             Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus)
        if self.passthrough:
            f |= Qt.WindowType.WindowTransparentForInput
        self.setWindowFlags(f)

    def apply_size(self):
        self.setFixedSize(int(W * self.scale), int(H * self.scale))

    def save(self):
        try:
            with open(CFG, "w", encoding="utf-8") as f:
                json.dump({"costume": self.choice, "scale": self.scale, "opacity": self.opacity,
                           "fps30": self.fps30, "autostart": self.autostart,
                           "idle_on": self.idle_on, "idle_delay": self.idle_delay, "rot_min": self.rot_min,
                           "x": self.x(), "y": self.y()}, f)
        except Exception:
            pass

    # ---------- \u8f38\u5165\u4e8b\u4ef6\uff08\u76e3\u807d\u57f7\u884c\u7dd2 \u2192 \u4f47\u5217\uff09 ----------
    def k_down(self, key):
        try:
            info = key_info(key)
            self.ev.append(("kd", str(key), info))
        except Exception:
            pass

    def k_up(self, key):
        self.ev.append(("ku", str(key), None))

    def m_move(self, x, y):
        self.ev.append(("mv", x, y))

    def m_click(self, x, y, button, pressed):
        self.ev.append(("md" if pressed else "mu", x, y))

    def m_scroll(self, x, y, dx, dy):
        self.ev.append(("sc", dy, 0))

    def handle(self, e):
        k, a, b = e
        t = self.t
        if k == "kd":
            kid, (x, y, paw) = a, b
            self.stat["keys"] += 1
            self.stat["last"] = f"{kid}({'L' if paw == 0 else 'R'})"
            self.wake()
            if kid not in self.held:
                self.bounce.v += 34
                self.spark(x, y - 6)
            self.held[kid] = (x, y, paw)
        elif k == "ku":
            self.held.pop(a, None)
        elif k == "mv":
            self.stat["moves"] += 1
            if self.cur_xy != (0, 0):
                dx, dy = a - self.cur_xy[0], b - self.cur_xy[1]
                self.mox.x = clamp(self.mox.x + dx * 0.22, -16, 16)
                self.moy.x = clamp(self.moy.x + dy * 0.22, -12, 12)
            self.cur_xy = (a, b)
            self.mouse_t = t
            self.wake()
        elif k in ("md", "mu"):
            self.mbtn = k == "md"
            if self.mbtn:
                self.stat["clicks"] += 1
                self.click_t = t
            self.cur_xy = (a, b)
            self.mouse_t = t
            self.wake()
        elif k == "sc":
            self.mwheel.v += clamp(a, -3, 3) * 60
            self.mouse_t = t
            self.wake()

    def wake(self):
        if self.sleep > 0.4:
            self.pop.v += 12
        self.last_input = self.t

    def spark(self, x, y):
        for _ in range(2):
            if len(self.sparks) < 14:
                self.sparks.append([x + random.uniform(-6, 6), y, random.uniform(-14, 14),
                                    random.uniform(-38, -16), 0.0, random.uniform(0.45, 0.75),
                                    random.uniform(3, 5.5)])

    # ---------- \u670d\u88dd ----------
    def current(self):
        if self.choice == "auto":
            if time.time() - self.auto_cache[0] > 60:
                self.auto_cache = (time.time(), auto_costume())
            k = self.auto_cache[1]
            if k == "none" and self.rot_min > 0:
                k = CASUAL[(int(time.time() // (self.rot_min * 60)) + self.rot_seed) % len(CASUAL)]
        else:
            k = self.choice
        return k if k in COSTUMES else "none"

    def set_choice(self, key, save=True):
        self.choice = key
        new = self.current()
        if new != self.cur:
            self.cur = new
            self.pop.v += 16
        if save:
            self.save()

    # ---------- \u6642\u9593\u63a8\u9032 ----------
    def on_timer(self):
        now = time.perf_counter()
        dt = clamp(now - self.last_tick, 0.0, 0.05)
        self.last_tick = now
        try:
            self.step(dt)
        except Exception:
            self.stat["err"] += 1
            if self.stat["err"] <= 5:
                log("step: " + traceback.format_exc())
        self.fps_n += 1
        if now - self.fps_t0 >= 1.0:
            self.stat["fps"] = self.fps_n / (now - self.fps_t0)
            self.fps_n, self.fps_t0 = 0, now
        self.update()

    def step(self, dt):
        self.t += dt
        t = self.t
        while self.ev:
            self.handle(self.ev.popleft())
        idle = t - self.last_input
        self.sleep += ((1.0 if idle > 90 else 0.0) - self.sleep) * min(1.0, dt * 1.5)
        self.act += ((1.0 if idle < 1.2 else 0.0) - self.act) * min(1.0, dt * 3.0)
        self.tail_phase += dt * (1.6 + 3.2 * self.act) * (1 - 0.6 * self.sleep)

        mouse_active = (t - self.mouse_t < 0.7) or self.mbtn
        mx, my = 40 + self.mox.x, 262 + self.moy.x
        rest = (118.0, 214.0), (202.0, 214.0)
        for i in (0, 1):
            mine = [v for v in self.held.values() if v[2] == i]
            if mine:
                x, y, _ = mine[-1]
                self.last_key_t[i] = t
                self.last_key_pos[i] = (x, y)
                tx, ty = x, y + 1
            elif i == 0 and mouse_active:
                tx, ty = mx + 1, my - 5 + (4 if self.mbtn else 0) + self.mwheel.x * 0.1
            elif t - self.last_key_t[i] < 0.8:
                lx, ly = self.last_key_pos[i]
                tx, ty = lx, ly - 17
            else:
                tx, ty = rest[i]
            self.paw_x[i].t, self.paw_y[i].t = tx, ty
            self.paw_x[i].step(dt)
            self.paw_y[i].step(dt)

        for s in (self.mox, self.moy):
            s.step(dt)
        for s in (self.mwheel, self.bounce, self.pop):
            s.step(dt)
        self.mwheel.x = clamp(self.mwheel.x, -30, 30)

        # \u8996\u7dda / \u982d\u50be\u659c \uff08\u6e38\u6a19\u76f8\u5c0d\u8996\u7a97\uff09
        cx = self.x() + self.width() / 2
        cy = self.y() + self.height() * 0.33
        gx = clamp((self.cur_xy[0] - cx) / 500.0, -1, 1)
        gy = clamp((self.cur_xy[1] - cy) / 400.0, -1, 1)
        if t - self.mouse_t > 4.0:  # \u6e38\u6a19\u4e0d\u52d5\u6642\uff0c\u773c\u775b\u81ea\u5df1\u6771\u5f35\u897f\u671b
            if t > self.wander_next:
                self.wander = (random.uniform(-0.7, 0.7), random.uniform(-0.3, 0.5))
                self.wander_next = t + random.uniform(1.8, 4.5)
            gx, gy = self.wander
        far = 1 - self.sleep
        self.gaze_x.t, self.gaze_y.t = gx * far, gy * far
        self.tilt.t = gx * 3.5 * far
        for s in (self.gaze_x, self.gaze_y, self.tilt):
            s.step(dt)

        # \u7728\u773c / \u8033\u6735\u6296\u52d5
        if self.blink_t < 0 and t > self.next_blink:
            self.blink_t = 0.0
        if self.blink_t >= 0:
            self.blink_t += dt
            if self.blink_t > 0.16:
                self.blink_t = -1.0
                self.next_blink = t + random.uniform(2.0, 6.0)
        if self.twitch_t < 0 and t > self.next_twitch:
            self.twitch_t = 0.0
        if self.twitch_t >= 0:
            self.twitch_t += dt
            if self.twitch_t > 0.32:
                self.twitch_t = -1.0
                self.next_twitch = t + random.uniform(4.0, 9.0)

        # \u6253\u54c8\u6b20
        if self.yawn_t < 0:
            if t > self.next_yawn and 4 < idle < 80 and self.calico < 0.05 and self.sleep < 0.5:
                self.yawn_t = 0.0
        else:
            self.yawn_t += dt
            if self.yawn_t > 1.9 or idle < 2:
                self.yawn_t = -1.0
                self.next_yawn = t + random.uniform(25, 60)

        # \u706b\u82b1
        for s in self.sparks:
            s[4] += dt
            s[0] += s[2] * dt
            s[1] += s[3] * dt
        self.sparks = [s for s in self.sparks if s[4] < s[5]]

        # \u81ea\u52d5\u964d\u983b\uff1a\u9592\u7f6e\u8d85\u904e 8 \u79d2\u6539 30 FPS \u7701 CPU\uff0c\u6709\u52d5\u4f5c\u7acb\u523b\u56de 60 FPS
        iv = 33 if (self.fps30 or idle > 8) else 16
        if iv != self.timer.interval():
            self.timer.setInterval(iv)

        # \u9592\u7f6e\uff1a\u63db\u6210\u4e09\u82b1\u8c93
        want = bool(self.idle_on and self.sprites and idle > self.idle_delay and not self.held)
        before = self.calico
        self.calico += ((1.0 if want else 0.0) - self.calico) * min(1.0, dt * 2.8)
        if want and before < 0.02:
            calm = [n for n in ("sit_happy", "curl_heart", "lie_heart") if n in self.sprites]
            self.pose = random.choice(calm or list(self.sprites))
            self.prev_pose, self.xfade, self.pose_t = None, 1.0, 0.0
            self.pose_dur = random.uniform(7, 11)
            self.hop.v += 14
        if self.calico > 0.02:
            self.pose_t += dt
            if self.pose_t > self.pose_dur:
                self.next_pose()
            self.xfade = min(1.0, self.xfade + dt / 0.7)
        self.hop.step(dt)

        # \u7bc0\u6176\u65e5\u671f\u8b8a\u66f4\uff08\u8de8\u65e5\u81ea\u52d5\u63db\uff09
        if self.choice == "auto":
            new = self.current()
            if new != self.cur:
                self.cur = new
                self.pop.v += 16

        # \u6309\u9375\u4e0b\u6c89\u5e73\u6ed1
        held_pos = [(v[0], v[1]) for v in self.held.values()]
        for i, (r, _) in enumerate(KEYS):
            tgt = 1.0 if any(r.contains(QPointF(x, y)) for x, y in held_pos) else 0.0
            self.kdepth[i] += (tgt - self.kdepth[i]) * min(1.0, dt * 28)

    def next_pose(self):
        names = list(self.sprites)
        if self.t - self.last_input > 90:
            pool = [n for n in SLEEPERS if n in names] or names
        else:
            weight = {"calm": 4, "play": 2, "grumpy": 1}
            pool = [n for n in names for _ in range(weight[SPRITES[n]])]
        pool = [n for n in pool if n != self.pose] or pool
        self.prev_pose, self.pose = self.pose, random.choice(pool)
        self.xfade, self.pose_t = 0.0, 0.0
        self.pose_dur = random.uniform(6, 11)
        self.hop.v += 16

    # ---------- \u7e6a\u5716 ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.GlobalColor.transparent)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.scale(self.scale, self.scale)
        try:
            self.draw(p)
        except Exception:
            self.stat["err"] += 1
            if self.stat["err"] <= 5:
                log("draw: " + traceback.format_exc())
        p.resetTransform()
        p.setOpacity(1.0)
        if self.notice and self.t < self.notice_until:
            self.draw_notice(p)
        if self.debug:
            self.draw_debug(p)
        p.end()

    def draw_notice(self, p):
        w = self.width()
        rect = QRectF(6, self.height() * 0.08, w - 12, 50)
        p.setBrush(QBrush(QColor(255, 247, 214, 240)))
        p.setPen(QPen(QColor("#c9962a"), 1.5))
        p.drawRoundedRect(rect, 10, 10)
        f = QFont("Microsoft JhengHei", 9)
        p.setFont(f)
        p.setPen(QColor("#5a3a10"))
        flags = int(Qt.AlignmentFlag.AlignCenter.value | Qt.TextFlag.TextWordWrap.value)
        p.drawText(rect.adjusted(8, 2, -8, -2), flags, self.notice)

    def draw_debug(self, p):
        st = self.stat
        lines = [f"CatPet v{VERSION}  backend: {self.backend}  fps: {st['fps']:.0f}",
                 f"keys: {st['keys']}  last: {st['last']}",
                 f"mouse moves: {st['moves']}  clicks: {st['clicks']}",
                 f"errors: {st['err']}  log: .cat_pet.log"]
        p.setBrush(QBrush(QColor(0, 0, 0, 190)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(4, 4, 232, 70), 6, 6)
        p.setFont(QFont("Consolas", 9))
        p.setPen(QColor("#9dffb0"))
        for i, ln in enumerate(lines):
            p.drawText(QPointF(10, 20 + i * 15), ln)

    def draw(self, p):
        t = self.t
        s = 1 + 0.04 * self.pop.x
        p.translate(W / 2, H)
        p.scale(s, s)
        p.translate(-W / 2, -H)
        cost = COSTUMES.get(self.cur, COSTUMES["none"])
        for x, y, ph in TWINKLES:
            a = 0.5 + 0.5 * math.sin(t * 2.2 + ph)
            star4(p, x, y, 3 + 4 * a, QColor(255, 214, 102, int(70 + 140 * a)).name(QColor.NameFormat.HexArgb), t * 0.4)
        if cost[1]:
            cost[1](p, t)
        a = self.calico
        if a < 0.999:
            p.setOpacity(1.0 - a)
            self.draw_tail(p)
            self.draw_body(p)
            self.draw_head(p, cost)
            self.draw_keyboard(p)
            self.draw_mouse(p)
            self.draw_arms(p)
            if cost[3]:
                cost[3](p, self, t)
            self.draw_sparks(p)
            if self.sleep > 0.85:
                self.draw_zzz(p)
            p.setOpacity(1.0)
        if a > 0.01:
            self.draw_calico(p, a)

    def draw_calico(self, p, a):
        t = self.t
        sleeping = self.pose in SLEEPERS
        br = math.sin(t * (1.1 if sleeping else 1.9)) * (0.022 if sleeping else 0.014)
        p.save()
        p.translate(W / 2, H - 4 - self.hop.x * 7)
        p.rotate(math.sin(t * 0.9) * 1.1)
        p.scale(1 - br * 0.5, 1 + br)
        layers = []
        if self.prev_pose and self.xfade < 1.0 and self.prev_pose in self.sprites:
            layers.append((self.prev_pose, a))
        if self.pose in self.sprites:
            layers.append((self.pose, a * (self.xfade if layers else 1.0)))
        for name, alpha in layers:
            pm = self.sprites[name]
            w, h = pm.width() * SPRITE_SCALE, pm.height() * SPRITE_SCALE
            p.setOpacity(alpha)
            p.drawPixmap(QRectF(-w / 2, -h, w, h), pm, QRectF(pm.rect()))
        p.setOpacity(1.0)
        p.restore()

    def draw_tail(self, p):
        w = math.sin(self.tail_phase * 2.0) * 12 + math.sin(self.tail_phase * 0.7) * 4
        tail = path_of((206, 222), ("c", 252, 232, 284 + w * 0.3, 198, 278 + w, 142))
        stroke2(p, tail, 14, ORANGE, RIM, 3)
        bands = QPen(QColor(BLACK), 14)
        bands.setCapStyle(Qt.PenCapStyle.FlatCap)
        bands.setDashPattern([0.55, 1.35])
        p.strokePath(tail, bands)
        ex, ey = 278 + w, 142
        style(p, "#e2523f", "#a53323", 1.4)
        poly(p, [(ex, ey), (ex - 13, ey - 8), (ex - 13, ey + 8)])
        poly(p, [(ex, ey), (ex + 13, ey - 8), (ex + 13, ey + 8)])
        style(p, "#f06a55", "#a53323", 1.2)
        ell(p, ex, ey, 4.2, 4.2)

    def draw_body(self, p):
        br = math.sin(self.t * 1.9)
        sy = 1 + 0.012 * br - 0.012 * self.bounce.x
        sx = 1 - 0.006 * br + 0.006 * self.bounce.x
        p.save()
        p.translate(160, 244)
        p.scale(sx, sy)
        p.translate(-160, -244)
        body = QPainterPath()
        body.addEllipse(QPointF(160, 186), 64, 58)
        p.save()
        p.setClipPath(body)
        style(p, FUR)
        p.drawPath(body)
        style(p, BLACK)
        ell(p, 112, 214, 38, 34)
        style(p, ORANGE)
        ell(p, 214, 176, 30, 36)
        ell(p, 150, 128, 22, 12)
        p.restore()
        style(p, None, RIM, 2.4)
        p.drawPath(body)
        p.restore()

    def yawn_amt(self):
        if self.yawn_t < 0:
            return 0.0
        return math.sin(min(1.0, self.yawn_t / 1.9) * math.pi) ** 0.8

    def head_offset(self):
        br = math.sin(self.t * 1.9)
        return (self.gaze_x.x * 2.2,
                self.bounce.x * 0.075 + br * 0.7 + self.sleep * 7 + self.gaze_y.x * 1.2
                - self.yawn_amt() * 3)

    def draw_head(self, p, cost):
        t = self.t
        hx, hy = self.head_offset()
        p.save()
        p.translate(hx, hy)
        p.translate(160, 142)
        p.rotate(self.tilt.x + self.sleep * 5)
        p.translate(-160, -142)
        # \u8033\u6735
        tw = 0.0
        if self.twitch_t >= 0:
            ph = self.twitch_t / 0.32
            tw = math.sin(ph * math.pi * 4) * 9 * (1 - ph)
        for d in (-1, 1):
            p.save()
            p.translate(160 + d * 32, 76)
            p.rotate((tw if d == 1 else 0.0) + d * 0)
            p.translate(-(160 + d * 32), -76)
            ear = path_of((160 + d * 54, 84), ("q", 160 + d * 60, 40, 160 + d * 46, 30),
                          ("q", 160 + d * 32, 36, 160 + d * 14, 56), close=True)
            style(p, BLACK if d < 0 else ORANGE, RIM, 2.4)
            p.drawPath(ear)
            inner = path_of((160 + d * 46, 74), ("q", 160 + d * 49, 48, 160 + d * 43, 44),
                            ("q", 160 + d * 34, 48, 160 + d * 26, 60), close=True)
            style(p, PINK)
            p.drawPath(inner)
            p.restore()
        # \u982d
        head = QPainterPath()
        head.addEllipse(QPointF(160, 100), 58, 49)
        p.save()
        p.setClipPath(head)
        style(p, FUR)
        p.drawPath(head)
        style(p, BLACK)
        ell(p, 112, 62, 40, 31)
        style(p, ORANGE)
        ell(p, 212, 66, 40, 33)
        p.restore()
        style(p, None, RIM, 2.4)
        p.drawPath(head)
        heart(p, 160, 66, 4.2, ORANGE_D)
        # \u816e\u7d05
        style(p, "#78ff8aa6")
        ell(p, 116, 118, 10, 6)
        ell(p, 204, 118, 10, 6)
        self.draw_face(p)
        # \u9805\u5708 + \u9234\u943a
        style(p, None)
        stroke2(p, path_of((116, 138), ("q", 160, 158, 204, 138)), 7, "#f0607c", "#a8344e", 2)
        bell_y = 152 + self.bounce.x * 0.05
        style(p, "#f7bf2a", "#b98308", 1.6)
        ell(p, 160, bell_y, 8, 8)
        style(p, "#fff3b0")
        ell(p, 157.5, bell_y - 2.5, 2.2, 2.2)
        p.setPen(QPen(QColor("#b98308"), 1.2))
        p.drawLine(QPointF(153, bell_y + 2), QPointF(167, bell_y + 2))
        # \u670d\u88dd\uff08\u6234\u5728\u982d\u4e0a\u7684\u90e8\u5206\uff09
        if cost[2]:
            cost[2](p, self, t)
        p.restore()

    def draw_face(self, p):
        gx, gy = self.gaze_x.x, self.gaze_y.x
        yw = self.yawn_amt()
        close = 1.0 if self.sleep > 0.6 else 0.0
        if self.blink_t >= 0:
            close = max(close, math.sin(self.blink_t / 0.16 * math.pi))
        close = max(close, min(1.0, yw * 1.6))
        for ex in (136, 184):
            if close > 0.8:
                p.setPen(QPen(QColor(RIM), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawArc(QRectF(ex - 11, 96, 22, 12), 200 * 16, 140 * 16)
                continue
            p.save()
            p.translate(ex, 100)
            p.scale(1, 1 - close * 0.9)
            style(p, "#2b1c1c", "#6b3a1e", 1.4)
            ell(p, 0, 0, 12.5, 14.5)
            style(p, "#6b3f27")
            ell(p, gx * 2.4, gy * 2.4 + 3, 9, 9.5)
            style(p, "#ffffff")
            ell(p, gx * 3.0 - 3.2, gy * 3.0 - 5.0, 4.4, 4.4)
            ell(p, gx * 3.0 + 3.6, gy * 3.0 + 4.6, 2.0, 2.0)
            star4(p, gx * 3.0 + 4.0, gy * 3.0 - 1.5, 2.6, "#ffe9a8", 0.0)
            p.restore()
        # \u9f3b\u5b50 / \u5634
        style(p, PINK, "#d9778f", 1.0)
        poly(p, [(155.5, 112), (164.5, 112), (160, 117.5)])
        p.setPen(QPen(QColor("#8b4a4a"), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        if yw > 0.05:
            style(p, "#8f3347", "#6b2233", 1.4)
            ell(p, 160, 123 + yw * 2, 6 + 4 * yw, 2 + 9 * yw)
            style(p, "#f08aa0")
            ell(p, 160, 123 + yw * 8, 4 + 2 * yw, 1 + 3.5 * yw)
        else:
            p.drawPath(path_of((160, 117.5), ("l", 160, 121)))
            p.drawPath(path_of((160, 121), ("q", 154, 128, 148, 121)))
            p.drawPath(path_of((160, 121), ("q", 166, 128, 172, 121)))

    def draw_keyboard(self, p):
        style(p, "#2f2a63")
        rrect(p, 74, 232, 234, 62, 9)
        style(p, "#5a50b0", "#8277d6", 1.4)
        rrect(p, 74, 228, 234, 62, 9)
        for i, (r, accent) in enumerate(KEYS):
            d = self.kdepth[i]
            col = "#ffe08a" if d > 0.5 else ("#c4b9f5" if accent else "#fdfcff")
            style(p, "#3d3586")
            rrect(p, r.x(), r.y() + 2.2, r.width(), r.height(), 2.6)
            style(p, col)
            rrect(p, r.x(), r.y() + 1.8 * d, r.width(), r.height(), 2.6)
            if d > 0.5:
                style(p, "#ffe08a60")
                rrect(p, r.x() - 2, r.y() - 1, r.width() + 4, r.height() + 4, 4)

    def draw_mouse(self, p):
        style(p, "#2f2a63cc")
        rrect(p, 6, 236, 66, 54, 10)
        mx, my = 40 + self.mox.x, 262 + self.moy.x
        style(p, "#00000040")
        rrect(p, mx - 12, my - 15, 24, 34, 12)
        style(p, "#fdfcff", "#c9c4ee", 1.4)
        rrect(p, mx - 12, my - 17, 24, 34, 12)
        if self.mbtn:
            style(p, "#ffe08a")
            rrect(p, mx - 11, my - 16, 11, 14, 5)
        p.setPen(QPen(QColor("#c9c4ee"), 1.3))
        p.drawLine(QPointF(mx, my - 17), QPointF(mx, my - 3))
        p.drawLine(QPointF(mx - 12, my - 3), QPointF(mx + 12, my - 3))
        style(p, "#b8aef0")
        rrect(p, mx - 2, my - 13 + self.mwheel.x * 0.05, 4, 7, 2)

    def draw_arms(self, p):
        bob = self.bounce.x * 0.04
        for i, (sx, side) in enumerate(((128, -1), (192, 1))):
            px, py = self.paw_x[i].x, self.paw_y[i].x
            sy = 178 + bob
            arm = path_of((sx, sy), ("q", (sx + px) / 2 + side * 14, (sy + py) / 2 - 6, px, py))
            stroke2(p, arm, 20, FUR if i == 1 else "#fff0d8", RIM, 3)
            if i == 0:  # \u5de6\u624b\u81c2\u4e0a\u7684\u6a58\u8272\u6591
                stroke2(p, path_of((sx, sy), ("q", (sx + px) / 2 + side * 14, (sy + py) / 2 - 6,
                                              (sx + px) / 2 + side * 3, (sy + py) / 2 + 2)),
                        20, ORANGE, "#00000000", 0)
            style(p, FUR, RIM, 2.2)
            ell(p, px, py, 13, 11.5)
            style(p, PINK)
            ell(p, px, py + 3.2, 5, 3.6)
            for k in (-5.2, 0, 5.2):
                ell(p, px + k, py - 3.6 + abs(k) * 0.22, 2.1, 2.3)

    def draw_sparks(self, p):
        for x, y, vx, vy, age, life, size in self.sparks:
            a = 1 - age / life
            star4(p, x, y, size * (0.6 + 0.6 * a),
                  QColor(255, 224, 120, int(255 * a)).name(QColor.NameFormat.HexArgb), age * 6)

    def draw_zzz(self, p):
        f = QFont("Arial", 13)
        f.setBold(True)
        p.setFont(f)
        for i in range(3):
            ph = (self.t * 0.4 + i / 3) % 1
            p.setPen(QColor(220, 225, 255, int(230 * (1 - ph))))
            p.drawText(QPointF(205 + ph * 26, 70 - ph * 44), "Z")

    # ---------- \u6ed1\u9f20\u4e92\u52d5 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.drag_off = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.pop.v += 10
            self.spark(160, 80)
        elif e.button() == Qt.MouseButton.RightButton:
            self.menu.popup(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self.drag_off is not None:
            self.move(e.globalPosition().toPoint() - self.drag_off)

    def mouseReleaseEvent(self, e):
        if self.drag_off is not None:
            self.drag_off = None
            self.save()

    def wheelEvent(self, e):
        i = ORDER.index(self.cur)
        step = 1 if e.angleDelta().y() < 0 else -1
        self.set_choice(ORDER[(i + step) % len(ORDER)])

    # ---------- \u9078\u55ae / \u7cfb\u7d71\u5323 ----------
    def build_menu(self):
        m = QMenu()
        self.menu = m
        g = QActionGroup(m)
        auto = QAction("\u81ea\u52d5\uff08\u4f9d\u7bc0\u6176\u63db\u88dd\uff09", m, checkable=True)
        g.addAction(auto)
        auto.triggered.connect(lambda: self.set_choice("auto"))
        m.addAction(auto)
        sub = m.addMenu("\u670d\u88dd")
        self.cost_actions = {"auto": auto}
        for k, v in COSTUMES.items():
            a = QAction(v[0], sub, checkable=True)
            g.addAction(a)
            a.triggered.connect(lambda _=False, key=k: self.set_choice(key))
            sub.addAction(a)
            self.cost_actions[k] = a
        self.cost_actions.get(self.choice, auto).setChecked(True)
        m.aboutToShow.connect(lambda: self.cost_actions.get(self.choice, auto).setChecked(True))
        sc = m.addMenu("\u5927\u5c0f")
        g2 = QActionGroup(sc)
        for label, val in (("\u5c0f 75%", 0.75), ("\u6a19\u6e96 100%", 1.0), ("\u5927 125%", 1.25), ("\u7279\u5927 150%", 1.5), ("\u8d85\u5927 200%", 2.0)):
            a = QAction(label, sc, checkable=True)
            a.setChecked(abs(val - self.scale) < 0.01)
            g2.addAction(a)
            a.triggered.connect(lambda _=False, v=val: self.set_scale(v))
            sc.addAction(a)
        op = m.addMenu("\u900f\u660e\u5ea6")
        g3 = QActionGroup(op)
        for label, val in (("100%", 1.0), ("80%", 0.8), ("60%", 0.6), ("40%", 0.4)):
            a = QAction(label, op, checkable=True)
            a.setChecked(abs(val - self.opacity) < 0.01)
            g3.addAction(a)
            a.triggered.connect(lambda _=False, v=val: self.set_opacity(v))
            op.addAction(a)
        a = QAction("\u9592\u7f6e\u6642\u63db\u6210\u4e09\u82b1\u8c93", m, checkable=True)
        a.setChecked(self.idle_on)
        a.setEnabled(bool(self.sprites))
        a.triggered.connect(self.set_idle_on)
        m.addAction(a)
        rm = m.addMenu("\u5e73\u5e38\u65e5\u81ea\u52d5\u63db\u88dd")
        g5 = QActionGroup(rm)
        for label, val in ROT_CHOICES:
            a = QAction(label, rm, checkable=True)
            a.setChecked(val == self.rot_min)
            g5.addAction(a)
            a.triggered.connect(lambda _=False, v=val: self.set_rot(v))
            rm.addAction(a)
        idm = m.addMenu("\u591a\u4e45\u6c92\u52d5\u7b97\u9592\u7f6e")
        g4 = QActionGroup(idm)
        for label, val in IDLE_DELAYS:
            a = QAction(label, idm, checkable=True)
            a.setChecked(val == self.idle_delay)
            g4.addAction(a)
            a.triggered.connect(lambda _=False, v=val: self.set_idle_delay(v))
            idm.addAction(a)
        m.addSeparator()
        a = QAction("\u7701\u96fb\u6a21\u5f0f\uff0830 FPS\uff09", m, checkable=True)
        a.setChecked(self.fps30)
        a.triggered.connect(self.set_fps30)
        m.addAction(a)
        a = QAction("\u7a7f\u900f\u6a21\u5f0f\uff08\u6ed1\u9f20\u53ef\u7a7f\u904e\u8c93\u54aa\uff0c\u7528\u7cfb\u7d71\u5323\u5716\u793a\u95dc\u9589\uff09", m, checkable=True)
        a.triggered.connect(self.set_passthrough)
        m.addAction(a)
        self.pt_action = a
        a = QAction("\u8a3a\u65b7\u986f\u793a\uff08\u8c93\u54aa\u6c92\u53cd\u61c9\u6642\u6253\u958b\uff09", m, checkable=True)
        a.triggered.connect(lambda on: setattr(self, "debug", on))
        m.addAction(a)
        a = QAction("\u958b\u6a5f\u81ea\u52d5\u555f\u52d5", m, checkable=True)
        a.setChecked(self.autostart)
        a.triggered.connect(self.set_autostart)
        m.addAction(a)
        m.addSeparator()
        m.addAction("\u7d50\u675f\u8c93\u54aa", self.quit)

    def build_tray(self):
        pm_ = QPixmap(64, 64)
        pm_.fill(Qt.GlobalColor.transparent)
        q = QPainter(pm_)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        style(q, BLACK, RIM, 2)
        poly(q, [(10, 30), (12, 6), (30, 16)])
        style(q, ORANGE, RIM, 2)
        poly(q, [(54, 30), (52, 6), (34, 16)])
        style(q, FUR, RIM, 2)
        ell(q, 32, 36, 24, 21)
        style(q, "#2b1c1c")
        ell(q, 23, 36, 4.5, 5.5)
        ell(q, 41, 36, 4.5, 5.5)
        style(q, "#ffffff")
        ell(q, 21.5, 34, 1.6, 1.6)
        ell(q, 39.5, 34, 1.6, 1.6)
        style(q, PINK)
        poly(q, [(29, 43), (35, 43), (32, 47)])
        q.end()
        self.tray = QSystemTrayIcon(QIcon(pm_), self)
        self.tray.setToolTip(f"CatPet {VERSION} \u684c\u9762\u4e09\u82b1\u8c93")
        self.tray.setContextMenu(self.menu)
        self.tray.show()

    def set_scale(self, v):
        self.scale = v
        self.apply_size()
        scr = QApplication.primaryScreen().availableGeometry()
        self.move(clamp(self.x(), scr.left(), scr.right() - self.width()),
                  clamp(self.y(), scr.top(), scr.bottom() - self.height()))
        self.save()

    def set_opacity(self, v):
        self.opacity = v
        self.setWindowOpacity(v)
        self.save()

    def set_rot(self, v):
        self.rot_min = v
        self.set_choice(self.choice)

    def set_idle_on(self, on):
        self.idle_on = on
        self.save()

    def set_idle_delay(self, v):
        self.idle_delay = v
        self.save()

    def set_fps30(self, on):
        self.fps30 = on
        self.timer.setInterval(33 if on else 16)
        self.save()

    def set_passthrough(self, on):
        self.passthrough = on
        pos = self.pos()
        self.setFlags()
        self.show()
        self.move(pos)

    def set_autostart(self, on):
        self.autostart = on
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run",
                                 0, winreg.KEY_SET_VALUE)
            if on:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    pyw = sys.executable.replace("python.exe", "pythonw.exe")
                    cmd = f'"{pyw}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(key, "CatPet", 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, "CatPet")
                except FileNotFoundError:
                    pass
        except Exception:
            pass
        self.save()

    def quit(self):
        self.save()
        self.poll_timer.stop()
        for l in self.listeners:
            try:
                l.stop()
            except Exception:
                pass
        self.tray.hide()
        QApplication.quit()


def main():
    sys.excepthook = lambda *a: log("UNCAUGHT: " + "".join(traceback.format_exception(*a)))
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    lock = QLockFile(os.path.join(tempfile.gettempdir(), "catpet.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        return 0  # \u5df2\u7d93\u6709\u4e00\u96bb\u8c93\u5728\u8dd1\u4e86
    cat = Cat(load_cfg())
    cat.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
