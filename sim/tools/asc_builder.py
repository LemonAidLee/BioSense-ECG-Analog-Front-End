"""Build the BioSense ECG AFE LTspice schematics (.asc) stage by stage.

Each stage is a function drawn in local coordinates (LTspice grid units, y down)
and placed at a fixed offset, so every bench shows a stage in the same spot.
Net names follow the lab guide (Step 15): VCC, VREF, BODY, RA, LA, RL, INP, INN,
A1OUT, A2OUT, VCM, IA_OUT, HP, G_OUT, SK_A, SK_B, OUT, RLD_AMP, RLD_X, LO_HI, LO_LO.
"""
from __future__ import annotations

from pathlib import Path

ROT = {
    "R0": lambda x, y: (x, y), "R90": lambda x, y: (-y, x),
    "R180": lambda x, y: (-x, -y), "R270": lambda x, y: (y, -x),
    "M0": lambda x, y: (-x, y), "M90": lambda x, y: (-y, -x),
    "M180": lambda x, y: (x, -y), "M270": lambda x, y: (y, x),
}
PINS = {
    "res": {"A": (16, 16), "B": (16, 96)},
    "cap": {"A": (16, 0), "B": (16, 64)},
    "voltage": {"+": (0, 16), "-": (0, 96)},
    "current": {"+": (0, 0), "-": (0, 80)},
    "opamp3": {"-": (-32, 48), "+": (-32, 80), "out": (32, 64)},
    "opamp5": {"-": (-32, 48), "+": (-32, 80), "out": (32, 64), "V+": (0, 32), "V-": (0, 96)},
    "sw": {"A": (0, 16), "B": (0, 96), "NC+": (-48, 80), "NC-": (-48, 32)},
    # LT6020-style symbol: origin at the body centre
    "opamp5c": {"-": (-48, -16), "+": (-48, 16), "out": (48, 0), "V+": (-16, -48), "V-": (-16, 48)},
    # UniversalOpAmp2 symbol: origin at the body centre
    "opamp5u": {"-": (-32, -16), "+": (-32, 16), "out": (32, 0), "V+": (0, -32), "V-": (0, 32)},
}
# Symbols whose geometry differs from the classic opamp2 layout: (pin table, origin shift so
# that the inputs land exactly where the classic layout puts them).
GEOM = {"LT6020": ("opamp5c", (16, 64)), "UniversalOpAmp2": ("opamp5u", (0, 64))}
# OPA2333 datasheet values loaded into LTspice's behavioural UniversalOpAmp2 (rail-to-rail in/out)
OPA2333_LIKE = ("SYMATTR Value2 Avol=1Meg GBW=350k Slew=160k",
                "SYMATTR SpiceLine Ilimit=5m Rail=0 Vos=10u",
                "SYMATTR SpiceLine2 En=55n Enk=0 In=0 Ink=0 Rin=500Meg")


HIDE = ("WINDOW 3 0 0 Invisible 2", "WINDOW 123 0 0 Invisible 2", "WINDOW 39 0 0 Invisible 2",
        "WINDOW 40 0 0 Invisible 2")   # op-amp model text hidden (named in the sheet header)


def P(o, x, y):
    return (o[0] + x, o[1] + y)


