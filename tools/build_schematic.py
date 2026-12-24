"""Single source for the gripper sensor board draft: netlist, BOM and schematic drawing.

Run:  python tools/build_schematic.py
Out:  docs/schematic-draft.svg, specs/bom.md, specs/netlist.md
"""
import collections
import html
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
svg = []
parts = {}

R4 = ("Device:R", "Resistor_SMD:R_0402_1005Metric")
C4 = ("Device:C", "Capacitor_SMD:C_0402_1005Metric")
C6 = ("Device:C", "Capacitor_SMD:C_0603_1608Metric")
C8 = ("Device:C", "Capacitor_SMD:C_0805_2012Metric")
C12 = ("Device:C", "Capacitor_SMD:C_1210_3225Metric")


def part(ref, value, lib, pins, note=""):
    assert ref not in parts, ref
    parts[ref] = dict(value=value, sym=lib[0], fp=lib[1], pins={str(k): v for k, v in pins.items()}, note=note)


# ---------- drawing primitives ----------
def line(*p, w=1.4, c="wire"):
    svg.append(f'<polyline class="{c}" stroke-width="{w}" points="' + " ".join(f"{x},{y}" for x, y in p) + '"/>')


def text(x, y, s, c="val", a="start"):
    svg.append(f'<text class="{c}" x="{x}" y="{y}" text-anchor="{a}">{html.escape(str(s))}</text>')


def dot(x, y):
    svg.append(f'<circle class="dot" cx="{x}" cy="{y}" r="3"/>')


def gnd(x, y):
    line((x, y), (x, y + 8))
    for i, w in enumerate((9, 6, 3)):
        line((x - w, y + 8 + 4 * i), (x + w, y + 8 + 4 * i), c="sym")


def rail(x, y, n):
    line((x, y), (x, y - 8))
    line((x - 8, y - 8), (x + 8, y - 8), c="sym", w=2)
    text(x, y - 13, n, "net", "middle")


def end(x, y, n, side):
    """Draw what a wire end connects to: ground, no-connect or a net label."""
    if n == "GND":
        gnd(x, y)
    elif n == "NC":
        line((x - 4, y - 4), (x + 4, y + 4), c="nc")
        line((x - 4, y + 4), (x + 4, y - 4), c="nc")
    elif side == "up":
        rail(x, y, n)
    else:
        text(x + (4 if side == "r" else -4), y + 4, n, "net", "start" if side == "r" else "end")


def body(kind, x, y, v):
    """Two-pin symbol centred at x,y; v=True for vertical. Leads end 24 from the centre."""
    t = f'<g transform="translate({x},{y}) rotate({90 if v else 0})">'
    wire = lambda a, b: f'<line class="wire" stroke-width="1.4" x1="{a}" y1="0" x2="{b}" y2="0"/>'
    if kind == "R":
        t += wire(-24, -13) + wire(13, 24) + '<rect class="body" x="-13" y="-5" width="26" height="10"/>'
    elif kind == "C":
        t += wire(-24, -3) + wire(3, 24) + '<path class="sym" stroke-width="2" d="M-3-9V9M3-9V9"/>'
    elif kind == "L":
        t += wire(-24, -18) + wire(18, 24) + '<path class="sym" stroke-width="1.6" d="M-18 0a6 6 0 0 1 12 0a6 6 0 0 1 12 0a6 6 0 0 1 12 0"/>'
    elif kind == "FB":
        t += wire(-24, -12) + wire(12, 24) + '<rect class="fill" x="-12" y="-5" width="24" height="10"/>'
    elif kind == "F":
        t += wire(-24, 24) + '<rect class="none" x="-13" y="-5" width="26" height="10"/>'
    elif kind in ("D", "TVS", "LED"):  # anode at -24, cathode at +24
        bar = "M8-8V8" if kind != "TVS" else "M4-8H8V8H12"
        t += wire(-24, -8) + wire(8, 24) + f'<path class="body" d="M-8-8V8L8 0Z"/><path class="sym" stroke-width="2" d="{bar}"/>'
        if kind == "LED":
            t += '<path class="sym" stroke-width="1.2" d="M0-10l6-7M6-10l6-7"/>'
    elif kind == "SW":
        t += wire(-24, -10) + wire(10, 24) + '<path class="sym" stroke-width="1.6" d="M-10 0L9-8"/><circle class="none" cx="-10" r="2"/><circle class="none" cx="10" r="2"/>'
    elif kind == "JP":
        t += wire(-24, -9) + wire(9, 24) + '<path class="body" d="M-2-7a7 7 0 0 0 0 14ZM2-7a7 7 0 0 1 0 14Z"/>'
    svg.append(t + "</g>")


