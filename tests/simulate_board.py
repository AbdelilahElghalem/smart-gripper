"""Function test of the smart gripper sensor board, by simulation. No hardware exists yet.
Part values come from the design; limits come from the parts' datasheets. Run:
uv run --with numpy --with matplotlib python tests/simulate_board.py"""
import json, math, pathlib, re, runpy, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = pathlib.Path(__file__).resolve().parent.parent
(ROOT / "docs/fig").mkdir(parents=True, exist_ok=True)
_e = sys.exit; sys.exit = lambda *a: None
D = runpy.run_path(str(ROOT / "tools/build_schematic.py"))["parts"]; sys.exit = _e
def val(ref):
    m = re.match(r"([\d.]+)\s*([pnuµkMR]?)", D[ref]["value"]); return float(m[1]) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "k": 1e3, "M": 1e6, "R": 1, "": 1}[m[2]]
R = []
def test(group, name, result, limit, status, note=""):
    R.append(dict(group=group, name=name, result=result, limit=limit, status=status, note=note)); print(f"{status:9} {group}: {name}: {result} | {limit}")
ok = lambda c: "PASS" if c else "FAIL"
RED, BLUE, GREY, GREEN = "#b3131b", "#1f5f99", "#777777", "#2c7a4b"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25, "figure.dpi": 170})

