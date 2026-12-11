"""Схемы SimulIDE для лабораторной работы №4 (вариант 1: символ «1»)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from simgen import Circuit  # noqa: E402

X, Y = -100, -80   # положение индикатора


def base(cathode=True):
    c = Circuit()
    d = c.seg7(X, Y, cathode=cathode)
    com = c.pin(d, "pin_commona")
    if cathode:                       # общий катод -> земля
        c.ground_at(com)
    else:                             # общий анод -> +5 В
        r = c.add("Rail", com[1][0] + 32, com[1][1] - 48, rot=90, show_val=True, Voltage="5 V")
        rp = c.pin(r, "outnod")
        c.wire(com, rp, via=[(rp[1][0], com[1][1])])
    return c


base().save(ROOT / "Task1" / "task1.sim1")
base(cathode=False).save(ROOT / "Task2" / "task2.sim1")
base().save(ROOT / "Task3" / "task3.sim1")
c = base()
c.button_pullup("PB2", x=104)
c.save(ROOT / "Task4" / "task4.sim1")
print("circuits ok")