def two(ref, kind, value, lib, n1, n2, x, y, v=True, ends=(True, True), pins=(1, 2), note=""):
    """Two-pin part. n1 is the top/left net, n2 the bottom/right net."""
    part(ref, value, lib, {pins[0]: n1, pins[1]: n2}, note)
    flip = kind == "TVS" and v
    if flip:
        svg.append(f'<g transform="rotate(180 {x} {y})">')
    body(kind, x, y, v)
    if flip:
        svg.append("</g>")
    if v:
        text(x + 13, y - 2, ref, "ref"); text(x + 13, y + 11, value)
        if ends[0]: end(x, y - 24, n1, "up")
        if ends[1]: end(x, y + 24, n2, "down") if n2 in ("GND", "NC") else text(x, y + 37, n2, "net", "middle")
    else:
        text(x, y - 21 if kind in ("LED",) else y - 10, ref + ("" if kind != "R" else "  " + value), "ref", "middle"); text(x, y + 20, "" if kind == "R" else value, "val", "middle")
        if ends[0]: end(x - 24, y, n1, "l")
        if ends[1]: end(x + 24, y, n2, "r")


def ic(ref, value, lib, x, y, w, left, right, note="", pitch=22, stub=22, bare=()):
    """Box with pins; each pin is (number, name, net) or None for a gap. Nets in `bare` get no label."""
    h = pitch * (max(len(left), len(right)) + 0.6)
    svg.append(f'<rect class="body" x="{x}" y="{y}" width="{w}" height="{h}" rx="2"/>')
    text(x + w / 2, y - 18, ref, "ref", "middle"); text(x + w / 2, y - 5, value, "val", "middle")
    pins, pos = {}, {}
    for side, col in (("l", left), ("r", right)):
        for i, p in enumerate(col):
            if not p:
                continue
            num, name, net = p
            py = y + pitch * (i + 0.8)
            a, b = (x - stub, x) if side == "l" else (x + w, x + w + stub)
            line((a, py), (b, py))
            text((a + b) / 2, py - 3, num, "num", "middle")
            text(x + 5 if side == "l" else x + w - 5, py + 4, name, "pin", "start" if side == "l" else "end")
            tip = a if side == "l" else b
            if net not in bare:
                if net == "GND":
                    text(tip + (-4 if side == "l" else 4), py + 4, "GND", "gnd", "end" if side == "l" else "start")
                else:
                    end(tip, py, net, side)
            pos[str(num)] = (tip, py)
            for n in str(num).split(","):
                pins[n] = net
    part(ref, value, lib, pins, note)
    return pos


def block(x, y, w, h, title):
    svg.append(f'<rect class="block" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>')
    text(x + 14, y + 24, title, "title")


# ---------- 1. power ----------
block(20, 20, 1660, 330, "1. Power: 24 V or USB in, 3.3 V out")
ic("J1", "Micro-Fit 2x2", ("Connector_Generic:Conn_02x02_Odd_Even", "Connector_Molex:Molex_Micro-Fit_3.0_43045-0400_2x02_P3.00mm_Horizontal"),
   50, 105, 80, [], [(1, "+24V", "24V_IN"), (2, "GND", "GND"), (3, "CANH", "CANH"), (4, "CANL", "CANL")], "Robot cable: power and CAN", bare=("24V_IN",))