class Sheet:
    def __init__(self, opamp: str = "LT6020"):
        self.opamp_model = opamp          # 'ideal', 'ADA4528-1', 'LT1013', ...
        self.wires, self.flags, self.syms, self.texts = [], [], [], []
        self.header, self.dirs = [], []   # placed around the circuit at save time

    # ---- primitives -------------------------------------------------
    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            assert a[0] == b[0] or a[1] == b[1], f"non-Manhattan wire {a}->{b}"
            if a != b:
                self.wires.append((a, b))

    def flag(self, p, name):
        self.flags.append((p, name))

    def gnd(self, p):
        self.flag(p, "0")

    def sym(self, kind, path, name, value, org, rot="R0", windows=()):
        self.syms.append((path, org, rot, name, value, windows))
        f = ROT[rot]
        return {k: (org[0] + f(*v)[0], org[1] + f(*v)[1]) for k, v in PINS[kind].items()}

    def text(self, p, s, directive=True, size=2):
        self.texts.append((p, ("!" if directive else ";") + s, size))

    # ---- placed parts (pin A/top/left given) ------------------------
    def rv(self, name, val, top, left_text=False):   # vertical resistor, top -> top+80
        w = ("WINDOW 0 -4 40 Right 2", "WINDOW 3 -4 76 Right 2") if left_text else ()
        return self.sym("res", "res", name, val, (top[0] - 16, top[1] - 16), windows=w)

    def rh(self, name, val, left):           # horizontal resistor, left -> left+80
        return self.sym("res", "res", name, val, (left[0] + 96, left[1] - 16), "R90",
                        ("WINDOW 0 0 56 VBottom 2", "WINDOW 3 32 56 VTop 2"))

    def cv(self, name, val, top, left_text=False):   # vertical capacitor, top -> top+64
        w = ("WINDOW 0 -4 56 Right 2", "WINDOW 3 -4 80 Right 2") if left_text else ()
        return self.sym("cap", "cap", name, val, (top[0] - 16, top[1]), windows=w)

    def ch(self, name, val, left):           # horizontal capacitor, left -> left+64
        return self.sym("cap", "cap", name, val, (left[0] + 64, left[1] - 16), "R90",
                        ("WINDOW 0 0 32 VBottom 2", "WINDOW 3 32 32 VTop 2"))

    def vsrc(self, name, val, top, text="right"):     # + at top, - at top+80
        w = (("WINDOW 0 -36 40 Right 2", "WINDOW 3 -36 76 Right 2") if text == "left"
             else ("WINDOW 0 36 40 Left 2", "WINDOW 3 36 76 Left 2"))
        return self.sym("voltage", "voltage", name, val, (top[0], top[1] - 16),
                        windows=w + ("WINDOW 123 0 0 Left 0", "WINDOW 39 0 0 Left 0"))

    def vsrc_up(self, name, val, top, text="right"):  # - at top, + at top+80
        # R180 mirrors justification: 'Right' at -x ends up as left-justified text right of the symbol
        w = (("WINDOW 0 36 76 Left 2", "WINDOW 3 36 40 Left 2") if text == "left"
             else ("WINDOW 0 -36 76 Right 2", "WINDOW 3 -36 40 Right 2"))
        return self.sym("voltage", "voltage", name, val, (top[0], top[1] + 96), "R180",
                        w + ("WINDOW 123 0 0 Left 0", "WINDOW 39 0 0 Left 0"))

    def isrc(self, name, val, top):          # + at top, - at top+80
        return self.sym("current", "current", name, val, top)

    def opamp(self, name, org, model=None):
        model = model or self.opamp_model
        if model == "ideal":
            return self.sym("opamp3", "OpAmps\\opamp", name, None, org)
        attrs = ()
        if model == "OPA2333_like":
            model, attrs = "UniversalOpAmp2", OPA2333_LIKE
        table, (dx, dy) = GEOM.get(model, ("opamp5", (0, 0)))
        p = self.sym(table, f"OpAmps\\{model}", name, None, (org[0] + dx, org[1] + dy), windows=attrs + HIDE)
        self.flag(p["V+"], "VCC")
        self.gnd(p["V-"])
        return p

    # ---- output -----------------------------------------------------
    def save(self, path: Path, w=3200, h=2200):
        pts = [p for wr in self.wires for p in wr] + [p for p, _ in self.flags] + [s[1] for s in self.syms]
        x0 = min(p[0] for p in pts) - 48
        y0 = min(p[1] for p in pts) - 64
        y1 = max(p[1] for p in pts) + 160
        dirs = list(self.dirs) + ([".lib opamp.sub"] if self.opamp_model == "ideal" else [])
        for i, (s, sz) in enumerate(reversed(self.header)):
            self.texts.append(((x0, y0 - 56 - 48 * i), ";" + s, sz))
        for i, d in enumerate(dirs):
            self.texts.append(((x0, y1 + 40 * i), d if d[0] in "!;" else "!" + d, 2))
        out = ["Version 4", f"SHEET 1 {w} {h}"]
        out += [f"WIRE {a[0]} {a[1]} {b[0]} {b[1]}" for a, b in self.wires]
        out += [f"FLAG {p[0]} {p[1]} {n}" for p, n in self.flags]
        for spath, org, rot, name, val, wins in self.syms:
            out.append(f"SYMBOL {spath} {org[0]} {org[1]} {rot}")
            out += list(wins)
            out.append(f"SYMATTR InstName {name}")
            if val is not None:
                out.append(f"SYMATTR Value {val}")
        out += [f"TEXT {p[0]} {p[1]} Left {sz} {s}" for p, s, sz in self.texts]
        path.write_text("\n".join(out) + "\n", encoding="ascii")
        return path


