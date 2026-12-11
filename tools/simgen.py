"""Генератор схем SimulIDE 1.1 (.sim1) с ATmega8.

Координаты выводов взяты из пакета data/AVR/megax8/megax8.package и из
примеров SimulIDE: MCU стоит в Pos=(0,0), левые выводы на x=-8, правые на x=40.
"""
from pathlib import Path

MCU = "mega8-1"
_LEFT = {"PC6": 8, "PD0": 16, "PD1": 24, "PD2": 32, "PD3": 40, "PD4": 48,
         "PB6": 72, "PB7": 80, "PD5": 88, "PD6": 96, "PD7": 104, "PB0": 112}
_RIGHT = {"PB1": 112, "PB2": 104, "PB3": 96, "PB4": 88, "PB5": 80,
          "PC0": 48, "PC1": 40, "PC2": 32, "PC3": 24, "PC4": 16, "PC5": 8}

# смещения выводов при rotation=0, hflip=1 (из примеров SimulIDE)
PINS = {
    "Resistor": {"lPin": (-16, 0), "rPin": (16, 0)},
    "Led": {"lPin": (-16, 0), "rPin": (16, 0)},          # lPin – анод
    "Push": {"pinP0": (-16, 0), "switch0pinN": (16, 0)},
    "Ground": {"Gnd": (0, -16)},
    "Rail": {"outnod": (16, 0)},
    "Node": {"0": (0, 0), "1": (0, 0), "2": (0, 0)},
    "Seven Segment": {**{f"pin_{s}": (-24, -24 + 8 * i) for i, s in enumerate("abcdefg")},
                      "pin_dot": (-8, 32),
                      **{f"pin_common{c}": (8 + 32 * i, 32) for i, c in enumerate("abcdefgh")}},
}


def mcu_pin(name):
    """(pin_id, (x, y)) вывода МК, name вида 'PB1'."""
    x, y = (-8, _LEFT[name]) if name in _LEFT else (40, _RIGHT[name])
    return f"{MCU}-PORT{name[1]}{name[2]}", (x, y)