Y = 122.6
line((152, Y), (190, Y))
two("F1", "F", "0.5 A PTC", ("Device:Polyfuse", "Fuse:Fuse_1812_4532Metric"), "24V_IN", "24V_F", 214, Y, False, (False, False), note="Resettable, hold 0.5 A, rated 33 V or more")
line((238, Y), (340, Y)); dot(280, Y)
line((280, Y), (280, 151))
two("D1", "TVS", "SMAJ28A", ("Diode:SMAJ28A", "Diode_SMD:D_SMA"), "24V_F", "GND", 280, 175, True, (False, True), note="28 V standoff, clamps near 45 V; U1 is rated 65 V")
two("D2", "D", "PMEG6010CEJ", ("Diode:PMEG6010CEJ", "Diode_SMD:D_SOD-323F"), "24V_F", "VIN", 364, Y, False, (False, False), pins=(2, 1), note="60 V Schottky: reverse-polarity block and supply OR")
two("D3", "D", "PMEG6010CEJ", ("Diode:PMEG6010CEJ", "Diode_SMD:D_SOD-323F"), "VBUS", "VIN", 364, 270, False, (True, False), pins=(2, 1), note="USB supply OR; blocks 24 V from reaching the PC")
line((388, 270), (420, 270), (420, Y)); line((388, Y), (640, Y)); dot(420, Y)
two("C1", "C", "2.2u 100V", C12, "VIN", "GND", 450, 170, True, (False, True), note="X7R")
two("C2", "C", "220n 100V", C8, "VIN", "GND", 530, 170, True, (False, True), note="X7R, right at the U1 VIN pin")
for x in (450, 530):
    line((x, Y), (x, 146)); dot(x, Y)
u1 = ic("U1", "LMR36510ADDA", ("Regulator_Switching:LMR36510ADDA", "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias"),
        662, 105, 130, [(2, "VIN", "VIN"), (3, "EN", "VIN"), None, (6, "VCC", "U1_VCC"), ("1,9", "PGND", "GND"), (4, "PG", "GND")],
        [(7, "BOOT", "U1_BOOT"), None, (8, "SW", "U1_SW"), None, (5, "FB", "U1_FB")], "65 V, 1 A synchronous buck, 400 kHz", bare=("VIN", "U1_BOOT", "U1_SW", "U1_FB"))
line((640, Y), (640, u1["3"][1])); dot(640, Y)
two("C3", "C", "1u 16V", C6, "U1_VCC", "GND", 590, 285, note="U1 internal supply")
yb, ys, yf = u1["7"][1], u1["8"][1], u1["5"][1]
line((814, yb), (850, yb), (850, 124)); line((850, yb), (850, yb))
two("C4", "C", "100n 16V", C4, "U1_BOOT", "U1_SW", 850, 144.6, True, (False, False), note="Bootstrap")
line((814, ys), (930, ys)); dot(850, ys)
two("L1", "L", "22u", ("Device:L", "Inductor_SMD:L_Bourns_SRN6045TA"), "U1_SW", "+3V3", 954, ys, False, (False, False), note="Isat 2.4 A or more (U1 max switch limit)")
line((978, ys), (1420, ys))
two("R1", "R", "100k 1%", R4, "+3V3", "U1_FB", 1010, 200, True, (False, False), note="VOUT = 1 V x (1 + 100/43.2) = 3.31 V")
line((1010, ys), (1010, 176)); dot(1010, ys)
line((1010, 224), (1010, 246)); dot(1010, 236); line((814, yf), (880, yf), (880, 236), (1010, 236))
two("R2", "R", "43.2k 1%", R4, "U1_FB", "GND", 1010, 270, True, (False, True), note="Datasheet value for 3.3 V")
for i, x in enumerate((1110, 1200, 1290)):
    two(f"C{5 + i}", "C", "22u 10V", C8, "+3V3", "GND", x, 210, True, (False, True), note="X7R/X5R; datasheet uses 3 x 22 uF")
    line((x, ys), (x, 186)); dot(x, ys)
rail(1370, ys, "+3V3"); dot(1370, ys)
two("FB1", "FB", "600R", ("Device:FerriteBead", "Inductor_SMD:L_0603_1608Metric"), "+3V3", "+3V3A", 1444, ys, False, (False, False), note="Clean analog rail; DCR under 0.5 ohm")
line((1468, ys), (1600, ys)); rail(1600, ys, "+3V3A")
two("C8", "C", "10u 10V", C6, "+3V3A", "GND", 1530, 210, True, (False, True))
line((1530, ys), (1530, 186)); dot(1530, ys)
two("R3", "R", "150k 1%", R4, "VIN", "VIN_SENSE", 70, 262, note="24 V reads 1.5 V; a 45 V surge reads 2.8 V")
two("R4", "R", "10k 1%", R4, "VIN_SENSE", "GND", 150, 272)
two("C9", "C", "100n", C4, "VIN_SENSE", "GND", 230, 282)