# =====================================================================
# Stages (same layout as figures/circuit_build_up.tex)
# =====================================================================
def st_supply(s, o):
    v = s.vsrc("VCC1", "5", o)
    s.flag(v["+"], "VCC"); s.gnd(v["-"])


def st_vref(s, o):
    """R601/R602 divider, C601, follower U6 -> VREF (Step 2)."""
    r1 = s.rv("R601", "100k", P(o, 128, 0)); s.flag(r1["A"], "VCC")
    s.rv("R602", "100k", P(o, 128, 80)); s.gnd(P(o, 128, 160))
    s.cv("C601", "10u", P(o, 224, 80)); s.gnd(P(o, 224, 144))
    s.wire(P(o, 128, 80), P(o, 224, 80))
    u = s.opamp("U6", P(o, 352, 0))
    s.wire(P(o, 224, 80), u["+"])
    s.wire(u["out"], P(o, 416, 64))
    s.wire(P(o, 416, 64), P(o, 416, -16), P(o, 304, -16), P(o, 304, 48), u["-"])
    s.wire(P(o, 416, 64), P(o, 480, 64)); s.flag(P(o, 480, 64), "VREF")


def st_inamp(s, o, rdiff=("10k", "10k", "10k", "10k")):
    """Three-op-amp in-amp with input resistors and lead-off pull-downs (Steps 3, 11)."""
    ua = s.opamp("U1A", P(o, 0, 0))
    ub = s.opamp("U1B", P(o, 0, 480))
    # inputs: RA -> Rin -> INN -> U1A(+), LA -> Rin -> INP -> U1B(+)
    for tag, y, u, node in (("RA", 80, ua, "INN"), ("LA", 560, ub, "INP")):
        s.rh(f"Rin_{tag}", "{Rin}", P(o, -400, y))
        s.wire(P(o, -320, y), P(o, -240, y)); s.wire(P(o, -240, y), u["+"])
        s.rv(f"Rpd_{tag}", "100Meg", P(o, -240, y)); s.gnd(P(o, -240, y + 80))
        s.flag(P(o, -240, y), node)
    # Rf - RG/2 - RG/2 - Rf chain
    s.wire(ua["out"], P(o, 128, 64))
    s.rv("R105", "20k", P(o, 128, 64))
    s.wire(P(o, 128, 144), P(o, 128, 224))
    s.rv("R107", "4.99k", P(o, 128, 224))
    s.rv("R108", "4.99k", P(o, 128, 304))
    s.wire(P(o, 128, 384), P(o, 128, 464))
    s.rv("R106", "20k", P(o, 128, 464))
    s.wire(ub["out"], P(o, 128, 544))
    s.wire(P(o, 128, 144), P(o, -64, 144), P(o, -64, 48), ua["-"])
    s.wire(P(o, 128, 464), P(o, -64, 464), P(o, -64, 528), ub["-"])
    s.wire(P(o, 128, 304), P(o, 64, 304)); s.flag(P(o, 64, 304), "VCM")
    # difference stage U1C
    uc = s.opamp("U1C", P(o, 448, 240))
    s.wire(P(o, 128, 64), P(o, 224, 64), P(o, 224, 224), P(o, 256, 224))
    s.flag(P(o, 224, 64), "A1OUT")
    s.rh("R101", rdiff[0], P(o, 256, 224))
    s.wire(P(o, 336, 224), P(o, 384, 224))
    s.wire(P(o, 384, 224), P(o, 384, 288), uc["-"])
    s.wire(P(o, 384, 224), P(o, 384, 128))
    s.rh("R102", rdiff[1], P(o, 384, 128))
    s.wire(P(o, 464, 128), P(o, 512, 128), P(o, 512, 304))
    s.wire(uc["out"], P(o, 512, 304))
    s.wire(P(o, 512, 304), P(o, 576, 304)); s.flag(P(o, 576, 304), "IA_OUT")
    s.wire(P(o, 128, 544), P(o, 224, 544), P(o, 224, 384), P(o, 256, 384))
    s.flag(P(o, 224, 544), "A2OUT")
    s.rh("R103", rdiff[2], P(o, 256, 384))
    s.wire(P(o, 336, 384), P(o, 384, 384))
    s.wire(P(o, 384, 384), P(o, 384, 320), uc["+"])
    s.rv("R104", rdiff[3], P(o, 384, 384)); s.flag(P(o, 384, 464), "VREF")


