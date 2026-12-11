"""Съёмка скриншотов SimulIDE на виртуальном экране Xvfb (Wayland не мешает).

Использование из скриптов лаб:
    with Sim("task1.sim1") as s:
        s.start(); s.wait(2); s.shot("screenshots/run.png")
Нужны: Xvfb, ImageMagick (import), python-xlib (uv run --with python-xlib).
"""
import os
import subprocess
import tempfile
import time
from pathlib import Path

from Xlib import X, display
from Xlib.ext import xtest

DISP = ":77"
W, H = 1280, 860
POWER = (548, 17)      # кнопка «Запустить симуляцию» на панели схемы
ZOOM_FIT = (433, 17)   # «Вписать схему в окно»
SPLIT = (642, 340)     # разделитель схема | редактор кода
CFG = Path.home() / ".local/share/simulide"


class Sim:
    def __init__(self, circuit):
        self.circuit = Path(circuit).resolve()

    def __enter__(self):
        # SimulIDE пишет геометрию окна в simulide.ini – вернём как было
        ini = CFG / "simulide.ini"
        self.ini = ini.read_bytes() if ini.exists() else None
        self.t0 = time.time()
        env = dict(os.environ, DISPLAY=DISP, QT_QPA_PLATFORM="xcb")
        env.pop("WAYLAND_DISPLAY", None)
        self.xvfb = subprocess.Popen(["Xvfb", DISP, "-screen", "0", f"{W}x{H}x24"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        self.env = env
        self.log = open(Path(tempfile.gettempdir()) / f"simulide_{self.circuit.stem}.log", "w")
        self.app = subprocess.Popen(["simulide", str(self.circuit)], env=env, cwd=self.circuit.parent,
                                    stdout=self.log, stderr=subprocess.STDOUT)
        self.d = display.Display(DISP)
        time.sleep(6)
        self._resize()
        time.sleep(1)
        self.drag(SPLIT, (W - 330, SPLIT[1]))   # сузить редактор кода, расширить схему
        time.sleep(0.5)
        self.click(*ZOOM_FIT)
        time.sleep(0.8)
        return self

    def __exit__(self, *exc):
        self.app.terminate()
        try:
            self.app.wait(5)
        except subprocess.TimeoutExpired:
            self.app.kill()
        self.xvfb.terminate()
        self.log.close()
        if self.ini is not None:
            (CFG / "simulide.ini").write_bytes(self.ini)
        bak = CFG / "backup.sim1"   # автосохранение после принудительного закрытия
        if bak.exists() and bak.stat().st_mtime >= self.t0:
            bak.unlink()

    def _resize(self):
        root = self.d.screen().root
        for win in root.query_tree().children:
            if win.get_attributes().map_state == X.IsViewable and win.get_geometry().width > 200:
                win.configure(x=0, y=0, width=W, height=H)
        self.d.sync()

    def _move(self, x, y):
        xtest.fake_input(self.d, X.MotionNotify, x=x, y=y)
        self.d.sync()
        time.sleep(0.1)

    def click(self, x, y):
        self.down(x, y)
        self.up()

    def down(self, x, y):
        self._move(x, y)
        xtest.fake_input(self.d, X.ButtonPress, 1)
        self.d.sync()
        time.sleep(0.05)

    def up(self):
        xtest.fake_input(self.d, X.ButtonRelease, 1)
        self.d.sync()
        time.sleep(0.05)

    def drag(self, a, b):
        self.down(*a)
        for i in range(1, 11):
            self._move(a[0] + (b[0] - a[0]) * i // 10, a[1] + (b[1] - a[1]) * i // 10)
        self.up()

    def start(self):
        self.click(*POWER)

    @staticmethod
    def wait(sec):
        time.sleep(sec)

    def shot(self, path, crop=f"{W - 330}x{H}+0+0"):
        """crop = 'WxH+X+Y' (ImageMagick); по умолчанию без пустой панели редактора справа."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        cmd = ["import", "-display", DISP, "-window", "root"]
        if crop:
            cmd += ["-crop", crop, "+repage"]
        subprocess.run(cmd + [str(path)], check=True)
        print("shot", path)


CANVAS = (195, 40, W - 330, 715)   # область схемы на скриншоте


def glow(path, box=CANVAS):
    """Число «светящихся» пикселей (насыщенный яркий цвет) в области box."""
    from PIL import Image
    im = Image.open(path).convert("HSV").crop(box)
    return sum(1 for _, s, v in im.getdata() if s > 120 and v > 170)


def burst(sim, folder, n=12, dt=0.12):
    """Серия кадров во временную папку; возвращает список путей."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    shots = []
    for i in range(n):
        p = Path(folder) / f"f{i:02d}.png"
        sim.shot(p)
        shots.append(p)
        sim.wait(dt)
    return shots


def calib(path):
    """Пересчёт координат схемы в экранные по корпусу МК (цвет 20,30,60; корпус 32x120)."""
    from PIL import Image
    im = Image.open(path).convert("RGB").crop(CANVAS)
    w, h = im.size
    px = im.load()
    pts = [(x, y) for y in range(0, h, 2) for x in range(0, w, 2) if px[x, y] == (20, 30, 60)]
    assert pts, "корпус МК не найден на скриншоте"
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    k = (max(ys) - min(ys)) / 120 * 1.02          # обводка съедает ~1 %
    cx, cy = (max(xs) + min(xs)) / 2 + CANVAS[0], (max(ys) + min(ys)) / 2 + CANVAS[1]
    return lambda x, y: (round(cx + (x - 16) * k), round(cy + (y - 60) * k))