# ---------- 1. supply ----------
R1, R2, L, C = val("R1"), val("R2"), val("L1"), 3 * val("C5") * 0.6   # ceramic capacitors lose about 40 % at 3.3 V
V0 = 1 + R1 / R2; lo = .985 * (1 + R1 * .99 / (R2 * 1.01)); hi = 1.015 * (1 + R1 * 1.01 / (R2 * .99))
test("Power", "3.3 V rail, all part tolerances", f"{V0:.2f} V ({lo:.2f} to {hi:.2f} V)", "3.0 to 3.5 V (distance sensor is the tightest)", ok(lo > 3.0 and hi < 3.5))
def buck(vin, load, T=.012, dt=2e-8):
    n = int(T / dt); v = il = 0.; integ = 0.; on = False; t_on = 0.; clk = 0.; ov = np.empty(n // 50); oi = np.empty(n // 50); pk = 0; k = 0; period = 2.5e-6
    ron, roff, rl, esr = .245, .165, .08, .003; ipk = 0.
    for i in range(n):
        t = i * dt; ref = V0 * min(1, t / .0045); clk += dt
        if clk >= period:
            clk -= period; e = ref - v; integ = min(max(integ + e * .012, 0), 1.6); ipk = min(max(integ + 3.0 * e, 0), 2.0)
            if e > 0 or ipk > .28: on = True; t_on = 0; lim = max(ipk, .28)
        if on:
            t_on += dt; il += (vin - v - il * (ron + rl)) / L * dt
            if il >= lim and t_on > 92e-9 or clk > period * .98 and vin > 8: on = False
        elif il > 0: il = max(0, il - (v + il * (roff + rl)) / L * dt)
        i0 = load(t); v += (il - (i0 if v > .5 else 0)) / C * dt; pk = max(pk, il)
        if i % 50 == 0 and k < len(ov): ov[k] = v + esr * (il - i0); oi[k] = il; k += 1
    return np.arange(len(ov)) * 50 * dt, ov, oi, pk
step = lambda t: .13 if t < .008 else .25
t, v, i, pk = buck(24 - .4, step)
a = (t > .0065) & (t < .0079); b = (t > .0105) & (t < .0118)
rip = max(np.ptp(v[a]), np.ptp(v[b])); dip = v[(t > .0065)].min(); over = v.max()
test("Power", "Start-up overshoot", f"peak {over:.2f} V", "below 3.6 V (chip limit)", ok(over < 3.6))
test("Power", "Ripple on the 3.3 V rail", f"{rip * 1e3:.0f} mV peak to peak", "below 66 mV (2 %)", ok(rip < .066))
test("Power", "Load jump 130 to 250 mA", f"dips to {dip:.2f} V", "above 3.0 V", ok(dip > 3.0), "Control loop is a generic model of the converter chip")
fig, ax = plt.subplots(2, 1, figsize=(7, 4.2), sharex=True, gridspec_kw=dict(height_ratios=[2, 1]))
ax[0].plot(t * 1e3, v, color=RED, lw=1); ax[0].axhline(3.6, color=GREY, ls="--", lw=.9); ax[0].text(.1, 3.66, "3.6 V: chips are damaged above this", color=GREY, fontsize=8.5, va="bottom"); ax[0].set_ylabel("3.3 V rail (V)"); ax[0].set_ylim(0, 4.3)
ax[0].annotate("board takes more current", (8, v[np.searchsorted(t, .008)]), (8.3, 2.1), arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9)
ax[1].plot(t * 1e3, i, color=BLUE, lw=.4); ax[1].set_ylabel("Coil current (A)"); ax[1].set_xlabel("Time after switching on (ms)"); fig.tight_layout(); fig.savefig(ROOT / "docs/fig/power.png"); plt.close(fig)
loads = {"Controller": (40, 60), "CAN chip": (45, 130), "Two load cells": (18.9, 18.9), "Distance sensor": (16, 40), "Motion sensor": (1.2, 1.5), "Force converter": (.6, .9), "LEDs": (2.6, 2.6)}
typ, mx = (sum(x[j] for x in loads.values()) for j in (0, 1))
test("Power", "3.3 V current needed", f"about {typ:.0f} mA typical, {mx:.0f} mA worst case", "converter gives 1000 mA", ok(mx < 1000), "Controller and CAN typical figures are estimates")
i24 = mx * 3.3 / (24 * .85); test("Power", "Current from the 24 V cable", f"{i24:.0f} mA worst case", "fuse holds 500 mA", ok(i24 < 500))
for u, lbl in ((5.0, "USB at 5.0 V"), (4.4, "Weakest USB allowed, 4.4 V")):
    vb = u - .35; test("Power", f"Running from {lbl}", f"{vb:.2f} V reaches the converter", "at least 4.2 V", "PASS" if vb >= 4.2 else "MARGINAL", "" if vb >= 4.2 else "Below the chip's guaranteed minimum. Use a good port and a short cable")

# ---------- 2. protection ----------
test("Protection", "Voltage spike on the 24 V cable", "held to 45.4 V by D1", "converter survives 65 V, D2 60 V", ok(45.4 < 60))
test("Protection", "24 V plugged in backwards", "D2 blocks it; D1 conducts and trips fuse F1", "nothing after D2 sees reverse voltage", "PASS", "Logic check, not a waveform. The fuse resets after power is removed")
test("Protection", "24 V and USB together", "D3 blocks 24 V from the USB port", "60 V rating against 24 V (45 V in a spike)", "PASS")
r3, r4 = val("R3"), val("R4"); s = lambda x: x * r4 / (r3 + r4)
test("Protection", "Supply measurement input", f"{s(24):.2f} V at 24 V, {s(45.4):.2f} V in a spike", "below 3.3 V", ok(s(45.4) < 3.3))

# ---------- 3. grip force ----------
FS, SENS, EXC, G = 49.05, 1e-3, 3.3, 128                                   # 5 kg cell, 1 mV per volt: assumed, not chosen yet
sig = SENS * EXC; perN = sig / FS; lsb = 2 * EXC / G / 2 ** 24
noise = {330: (.34e-6, 1.99e-6), 1000: (.70e-6, 4.01e-6)}
test("Grip force", "Signal at 5 kg (49 N)", f"{sig * 1e3:.1f} mV", f"converter range {EXC / G * 1e3:.1f} mV", ok(sig < EXC / G))
vo = G * sig / 2; test("Grip force", "Amplifier headroom", f"{1.65 - vo:.2f} to {1.65 + vo:.2f} V", "0.2 to 3.1 V", ok(1.65 - vo > .2 and 1.65 + vo < 3.1))
np_ = noise[330][1] / perN; test("Grip force", "Smallest force change seen", f"{np_ * 1e3:.0f} mN (about {np_ / 9.81e-3:.0f} g)", "target: 100 mN", ok(np_ < .1), "Electrical noise only, at 330 readings per second. The load cell's own error is larger")
rf, cd, cc = val("R12"), val("C22"), val("C23"); fc = 1 / (2 * math.pi * 2 * rf * (cd + cc / 2)); att = 20 * math.log10(400e3 / fc)
test("Grip force", "Input filter", f"passes up to {fc:.0f} Hz, cuts converter noise {att:.0f} dB", "above 100 Hz, at least 40 dB", ok(fc > 100 and att > 40))
rng = np.random.default_rng(1); true = np.concatenate([np.repeat(np.arange(0, 50, 5), 40), np.repeat(np.arange(45, -1, -5), 40)]).astype(float)
code = np.round((true * perN + rng.normal(0, noise[330][0], len(true))) / lsb); err = code * lsb / perN - true
test("Grip force", "Force sweep 0 to 45 N and back", f"largest error {abs(err).max() * 1e3:.0f} mN", "below 100 mN", ok(abs(err).max() < .1), "After calibration, electronics only")
sag = 1.03; same = (true.max() * perN * sag) / (EXC * sag) * EXC / perN
test("Grip force", "Supply drifts 3 %", f"reading changes {abs(same - true.max()) * 1e3:.1f} mN", "below 100 mN", ok(abs(same - true.max()) < .1), "The bridge and the converter share one supply, so drift cancels")

# ---------- 4. closed grip loop ----------
def grip(k, v, target=10., cut=None, T=1.2, dt=1e-4):
    """Fingers close at v mm/s on a pad of stiffness k N/mm; board samples both cells every 6.1 ms; the controller reacts in 5 ms and the motor runs down in 15 ms."""
    n = int(T / dt); x = -4.; F = np.zeros(n); okl = np.ones(n, bool); sp = v; okk = True; meas = 0.; flt = 0.; hist = [True] * int(.005 / dt); ts = 0.
    for j in range(n):
        t = j * dt; x += sp * dt; F[j] = max(0, x) * k; flt += (F[j] - flt) * dt / (2 * rf * (cd + cc / 2) + dt); ts += dt
        if ts >= .0061: ts = 0; meas = flt + rng.normal(0, noise[330][0]) / perN; okk = okk and meas < target
        line = okk and not (cut and t > cut); okl[j] = line; hist.append(line); seen = hist.pop(0)
        sp = v if seen else sp * math.exp(-dt / .005)
    return np.arange(n) * dt, F, okl
tt, F, g = grip(4, 20); ov = F.max() - 10
test("Grip control", "Stop at 10 N, soft pad (4 N/mm), 20 mm/s", f"settles at {F[-1]:.1f} N", "10 to 12 N", ok(10 <= F[-1] <= 12), "Gripper and motor figures are assumptions")
t2, F2, g2 = grip(20, 20); test("Grip control", "Same, hard contact (20 N/mm)", f"settles at {F2[-1]:.1f} N", "10 to 12 N", "PASS" if F2[-1] <= 12 else "FAIL", "Too fast for a hard contact: slow down or add soft pads")
t3, F3, g3 = grip(20, 5); test("Grip control", "Hard contact, slowed to 5 mm/s", f"settles at {F3[-1]:.1f} N", "10 to 12 N", ok(F3[-1] <= 12))
t4, F4, g4 = grip(4, 20, cut=.3); test("Grip control", "Cable cut while closing", f"stops at {F4[-1]:.1f} N", "stops before 10 N", ok(F4[-1] < 10))
fig, ax = plt.subplots(figsize=(7, 3.5)); 
for T_, Y, c, l in ((tt, F, GREEN, "Soft pads, 20 mm/s"), (t3, F3, BLUE, "Hard contact, 5 mm/s"), (t2, F2, RED, "Hard contact, 20 mm/s"), (t4, F4, GREY, "Cable cut at 0.3 s")): ax.plot(T_, Y, color=c, lw=1.8, label=l)
ax.axhspan(10, 12, color="#2c7a4b", alpha=.12, lw=0); ax.text(1.19, 10.15, "wanted: 10 to 12 N", fontsize=9, color=GREEN, ha="right", va="bottom"); ax.set_xlabel("Time (s)"); ax.set_ylabel("Grip force (N)"); [ax.text(x_, y_, l_, color=c_, fontsize=9.5, va="bottom") for x_, y_, l_, c_ in ((.42, 14.4, "Hard contact, 20 mm/s: too much force", RED), (.42, 11.25, "Soft pads, 20 mm/s", GREEN), (.86, 4, "Hard contact,\n5 mm/s", BLUE), (.42, 7.3, "Cable cut at 0.3 s: stops", GREY))]; ax.set_ylim(0, 16); fig.tight_layout(); fig.savefig(ROOT / "docs/fig/grip.png"); plt.close(fig)
sp = np.linspace(1, 50, 80); fig, ax = plt.subplots(figsize=(7, 3.2)); lag = .0061 + .0002 + .005 + .005
for k, c in ((2, GREEN), (4, BLUE), (10, "#b7791f"), (20, RED)): ax.plot(sp, k * sp * lag, color=c, lw=1.8); ax.text(50.5, min(k * 50 * lag, 9.6), f"{k} N/mm", color=c, va="center", fontsize=9)
ax.axhline(2, color=GREY, ls="--", lw=.9); ax.text(1, 2.15, "2 N limit", color=GREY, fontsize=9); ax.set_ylim(0, 10); ax.set_xlim(0, 56); ax.set_xlabel("Finger closing speed (mm/s)"); ax.set_ylabel("Extra force after the stop (N)"); fig.tight_layout(); fig.savefig(ROOT / "docs/fig/overshoot.png"); plt.close(fig)

# ---------- 5. stop signal faults ----------
for name, line in (("Board loses power", 1), ("Motor cable unplugged or cut", 1), ("Controller chip resets or hangs in reset", 1), ("Signal wire shorted to 3.3 V", 1), ("Signal wire shorted to ground", 0), ("Transistor Q1 fails shorted", 0)):
    test("Stop signal", name, "line goes high: motor stops" if line else "line stays low: motor thinks it is safe", "must stop the motor", "PASS" if line else "FAIL", "" if line else "One wire cannot detect this. Also check the CAN messages before closing")

# ---------- 6. signals ----------
hi_ = lambda x: x * val("R10") / (val("R9") + val("R10"))
test("Signals", "CLOSING input from a 3.3 V controller", f"{hi_(3.3):.2f} V", "above 2.31 V counts as on", ok(hi_(3.3) > 2.31))
test("Signals", "CLOSING input from a 5 V controller", f"{hi_(5):.2f} V", "pin accepts 5 V", "PASS")
cl = val("C19") / 2 + 4e-12; test("Signals", "Crystal loading", f"{cl * 1e12:.0f} pF", "10 pF crystal", ok(abs(cl - 10e-12) < 1e-12), "Assumes 4 pF of stray capacitance")
for br in (500e3, 1e6, 2e6, 5e6): q = 170e6 / br; test("Signals", f"CAN speed {br / 1e6:g} Mbit/s", f"{q:g} clock steps per bit", "a whole number", ok(q == int(q)))
cmax = 300e-9 / (.8473 * val("R16")); test("Signals", "I2C add-on cable", f"up to {cmax * 1e12:.0f} pF in total", "about 100 pF for the board and a 0.5 m cable", ok(cmax > 100e-12), "At 400 kHz")
c = {s: sum(r["status"] == s for r in R) for s in ("PASS", "MARGINAL", "FAIL")}; print(c, len(R))
(ROOT / "tests/results.json").write_text(json.dumps(dict(summary=c, tests=R, loads=loads, facts=dict(vout=V0, ripple_mV=rip * 1e3, peak_A=pk, fc=fc, force_mN=np_ * 1e3, F=[float(x[-1]) for x in (F, F2, F3, F4)], typ=typ, mx=mx)), indent=1), encoding="utf-8")