# ---------- 2. connections ----------
block(20, 365, 500, 815, "2. CAN FD, USB-C and motor link")
ic("U2", "TCAN3413", ("Gripper:TCAN3413 (custom)", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"), 130, 435, 100,
   [(1, "TXD", "CAN_TX"), (4, "RXD", "CAN_RX"), (8, "STB", "CAN_STB"), (2, "GND", "GND")],
   [(3, "VCC", "+3V3"), (5, "VIO", "+3V3"), (7, "CANH", "CANH"), (6, "CANL", "CANL")], "3.3 V CAN FD, bus pins survive +/-58 V")
two("C10", "C", "100n", C4, "+3V3", "GND", 340, 455)
two("C11", "C", "100n", C4, "+3V3", "GND", 430, 455)
two("R5", "R", "120R", ("Device:R", "Resistor_SMD:R_0603_1608Metric"), "CANH", "CAN_TERM", 110, 605, note="Bus termination")
two("JP1", "JP", "Terminate", ("Jumper:SolderJumper_2_Open", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"), "CAN_TERM", "CANL", 220, 605, note="Close only if this board ends the bus")
ic("D4", "NUP2105L", ("Power_Protection:NUP2105L", "Package_TO_SOT_SMD:SOT-23"), 350, 585, 70, [(1, "K1", "CANH"), (2, "K2", "CANL")], [(3, "A", "GND")], "CAN surge clamp")
ic("J2", "USB-C", ("Connector:USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"), 50, 720, 90, [],
   [("A4,A9,B4,B9", "VBUS", "VBUS"), ("A5", "CC1", "CC1"), ("B5", "CC2", "CC2"), ("A6,B6", "D+", "USB_DP_C"), ("A7,B7", "D-", "USB_DM_C"), ("A8", "SBU1", "NC"), ("B8", "SBU2", "NC"), ("A1,A12,B1,B12,SH", "GND", "GND")],
   "Bench power and programming", stub=84)
two("R6", "R", "5.1k 1%", R4, "CC1", "GND", 320, 745, note="Tells the USB host to supply 5 V")
two("R7", "R", "5.1k 1%", R4, "CC2", "GND", 410, 745)
ic("U3", "USBLC6-2SC6", ("Power_Protection:USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6"), 330, 850, 90,
   [(1, "IO1", "USB_DP_C"), (2, "GND", "GND"), (3, "IO2", "USB_DM_C")], [(6, "IO1", "USB_DP"), (5, "VBUS", "VBUS"), (4, "IO2", "USB_DM")], "USB ESD protection")
ic("J3", "JST-GH 4", ("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal"), 50, 1000, 80, [],
   [(1, "3V3", "+3V3"), (2, "GRIP_OK", "GRIP_OK"), (3, "CLOSING", "CLOSING"), (4, "GND", "GND"), ("MP", "shell", "GND")], "Link to the separate motor controller")
ic("Q1", "2N7002", ("Transistor_FET:2N7002", "Package_TO_SOT_SMD:SOT-23"), 330, 975, 60, [(1, "G", "GRIP_DRV"), (2, "S", "GND")], [(3, "D", "GRIP_OK")], "Open drain. On = safe to close; off, unpowered or cable broken = stop")
two("R8", "R", "100k", R4, "GRIP_DRV", "GND", 290, 1115, note="Keeps Q1 off during reset")
two("R9", "R", "10k", R4, "CLOSING", "CLOSING_MCU", 390, 1095, note="Input protection")
two("R10", "R", "100k", R4, "CLOSING_MCU", "GND", 475, 1105)

# ---------- 3. MCU ----------
block(535, 365, 590, 815, "3. Microcontroller")
L = [(1, "VBAT", "+3V3"), ("23,35,48", "VDD", "+3V3"), (21, "VDDA", "+3V3A"), (20, "VREF+", "+3V3A"), (49, "VSS", "GND"), None,
     (5, "PF0", "OSC_IN"), (6, "PF1", "OSC_OUT"), (7, "NRST", "NRST"), (46, "PB8/BOOT0", "BOOT0"), None,
     (44, "PB6", "CAN_TX"), (43, "PB5", "CAN_RX"), (40, "PC11", "CAN_STB"), (34, "PA12", "USB_DP"), (33, "PA11", "USB_DM"), (18, "PB1", "GRIP_DRV"), (39, "PC10", "CLOSING_MCU"), (10, "PA2", "VIN_SENSE")]
Rr = [(12, "PA4", "ADC_CS"), (13, "PA5", "ADC_SCK"), (14, "PA6", "ADC_MISO"), (15, "PA7", "ADC_MOSI"), (17, "PB0", "ADC_DRDY"),
      (25, "PB12", "IMU_CS"), (26, "PB13", "IMU_SCK"), (27, "PB14", "IMU_MISO"), (28, "PB15", "IMU_MOSI"), (22, "PB10", "IMU_INT"),
      (31, "PA9", "SCL"), (30, "PA8", "SDA"), (32, "PA10", "TOF_XSHUT"), (24, "PB11", "TOF_INT"),
      (36, "PA13", "SWDIO"), (37, "PA14", "SWCLK"), (41, "PB3", "SWO"), (8, "PA0", "LED_STAT"), (9, "PA1", "LED_GRIP")]
ic("U4", "STM32G474CBU6", ("MCU_ST_STM32G4:STM32G474CBUx", "Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm"), 720, 435, 210, L, Rr,
   "170 MHz Cortex-M4F with CAN FD and USB", pitch=20, stub=40)
spare = {2: "PC13", 3: "PC14", 4: "PC15", 11: "PA3", 16: "PC4", 19: "PB2", 29: "PC6", 38: "PA15", 42: "PB4", 45: "PB7", 47: "PB9"}
parts["U4"]["pins"].update({str(k): "NC" for k in spare})
text(825, 842, "Spare, unconnected: " + ", ".join(spare.values()), "val", "middle")
for i, (ref, val, net, lib) in enumerate([("C12", "100n", "+3V3", C4), ("C13", "100n", "+3V3", C4), ("C14", "100n", "+3V3", C4), ("C15", "100n", "+3V3", C4),
                                          ("C16", "4.7u", "+3V3", C6), ("C17", "1u", "+3V3A", C4), ("C18", "100n", "+3V3A", C4)]):
    two(ref, "C", val, lib, net, "GND", 575 + i * 78, 900, note="At the U4 supply pins")
ic("Y1", "24 MHz", ("Device:Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"), 625, 1000, 60, [(1, "X1", "OSC_IN")], [(3, "X2", "OSC_OUT"), ("2,4", "GND", "GND")], "Load 10 pF, 20 ppm")
two("C19", "C", "12p", C4, "OSC_IN", "GND", 590, 1110, note="2 x (10 pF load - 4 pF stray) = 12 pF, C0G")
two("C20", "C", "12p", C4, "OSC_OUT", "GND", 680, 1110, note="C0G")
two("SW1", "SW", "Boot", ("Switch:SW_Push", "Button_Switch_SMD:SW_SPST_B3U-1000P"), "+3V3", "BOOT0", 800, 990, note="Hold at power-up for USB firmware update")
two("R11", "R", "10k", R4, "BOOT0", "GND", 800, 1110)
two("C21", "C", "100n", C4, "NRST", "GND", 880, 1110)
ic("J4", "Tag-Connect", ("Connector:Conn_ARM_SWD_TagConnect_TC2030-NL", "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical"), 990, 975, 60, [],
   [(1, "VCC", "+3V3"), (2, "SWDIO", "SWDIO"), (3, "RST", "NRST"), (4, "SWCLK", "SWCLK"), (5, "GND", "GND"), (6, "SWO", "SWO")], "Debug pads, no part to fit")

# ---------- 4. sensors ----------
block(1140, 365, 540, 815, "4. Sensors")
for n, jy in ((1, 432), (2, 572)):
    ref = f"J{4 + n}"
    ic(ref, f"Load cell {n}", ("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal"), 1160, jy, 60, [],
       [(1, "E+", "+3V3A"), (2, "S+", f"LC{n}_P"), (3, "S-", f"LC{n}_N"), (4, "E-", "GND"), ("MP", "shell", "GND")], f"Finger {n} force", bare=(f"LC{n}_P", f"LC{n}_N", "GND"), pitch=20)
    line((1242, jy + 76), (1242, jy + 96)); dot(1242, jy + 96); gnd(1242, jy + 96)
    yp, yn = jy + 36, jy + 56
    line((1242, yp), (1290, yp)); line((1242, yn), (1254, yn), (1254, yn + 10), (1290, yn + 10))
    r = 12 + 2 * (n - 1)
    two(f"R{r}", "R", "1k", R4, f"LC{n}_P", f"AIN{n}_P", 1314, yp, False, (False, True), note="Input filter, about 750 Hz with the 100n")
    two(f"R{r + 1}", "R", "1k", R4, f"LC{n}_N", f"AIN{n}_N", 1314, yn + 10, False, (False, True))
for i, (ref, v, a, b) in enumerate([("C22", "100n", "AIN1_P", "AIN1_N"), ("C23", "10n", "AIN1_P", "GND"), ("C24", "10n", "AIN1_N", "GND"),
                                    ("C25", "100n", "AIN2_P", "AIN2_N"), ("C26", "10n", "AIN2_P", "GND"), ("C27", "10n", "AIN2_N", "GND")]):
    two(ref, "C", v, C4, a, b, 1450 + (i % 3) * 82, 470 + (i // 3) * 130, note="C0G or X7R, next to U5")
ic("U5", "ADS1220IPWR", ("Analog_ADC:ADS1220xPW", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"), 1218, 740, 100,
   [(11, "AIN0", "AIN1_P"), (10, "AIN1", "AIN1_N"), (7, "AIN2", "AIN2_P"), (6, "AIN3", "AIN2_N"), (9, "REFP0", "+3V3A"), (8, "REFN0", "GND"), (12, "AVDD", "+3V3A"), (5, "AVSS", "GND")],
   [(2, "CS", "ADC_CS"), (1, "SCLK", "ADC_SCK"), (15, "DOUT", "ADC_MISO"), (16, "DIN", "ADC_MOSI"), (14, "DRDY", "ADC_DRDY"), (3, "CLK", "GND"), (13, "DVDD", "+3V3"), (4, "DGND", "GND")],
   "24-bit, 2 bridges, reference = bridge supply", pitch=18)
two("C28", "C", "100n", C4, "+3V3A", "GND", 1180, 950)
two("C29", "C", "100n", C4, "+3V3", "GND", 1260, 950)
ic("U6", "ISM330DHCX", ("Sensor_Motion:ISM330DHCX", "Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y"), 1530, 740, 80,
   [(12, "CS", "IMU_CS"), (13, "SCL", "IMU_SCK"), (1, "SDO", "IMU_MISO"), (14, "SDA", "IMU_MOSI"), (4, "INT1", "IMU_INT"), (9, "INT2", "NC")],
   [(8, "VDD", "+3V3"), (5, "VDDIO", "+3V3"), ("6,7", "GND", "GND"), (2, "SDx", "GND"), (3, "SCx", "GND"), ("10,11", "AUX", "NC")], "Slip vibration and shock", pitch=18, stub=26)
two("C30", "C", "100n", C4, "+3V3", "GND", 1500, 950)
two("C31", "C", "100n", C4, "+3V3", "GND", 1590, 950)
ic("U7", "VL53L1X", ("Sensor_Distance:VL53L1CXV0FY1", "Sensor_Distance:ST_VL53L1x"), 1262, 1050, 84,
   [(9, "SDA", "SDA"), (10, "SCL", "SCL"), (5, "XSHUT", "TOF_XSHUT"), (7, "GPIO1", "TOF_INT"), (8, "DNC", "NC")],
   [("1,11", "AVDD", "+3V3"), ("2,3,4,6,12", "GND", "GND")], "Looks out between the fingers", pitch=18, stub=48)
two("C32", "C", "100n", C4, "+3V3", "GND", 1340, 950)
two("C33", "C", "4.7u", C6, "+3V3", "GND", 1420, 950)
for i, (ref, v, net) in enumerate([("R16", "2.2k", "SDA"), ("R17", "2.2k", "SCL"), ("R18", "10k", "TOF_XSHUT"), ("R19", "10k", "TOF_INT")]):
    two(ref, "R", v, R4, "+3V3", net, 1450 + (i % 2) * 75, 1045 + (i // 2) * 88, note="Pull-up")
ic("J7", "I2C (Qwiic)", ("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"), 1578, 1050, 44, [],
   [(1, "GND", "GND"), (2, "3V3", "+3V3"), (3, "SDA", "SDA"), (4, "SCL", "SCL"), ("MP", "shell", "GND")], "Add-ons: finger touch pads, jaw position sensor", pitch=20)

# ---------- 5. status ----------
LEDL = ("Device:LED", "LED_SMD:LED_0603_1608Metric")
part("R20", "1k", R4, {1: "LED_STAT", 2: "LED1_A"}, "About 1.3 mA")
part("D5", "Green", LEDL, {2: "LED1_A", 1: "GND"}, "Status")
part("R21", "1k", R4, {1: "LED_GRIP", 2: "LED2_A"}, "")
part("D6", "Amber", LEDL, {2: "LED2_A", 1: "GND"}, "Object gripped")
for ref, d, net, col, y in (("R20", "D5", "LED_STAT", "Green", 1136), ("R21", "D6", "LED_GRIP", "Amber", 1166)):
    x = 975
    body("R", x + 24, y, False); body("LED", x + 72, y, False)
    text(x - 3, y + 4, net, "net", "end"); text(x + 24, y - 8, ref + " 1k", "val", "middle"); text(x + 100, y - 6, f"{d} {col}", "val")
    text(x + 100, y + 8, "GND", "gnd")
for i in range(1, 5):
    part(f"H{i}", "M3", ("Mechanical:MountingHole_Pad", "MountingHole:MountingHole_3.2mm_M3_Pad_Via"), {1: "GND"}, "Mounting hole")

# ---------- checks ----------
nets = collections.defaultdict(list)
for ref, p in parts.items():
    for pin, net in p["pins"].items():
        nets[net].append(f"{ref}.{pin}")
errors = [f"net {n} has only {v}" for n, v in nets.items() if n != "NC" and len(v) < 2]
expect = {"U1": 9, "U2": 8, "U3": 6, "U4": 49, "U5": 16, "U6": 14, "U7": 12, "J2": 17, "Y1": 4, "J4": 6}
errors += [f"{r} has {len(parts[r]['pins'])} pins, expected {n}" for r, n in expect.items() if len(parts[r]["pins"]) != n]
print(f"{len(parts)} parts, {len(nets) - 1} nets, {len(errors)} problems")
print("\n".join(errors))

# ---------- output ----------
W, H = 1700, 1200
style = """text{font-family:Arial,Helvetica,sans-serif}.title{font-size:17px;font-weight:bold;fill:#1b3a5c}.ref{font-size:12px;font-weight:bold;fill:#7a1f1f}
.val{font-size:11px;fill:#333}.pin{font-size:11px;fill:#222}.num{font-size:8px;fill:#777}.net{font-size:11px;font-weight:bold;fill:#0b5fa5}.gnd{font-size:10px;fill:#555}
.wire{stroke:#1c7c3c;fill:none}.sym{stroke:#7a1f1f;fill:none;stroke-width:1.6}.nc{stroke:#0b5fa5;fill:none}.body{stroke:#7a1f1f;fill:#fff8d6;stroke-width:1.3}
.fill{stroke:#7a1f1f;fill:#d9b98c}.none{stroke:#7a1f1f;fill:none;stroke-width:1.3}.dot{fill:#1c7c3c}.block{fill:none;stroke:#9aa7b5;stroke-dasharray:7 5}"""
(ROOT / "docs").mkdir(exist_ok=True); (ROOT / "specs").mkdir(exist_ok=True)
(ROOT / "docs/schematic-draft.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><title>Gripper sensor board, draft schematic</title><style>{style}</style>'
    f'<rect width="{W}" height="{H}" fill="#fff"/>' + "\n".join(svg) + "</svg>", encoding="utf-8")
key = lambda r: (r.rstrip("0123456789"), int(r.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")))
bom = ["# BOM: Gripper Sensor Board", "", "Generated by `tools/build_schematic.py`. Do not edit by hand.", "",
       "## Constraints", "- Input: 24 V nominal on J1, or 5 V USB-C for the bench", "- Role: sense only; a separate controller drives the DC gearmotor",
       "- Layers: 4", "- Board size: 55 x 42 mm", "- IPC class: 2 (default)", "",
       "## Components", "| Ref | Value | Symbol | Footprint | Notes |", "|---|---|---|---|---|"]
bom += [f"| {r} | {p['value']} | {p['sym']} | {p['fp']} | {p['note']} |" for r, p in sorted(parts.items(), key=lambda i: key(i[0]))]
(ROOT / "specs/bom.md").write_text("\n".join(bom) + "\n", encoding="utf-8")
nl = ["# Netlist (draft)", "", "Generated by `tools/build_schematic.py`.", "", "| Net | Pins |", "|---|---|"] + [f"| {n} | {', '.join(v)} |" for n, v in sorted(nets.items())]
(ROOT / "specs/netlist.md").write_text("\n".join(nl) + "\n", encoding="utf-8")
sys.exit(bool(errors))