def st_hpf_gain(s, o, r201="330k"):
    """C201/R201 high-pass + non-inverting x125 stage U2 (Step 5). o = IA_OUT input."""
    s.wire(P(o, -64, 0), o, P(o, 32, 0))          # wired from the in-amp output (IA_OUT)
    s.ch("C201", "1u", P(o, 32, 0))
    s.wire(P(o, 96, 0), P(o, 160, 0))
    s.rv("R201", r201, P(o, 160, 0)); s.flag(P(o, 160, 80), "VREF")
    u = s.opamp("U2", P(o, 288, -80))
    s.wire(P(o, 160, 0), u["+"]); s.flag(P(o, 160, 0), "HP")
    s.wire(u["-"], P(o, 224, -32), P(o, 224, -160))
    s.rh("R203", "124k", P(o, 224, -160))
    s.wire(P(o, 304, -160), P(o, 352, -160), P(o, 352, -16))
    s.wire(u["out"], P(o, 352, -16))
    s.wire(P(o, 352, -16), P(o, 416, -16)); s.flag(P(o, 416, -16), "G_OUT")
    s.wire(P(o, 224, -160), P(o, 224, -224))
    s.rv("R202", "1k", P(o, 224, -304)); s.flag(P(o, 224, -304), "VREF")


def st_sallen_key(s, o):
    """Equal-component Sallen-Key LPF, A_F = 1.59 (Step 8). o = G_OUT input."""
    s.wire(P(o, -112, 0), o)                        # wired from G_OUT
    s.rh("R301", "40.2k", o)
    s.wire(P(o, 80, 0), P(o, 128, 0))
    s.rh("R302", "40.2k", P(o, 128, 0))
    s.wire(P(o, 208, 0), P(o, 256, 0))
    s.cv("C302", "100n", P(o, 256, 0), left_text=True); s.flag(P(o, 256, 64), "VREF")
    u = s.opamp("U3", P(o, 352, -80))
    s.wire(P(o, 256, 0), u["+"])
    s.wire(P(o, 128, 0), P(o, 128, -400), P(o, 208, -400))
    s.ch("C301", "100n", P(o, 208, -400))
    s.wire(P(o, 272, -400), P(o, 448, -400), P(o, 448, -160))
    s.wire(P(o, 448, -160), P(o, 448, -16))
    s.wire(u["-"], P(o, 288, -32), P(o, 288, -160))
    s.rh("R304", "5.9k", P(o, 288, -160))
    s.wire(P(o, 368, -160), P(o, 448, -160))
    s.wire(P(o, 288, -160), P(o, 288, -224))
    s.rv("R303", "10k", P(o, 288, -304)); s.flag(P(o, 288, -304), "VREF")
    s.wire(u["out"], P(o, 448, -16))
    s.wire(P(o, 448, -16), P(o, 528, -16)); s.flag(P(o, 528, -16), "OUT")


def st_rld(s, o, connected=True):
    """Right-leg drive: U4 follower, U5 integrator, Vinj loop-break, R402 (Step 10).
    connected=False draws only R402 tied to VREF (passive RL, the 'no RLD' case)."""
    if not connected:
        s.rh("R402", "510k", P(o, 320, 176))
        s.flag(P(o, 400, 176), "VREF")
        s.text(P(o, 0, 120), "No RLD: U4/U5 removed, RL returned to VREF through R402", False)
        return
    u4 = s.opamp("U4", P(o, 32, -80))
    s.wire(P(o, -48, 0), u4["+"]); s.flag(P(o, -48, 0), "VCM")
    s.wire(u4["out"], P(o, 96, -16))
    s.wire(P(o, 96, -16), P(o, 96, -128), P(o, -16, -128), P(o, -16, -32), u4["-"])
    s.rh("R401", "100k", P(o, 96, -16))
    s.wire(P(o, 176, -16), P(o, 240, -16))
    u5 = s.opamp("U5", P(o, 304, -64))
    s.wire(P(o, 240, -16), u5["-"])
    s.wire(P(o, 240, -16), P(o, 240, -160), P(o, 272, -160))
    s.ch("C401", "{Cf}", P(o, 272, -160))
    s.wire(P(o, 336, -160), P(o, 400, -160), P(o, 400, 0))
    s.wire(u5["+"], P(o, 240, 16)); s.flag(P(o, 240, 16), "VREF")
    s.wire(u5["out"], P(o, 400, 0)); s.flag(P(o, 400, -160), "RLD_AMP")
    s.rh("R402", "510k", P(o, 320, 176))
    s.vsrc_up("Vinj", "AC {inj}", P(o, 400, 0))
    s.wire(P(o, 400, 80), P(o, 400, 176)); s.flag(P(o, 400, 176), "RLD_X")


