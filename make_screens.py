"""Скриншоты моделирования лабораторной работы №4 в SimulIDE (Xvfb).

Запуск: uv run --with python-xlib --with pillow python make_screens.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from shoot import Sim, burst, calib, glow  # noqa: E402

BUTTON = (92, 136)   # толкатель кнопки (кнопка в x=104, y=136)


def out(task):
    d = ROOT / task / "screenshots"
    d.mkdir(exist_ok=True)
    return d


for task in ("Task1", "Task2"):
    o = out(task)
    with Sim(ROOT / task / f"{task.lower()}.sim1") as s:
        s.shot(o / "01_circuit.png")
        s.start()
        s.wait(1.5)
        s.shot(o / "02_running.png")

o = out("Task3")
with Sim(ROOT / "Task3" / "task3.sim1") as s, tempfile.TemporaryDirectory() as tmp:
    s.shot(o / "01_circuit.png")
    s.start()
    s.wait(0.4)
    fr = burst(s, tmp, 9, 0.85)          # примерно по кадру на цифру
    for i, p in enumerate(fr):
        shutil.copy(p, o / f"02_frame_{i}.png")
    # лента кадров: вырезаем индикатор (Pos -100,-80) с каждого кадра
    f = calib(o / "01_circuit.png")
    (x0, y0), (x1, y1) = f(-140, -110), f(-50, -40)
    crops = []
    for i in range(8):
        c = Path(tmp) / f"c{i}.png"
        subprocess.run(["convert", str(o / f"02_frame_{i}.png"), "-crop",
                        f"{x1 - x0}x{y1 - y0}+{x0}+{y0}", "+repage", str(c)], check=True)
        crops.append(str(c))
    subprocess.run(["montage", *crops, "-tile", "8x1", "-geometry", "+4+4", str(o / "03_sequence.png")],
                   check=True)

o = out("Task4")
with Sim(ROOT / "Task4" / "task4.sim1") as s:
    s.shot(o / "01_circuit.png")
    bx, by = calib(o / "01_circuit.png")(*BUTTON)
    s.start()
    s.wait(1)
    s.shot(o / "02_zero.png")
    s.click(bx, by)
    s.wait(1)
    s.shot(o / "03_one.png")
    s.click(bx, by)
    s.wait(1)
    s.shot(o / "04_zero_again.png")
for p in sorted(ROOT.glob("Task*/screenshots/*.png")):
    print(p.relative_to(ROOT), glow(p))