def _rot(dx, dy, rot, hflip):
    dx *= hflip
    for _ in range((rot // 90) % 4):  # Qt: положительный угол – по часовой
        dx, dy = -dy, dx
    return dx, dy


class Circuit:
    def __init__(self, freq="1 MHz", hexfile="main.hex"):
        self.items, self.wires, self.n = [], [], 1
        self.pos = {}
        self.items.append(
            f'<item itemtype="MCU" CircId="{MCU}" mainComp="false" Show_id="true" '
            f'Show_Val="false" Pos="0,0" rotation="0" hflip="1" vflip="1" label="{MCU}" '
            f'idLabPos="0,-20" labelrot="0" valLabPos="-16,20" valLabRot="0" '
            f'Frequency="{freq}" Program="{hexfile}" Auto_Load="true" saveEepr="true" '
            f'Logic_Symbol="false" Rst_enabled="false" Ext_Osc="false" Wdt_enabled="false" SerialMon="-1" />')

    def add(self, itemtype, x, y, rot=0, hflip=1, show_val=False, **props):
        self.n += 1
        cid = f"{itemtype}-{self.n}"
        self.pos[cid] = (itemtype, x, y, rot, hflip)
        extra = " ".join(f'{k}="{v}"' for k, v in props.items())
        self.items.append(
            f'<item itemtype="{itemtype}" CircId="{cid}" mainComp="false" Show_id="false" '
            f'Show_Val="{str(show_val).lower()}" Pos="{x},{y}" rotation="{rot}" hflip="{hflip}" '
            f'vflip="1" label="{cid}" idLabPos="-16,-24" labelrot="0" valLabPos="-16,6" '
            f'valLabRot="0" {extra} />')
        return cid

    def pin(self, cid, name):
        """(pin_id, (x, y)) вывода компонента."""
        t, x, y, rot, hf = self.pos[cid]
        dx, dy = _rot(*PINS[t][name], rot, hf)
        return f"{cid}-{name}", (x + dx, y + dy)

    def wire(self, a, b, via=()):
        """a, b – (pin_id, (x, y)); via – промежуточные точки излома."""
        pts = [a[1], *via, b[1]]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            assert x1 == x2 or y1 == y2, f"неортогональный участок {pts}"
        self.n += 1
        pl = ",".join(f"{x},{y}" for x, y in pts)
        self.wires.append(f'<item itemtype="Connector" uid="Connector-{self.n}" '
                          f'startpinid="{a[0]}" endpinid="{b[0]}" pointList="{pl}" />')

    # --- типовые узлы схем ---
    def ground_at(self, p):
        """Земля под точкой p и провод к ней."""
        g = self.add("Ground", p[1][0], p[1][1] + 24)
        self.wire(p, self.pin(g, "Gnd"))

    def led_chain(self, port, color="Red", ohm="330 Ω"):
        """Вывод МК -> резистор -> светодиод -> земля, горизонтально наружу от МК."""
        p = mcu_pin(port)
        x, y = p[1]
        s = 1 if x > 0 else -1
        r = self.add("Resistor", x + s * 32, y, show_val=True, Resistance=ohm)
        led = self.add("Led", x + s * 80, y, hflip=s, Color=color, Grounded="false",
                       Threshold="2.4 V", MaxCurrent="0.01 A", Resistance="0.6 Ω")
        near, far = ("lPin", "rPin") if s > 0 else ("rPin", "lPin")
        self.wire(p, self.pin(r, near))
        self.wire(self.pin(r, far), self.pin(led, "lPin"))
        k = self.pin(led, "rPin")
        g = self.add("Ground", k[1][0] + s * 16, y + 24)
        gp = self.pin(g, "Gnd")
        self.wire(k, gp, via=[(gp[1][0], y)])
        return led

    def led_down(self, port, x, top=152, color="Yellow", ohm="330 Ω"):
        """Вывод МК -> провод к колонке x -> вниз: резистор, светодиод, земля."""
        p = mcu_pin(port)
        r = self.add("Resistor", x, top + 16, rot=90, show_val=True, Resistance=ohm)
        led = self.add("Led", x, top + 64, rot=90, Color=color, Grounded="false",
                       Threshold="2.4 V", MaxCurrent="0.01 A", Resistance="0.6 Ω")
        self.wire(p, self.pin(r, "lPin"), via=[(x, p[1][1])])
        self.wire(self.pin(r, "rPin"), self.pin(led, "lPin"))
        self.ground_at(self.pin(led, "rPin"))
        return led

    def seg7(self, x, y, digits=1, cathode=True, dot=False, imax="0.02 A"):
        """Индикатор слева-сверху от МК, сегменты a..g -> PD0..PD6 (точка -> PD7).

        Выводы сегментов у индикатора слева, поэтому провода огибают его слева
        и идут к левым выводам МК; пересечения без точки соединения не являются
        контактом. Отражать индикатор (hflip) нельзя – зеркалится и цифра.
        """
        d = self.add("Seven Segment", x, y, NumDisplays=f"{digits} _7seg", Color="0",
                     Vertical_Pins="false", CommonCathode=str(cathode).lower(),
                     Threshold="2.4 V", MaxCurrent=imax, Resistance="50 Ω")
        for k, s in enumerate("abcdefg"):
            p, m = self.pin(d, f"pin_{s}"), mcu_pin(f"PD{k}")
            xv = x - 32 - 8 * k
            self.wire(p, m, via=[(xv, p[1][1]), (xv, m[1][1])])
        if dot:
            p, m = self.pin(d, "pin_dot"), mcu_pin("PD7")
            self.wire(p, m, via=[(p[1][0], m[1][1])])
        return d

    def button_pullup(self, port, x):
        """Кнопка между выводом МК и землёй + подтягивающий резистор к +5 В.

        Узел стоит в точке (x, y вывода); резистор вверх к шине питания,
        кнопка вниз к земле. Возвращает координаты центра кнопки.
        """
        p = mcu_pin(port)
        y = p[1][1]
        node = self.add("Node", x, y)
        self.wire(p, self.pin(node, "0"))
        r = self.add("Resistor", x, y - 32, rot=90, show_val=True, Resistance="10 kΩ")
        self.wire(self.pin(r, "rPin"), self.pin(node, "1"))
        rail = self.add("Rail", x, y - 64, rot=90, show_val=True, Voltage="5 V")
        self.wire(self.pin(rail, "outnod"), self.pin(r, "lPin"))
        b = self.add("Push", x, y + 32, rot=90, Norm_Close="false", Poles="1 _Poles")
        self.wire(self.pin(node, "2"), self.pin(b, "pinP0"))
        self.ground_at(self.pin(b, "switch0pinN"))
        return (x, y + 32)

    def save(self, path):
        head = ('<circuit version="1.1.0" rev="1912+dfsg-4build2" stepSize="1000000" '
                'stepsPS="1000000" NLsteps="100000" reaStep="1000000" animate="0" >\n\n')
        body = "\n".join(self.items + self.wires)
        Path(path).write_text(head + body + "\n\n</circuit>\n", encoding="utf-8")