def electrode(s, tag, left, n1=None, n2=None):
    """Electrode-skin model 51k || 47n from left to left+80 (optional net labels at the ends)."""
    x, y = left
    s.rh(f"Re_{tag}", "51k", left)
    s.wire(left, (x, y + 144), (x + 8, y + 144))
    s.ch(f"Ce_{tag}", "47n", (x + 8, y + 144))
    s.wire((x + 72, y + 144), (x + 80, y + 144), (x + 80, y))
    if n1:
        s.flag(left, n1)
    if n2:
        s.flag((x + 80, y), n2)


# The body model sits directly left of the in-amp and is wired into Rin_RA (y=80) and Rin_LA (y=560).
BX = -1232         # x of the BODY bus and the differential sources (their value text runs to the right)
EX = -560          # left end of the RA/LA electrodes; Rin starts at x = -400
RLD_R402 = None    # set by placement: left end of R402 (RL net)


def _body(s, kind, switch=None, vp=None, vn=None):
    # differential sources: VdN (+ BODY, - RA_s) top, VdP (- BODY, + LA_s) bottom
    s.vsrc_up("VdN", vn or "AC {ad/2} SINE(0 {vd_pk/2} 10)", (BX, 80))          # - at y=80 (RA_s), + at 160
    s.vsrc_up("VdP", vp or "DC {voff} AC {ad/2} SINE({voff} {vd_pk/2} 10)", (BX, 480))  # - at 480 (BODY), + at 560
    s.wire((BX, 160), (BX, 320), (BX, 480)); s.flag((BX, 320), "BODY")
    for tag, y in (("RA", 80), ("LA", 560)):
        if switch == tag:
            if tag == "RA":
                sw = s.sym("sw", "sw", "S1", "SWMOD", (-640, -16))            # A (-640,0), B (-640,80)
                s.wire((BX, y), (BX, 0), sw["A"]); s.wire(sw["B"], (EX, y))
                vtop = (-848, -176)
            else:
                sw = s.sym("sw", "sw", "S1", "SWMOD", (-640, 544))            # A (-640,560), B (-640,640)
                s.wire((BX, y), (BX, 640), sw["B"]); s.wire(sw["A"], (EX, y))
                vtop = (-848, 704)
            s.flag(sw["NC+"], "ctl"); s.gnd(sw["NC-"])
            vc = s.vsrc("Vctl", "PULSE(1 0 3 1u 1u 10 20)", vtop)
            s.flag(vc["+"], "ctl"); s.gnd(vc["-"])
        else:
            s.wire((BX, y), (EX, y))
        electrode(s, tag, (EX, y))
        s.wire((EX + 80, y), (-400, y))
    if kind == "A":
        s.wire((BX, 320), (BX - 128, 320))
        v = s.vsrc("Vcm", "DC 2.5 AC {acm} SINE(2.5 {vcm_pk} 50)", (BX - 128, 320), "left"); s.gnd(v["-"])
    else:
        s.wire((BX, 320), (BX - 128, 320))
        s.cv("Cbody", "200p", (BX - 128, 320)); s.gnd((BX - 128, 384))
        s.wire((BX - 192, 320), (BX - 128, 320))
        s.ch("Cpwr", "1.8p", (BX - 256, 320))
        s.wire((BX - 256, 320), (BX - 352, 320))
        vm = s.vsrc("Vmains", "SINE(0 325 50)", (BX - 352, 320), "left"); s.gnd(vm["-"])
        # RL electrode: from the BODY bus down the left side to R402 of the RLD
        rx, ry = RLD_R402
        s.wire((BX, 480), (BX - 64, 480), (BX - 64, ry), (-640, ry))
        electrode(s, "RL", (-640, ry))
        s.wire((-560, ry), (rx, ry))


def st_model_a(s, o=None, vp=None, vn=None):
    """Body model A: ideal CM source + differential sources (Step 19)."""
    _body(s, "A", None, vp, vn)


def st_model_b(s, o=None, switch=None, vp=None, vn=None):
    """Body model B: mains coupling, body capacitance, RL electrode (Step 19).
    switch='LA'/'RA' puts the lead-off test switch in that electrode (S7)."""
    _body(s, "B", switch, vp, vn)


def st_leadoff(s, o):
    """Window comparator: U7 non-inverting Schmitt (high), U8 inverting Schmitt (low) (Step 11)."""
    cmp = None if s.opamp_model == "ideal" else "OPA2333_like"
    u7 = s.opamp("U7", P(o, 0, 0), cmp)
    s.rv("R501", "10k", P(o, -96, -32), left_text=True); s.flag(P(o, -96, -32), "VCC")
    s.rv("R502", "75k", P(o, -96, 48), left_text=True); s.gnd(P(o, -96, 128))
    s.wire(P(o, -96, 48), u7["-"])
    s.flag(P(o, -288, 176), "IA_OUT"); s.wire(P(o, -288, 176), P(o, -256, 176))
    s.rh("R505", "20k", P(o, -256, 176))
    s.wire(P(o, -176, 176), P(o, -64, 176))
    s.wire(P(o, -64, 176), P(o, -64, 80), u7["+"])
    s.wire(P(o, -64, 176), P(o, -64, 240))
    s.rh("R506", "1Meg", P(o, -64, 240))
    s.wire(P(o, 16, 240), P(o, 64, 240), P(o, 64, 64))
    s.wire(u7["out"], P(o, 64, 64))
    s.wire(P(o, 64, 64), P(o, 144, 64)); s.flag(P(o, 144, 64), "LO_HI")
    u8 = s.opamp("U8", P(o, 0, 400), cmp)
    if cmp:
        s.text(P(o, -288, -160), "U7/U8: UniversalOpAmp2 set to OPA2333 values, Aol 120 dB for speed (rail-to-rail INPUT needed: 4.5 V threshold is near the rail)", False)
    s.wire(u8["-"], P(o, -48, 448), P(o, -48, 368)); s.flag(P(o, -48, 368), "IA_OUT")
    s.wire(u8["+"], P(o, -80, 480)); s.wire(P(o, -80, 480), P(o, -160, 480))
    s.rv("R503", "196k", P(o, -160, 400), left_text=True); s.flag(P(o, -160, 400), "VCC")
    s.rv("R504", "22.1k", P(o, -160, 480), left_text=True); s.gnd(P(o, -160, 560))
    s.wire(P(o, -80, 480), P(o, -80, 592))
    s.rh("R507", "1Meg", P(o, -80, 592))
    s.wire(P(o, 0, 592), P(o, 64, 592), P(o, 64, 464))
    s.wire(u8["out"], P(o, 64, 464))
    s.wire(P(o, 64, 464), P(o, 144, 464)); s.flag(P(o, 144, 464), "LO_LO")


# Fixed placement of every stage on the sheet
POS = {
    "supply": (-1328, -272), "vref": (-1168, -272),
    "inamp": (0, 0), "hpf": (640, 304), "sk": (1168, 288),
    "leadoff": (1008, -768), "rld": (0, 880),
}
RLD_R402 = (POS["rld"][0] + 320, POS["rld"][1] + 176)
DEFAULT_PARAMS = ".param ad=1 acm=0 voff=0 vcm_pk=0 vd_pk=1m inj=0 Cf=2.2n Rin=510k"
OPTIONS = ".options plotwinsize=0 numdgt=7"


def new_sheet(title, subtitle, opamp="LT6020"):
    s = Sheet(opamp)
    s.header = [(title, 4), (subtitle, 2),
                ("Op-amps: " + (opamp if opamp != "ideal" else "ideal 'opamp' (opamp.sub, no rails)")
                 + "   |   supplies: V+ = VCC (5 V), V- = 0 V   |   VREF = 2.5 V virtual ground", 2)]
    st_supply(s, POS["supply"])
    st_vref(s, POS["vref"])
    return s


def directives(s, lines):
    s.dirs += list(lines)
