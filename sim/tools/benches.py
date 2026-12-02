"""Define, export, render and run every LTspice bench (S0-S8).

    python benches.py build      # write .asc files, export .net with LTspice
    python benches.py run        # run every .net in LTspice batch mode (encrypted ADI models need LTspice itself)
    python benches.py mc         # S2 Monte Carlo
    python benches.py all        # everything

Plots and the results index are made by plots.py.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

from asc_builder import (DEFAULT_PARAMS, OPTIONS, POS, P, directives, new_sheet, st_hpf_gain,
                         st_inamp, st_leadoff, st_model_a, st_model_b, st_rld, st_sallen_key)

TOOLS = Path(__file__).resolve().parent
SIM = TOOLS.parent                      # sim/
BENCH = SIM / "benches"                 # sim/benches/<group>/<bench>.asc|.net|.plt|.raw
ROOT = SIM.parent
RESULTS = ROOT / "results"
GROUP = {"S0": "S0_vref", "S1": "S1_inamp", "S2": "S2_cmrr_mc", "S3": "S3_rld", "S4": "S4_chain_ac",
         "S5": "S5_noise", "S6": "S6_transient", "S7": "S7_leadoff", "S8": "S8_opamp_swap"}


def bench_dir(name):
    d = BENCH / GROUP[name[:2]]
    d.mkdir(parents=True, exist_ok=True)
    return d
LTSPICE = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"


def params(exclude=(), **over):
    """One .param line from the defaults, with overrides, minus stepped names."""
    kv = dict(x.split("=", 1) for x in DEFAULT_PARAMS.split()[1:])
    kv.update({k: str(v) for k, v in over.items()})
    return ".param " + " ".join(f"{k}={v}" for k, v in kv.items() if k not in exclude)


def synth_ecg(path_p: Path, path_n: Path, voff=0.3, dur=6.0, bpm=72, r_mv=1.0):
    """Synthetic Lead-I-like ECG (sum of Gaussians). Not a recorded ECG."""
    waves = [(-0.20, 0.025, 0.12), (-0.03, 0.010, -0.10), (0.0, 0.012, 1.0),
             (0.03, 0.010, -0.25), (0.25, 0.040, 0.30)]
    period = 60.0 / bpm
    lines_p, lines_n = [], []
    t = 0.0
    while t <= dur + 1e-9:
        ph = (t - 0.4) % period
        ph = ph - period if ph > period / 2 else ph
        v = sum(a * math.exp(-((ph - mu) ** 2) / (2 * sd * sd)) for mu, sd, a in waves) * r_mv * 1e-3
        lines_p.append(f"{t:.4f} {voff + v / 2:.9f}")
        lines_n.append(f"{t:.4f} {v / 2:.9f}")
        t += 0.001
    path_p.write_text("\n".join(lines_p) + "\n")
    path_n.write_text("\n".join(lines_n) + "\n")


# ---------------------------------------------------------------- benches
def bench_defs():
    B = {}

    def add(name, sheet, folder=None):
        B[name] = (sheet, bench_dir(name) / f"{name}.asc")

    # S0 VREF
    s = new_sheet("S0  VREF generator  (lab guide Step 2, bench S0)",
                  ".dc sweep of a load current Iload drawn from VREF: the follower U6 keeps VREF at 2.5 V")
    s.isrc("Iload", "0", P(POS["vref"], 560, 64)); s.wire(P(POS["vref"], 480, 64), P(POS["vref"], 560, 64))
    s.gnd(P(POS["vref"], 560, 144))
    directives(s, [".dc Iload 0 100u 1u", OPTIONS]); add("S0_vref", s)

    # S1 in-amp DC range
    s = new_sheet("S1a  In-amp DC input range  (Step 3, bench S1.1)",
                  "Body model A with plain DC sources. DC sweep of the electrode offset VdP from -0.3 V to +0.3 V: A1OUT, A2OUT, IA_OUT, VCM")
    st_model_a(s, None, vp="0", vn="0"); st_inamp(s, POS["inamp"])
    directives(s, [params(), ".dc VdP -0.3 0.3 0.01", OPTIONS])
    add("S1_inamp_dc", s)

    # S1 in-amp gain + single-mismatch CMRR
    s = new_sheet("S1b  In-amp gain and single-mismatch CMRR  (Step 4, bench S1.2-1.3)",
                  "mode=0: differential input (Ad);  mode=1: common-mode input (Ac).  R104 = 10k(1+eps), eps = 0 / 0.004 / 0.04")
    st_model_a(s, None); st_inamp(s, POS["inamp"], ("10k", "10k", "10k", "{10k*(1+eps)}"))
    directives(s, [params(exclude=("ad", "acm")), ".param ad={1-mode} acm={mode}",
                   ".step param mode list 0 1", ".step param eps list 0 0.004 0.04",
                   ".ac dec 50 0.1 1k", OPTIONS])
    add("S1_inamp", s)

    # S2 Monte Carlo CMRR (mc() runs it once per tolerance)
    s = new_sheet("S2  CMRR Monte Carlo  (bench S2)",
                  "Common-mode input only. R101-R104 = mc(10k, tolr): uniform within +/-tolr, 500 runs", "ideal")
    st_model_a(s, None); st_inamp(s, POS["inamp"], ("{mc(10k,tolr)}",) * 4)
    directives(s, [params(ad=0, acm=1), ".param tolr=0.01", ".step param run 1 500 1", ".ac lin 2 50 51", OPTIONS])
    add("S2_cmrr_mc", s)

    # S2 for the LTspice window: native mc() Monte Carlo with ideal op-amps (fast), 100 runs at 1 %
    s = new_sheet("S2  CMRR Monte Carlo in LTspice  (Step 4, bench S2)",
                  "Common-mode input only. R101-R104 = mc(10k, tolr), tolr = 1 %, 100 runs. "
                  "Each trace is one random build; the spread is the typical-vs-worst-case point", "ideal")
    st_model_a(s, None); st_inamp(s, POS["inamp"], ("{mc(10k,tolr)}",) * 4)
    directives(s, [params(ad=0, acm=1), ".param tolr=0.01", ".step param run 1 100 1",
                   ".ac dec 20 10 1k", OPTIONS])
    add("S2_cmrr_mc_ltspice", s)

    # S3 RLD loop gain
    s = new_sheet("S3a  RLD loop gain and phase margin  (Step 10, bench S3)",
                  "Body model B. Vinj (AC 1) breaks the loop at RLD_AMP -> RLD_X.  T = -V(rld_amp)/V(rld_x).  C401 = Cf stepped")
    st_model_b(s, None); st_inamp(s, POS["inamp"]); st_rld(s, POS["rld"])
    directives(s, [params(exclude=("Cf",), ad=0, inj=1), ".step param Cf list 470p 1n 2.2n 4.7n 10n",
                   ".ac dec 100 1 100k", OPTIONS])
    add("S3_rld_loop", s)

    for on in (True, False):
        tag = "on" if on else "off"
        s = new_sheet(f"S3b  50 Hz common mode on the body, RLD {tag.upper()}  (Step 10, bench S3.5)",
                      "Body model B (325 V mains through 1.8 pF). Transient 1-2 s. " +
                      ("RLD drives RL." if on else "RLD disconnected: R402 tied to VREF."))
        st_model_b(s, None); st_inamp(s, POS["inamp"]); st_rld(s, POS["rld"], connected=on)
        directives(s, [params(ad=0, inj=0, vd_pk=0), ".tran 0 2 1 10u", OPTIONS])
        add(f"S3_rld_tran_{tag}", s)

    # S4 full chain AC
    s = new_sheet("S4  Full-chain frequency response  (Steps 5, 8, 9, bench S4)",
                  "Body model A, differential AC = 1 V. Probe IA_OUT, G_OUT, OUT")
    st_model_a(s, None); st_inamp(s, POS["inamp"]); st_hpf_gain(s, POS["hpf"]); st_sallen_key(s, POS["sk"])
    directives(s, [params(ad=1, acm=0), ".ac dec 100 0.01 1k", OPTIONS]); add("S4_chain_ac", s)

    # S5 noise
    s = new_sheet("S5  Noise  (Step 12, bench S5)",
                  "Input-referred noise at OUT, referred to VdP. Rin stepped 510k (design) and 100k (comparison)")
    st_model_a(s, None); st_inamp(s, POS["inamp"]); st_hpf_gain(s, POS["hpf"]); st_sallen_key(s, POS["sk"])
    directives(s, [params(exclude=("Rin",)), ".step param Rin list 510k 100k",
                   ".noise V(out) VdP dec 50 0.1 1k", OPTIONS]); add("S5_noise", s)

    # S6 full transient: sine, then synthetic ECG
    def full(s, model_kw=None):
        st_model_b(s, None, **(model_kw or {})); st_inamp(s, POS["inamp"])
        st_hpf_gain(s, POS["hpf"]); st_sallen_key(s, POS["sk"]); st_rld(s, POS["rld"]); st_leadoff(s, POS["leadoff"])

    s = new_sheet("S6a  Full system transient, 1 mV 10 Hz sine  (bench S6)",
                  "Body model B (mains + RLD), electrode offset voff = 0.3 V, differential 1 mV peak at 10 Hz")
    full(s); directives(s, [params(voff=0.3, vd_pk="1m", ad=0), ".tran 0 6 0 0.2m", OPTIONS])
    add("S6_transient_sine", s)

    synth_ecg(bench_dir("S6") / "ecg_vdp.txt", bench_dir("S6") / "ecg_vdn.txt")
    s = new_sheet("S6b  Full system transient, synthetic ECG  (bench S6)",
                  "Body model B. VdP/VdN play a SYNTHETIC 72 bpm ECG (1 mV R wave, sum of Gaussians) plus 0.3 V electrode offset")
    full(s, {"vp": "PWL file=ecg_vdp.txt", "vn": "PWL file=ecg_vdn.txt"})
    directives(s, [params(ad=0), ".tran 0 6 0 0.2m", OPTIONS]); add("S6_transient_ecg", s)

    # S7 lead-off
    for el in ("LA", "RA"):
        s = new_sheet(f"S7  Lead-off: {el} electrode disconnects at t = 3 s  (Step 11, bench S7)",
                      f"Body model B with switch S1 in series with the {el} electrode. Expect "
                      + ("LO_LO" if el == "LA" else "LO_HI") + " to go high")
        full(s, {"switch": el})
        directives(s, [params(ad=0), ".model SWMOD SW(Ron=1 Roff=1T Vt=0.5 Vh=0)", ".tran 0 4 0 50u", OPTIONS])
        add(f"S7_leadoff_{el}", s)

    # S8 op-amp comparison
    s8 = bench_dir("S8")
    for amp in ("ideal", "LT6020", "LT1013"):
        for kind, d in (("op", ".op"), ("ac", ".ac dec 50 0.1 1k"), ("noise", ".noise V(out) VdP dec 50 0.1 1k")):
            s = new_sheet(f"S8  Op-amp comparison: {amp}, {kind}  (Step 6, bench S8)",
                          "Signal chain with body model A. Same circuit as S4, only the op-amp model changes", amp)
            st_model_a(s, None); st_inamp(s, POS["inamp"]); st_hpf_gain(s, POS["hpf"]); st_sallen_key(s, POS["sk"])
            directives(s, [params(ad=1, acm=0), d, OPTIONS])
            add(f"S8_{amp.replace('-', '')}_{kind}", s, s8)
    # S8 control: same .op with R201 = 1 ohm, which removes the I_B x R201 error and leaves only offset
    for amp in ("LT1013",):   # the LT6020 version does not converge
        s = new_sheet(f"S8  Bias-current control: {amp}, R201 = 1 ohm  (design 04, bench S8)",
                      "Compare with the 330k .op run: the difference is I_B x R201 x 125 x 1.59", amp)
        st_model_a(s, None); st_inamp(s, POS["inamp"]); st_hpf_gain(s, POS["hpf"], r201="1")
        st_sallen_key(s, POS["sk"])
        directives(s, [params(ad=1, acm=0), ".op", OPTIONS])
        add(f"S8_{amp}_op_r201_1ohm", s)
    return B


def copy_ideal_opamp_model():
    """opamp.sub belongs to Analog Devices (shipped with LTspice), so it is not in the repo:
    copy it from the local LTspice install next to the decks that use the ideal op-amp."""
    src = Path.home() / "AppData/Local/LTspice/lib/sub/opamp.sub"
    for d in (bench_dir("S2"), bench_dir("S8")):
        if src.exists() and not (d / "opamp.sub").exists():
            shutil.copy(src, d / "opamp.sub")


def build(only=None):
    """Write each .asc, then let LTspice export its .net next to it."""
    copy_ideal_opamp_model()
    for name, (sheet, path) in bench_defs().items():
        if only and not any(name.startswith(o) for o in only):
            continue
        sheet.save(path)
        net = path.with_suffix(".net")
        net.unlink(missing_ok=True)
        subprocess.run([str(LTSPICE), "-netlist", path.name], cwd=path.parent, timeout=120)
        print(f"{name:28s} netlist={'yes' if net.exists() else 'NO'}")


def run(only=None):
    nets = sorted(BENCH.glob("*/*.net"))
    for n in nets:
        if only and not any(n.stem.startswith(o) for o in only):
            continue
        r = subprocess.run([str(LTSPICE), "-b", n.name], cwd=n.parent, capture_output=True, timeout=1800)
        log = n.with_suffix(".log")
        txt = log.read_text(errors="replace") if log.exists() else ""
        bad = [ln for ln in txt.splitlines() if any(k in ln.lower() for k in ("error", "fatal", "singular"))]
        t = [ln for ln in txt.splitlines() if "elapsed" in ln.lower()]
        print(f"{n.stem:28s} raw={'yes' if n.with_suffix('.raw').exists() else 'NO '} {t[-1] if t else ''} {bad[:2]}")


def mc():
    """S2 Monte Carlo: run the S2 deck in LTspice once per tolerance and store |A_c| of every build."""
    from rawfile import Raw
    out, d = {}, bench_dir("S2")
    deck = (d / "S2_cmrr_mc.net").read_text(encoding="latin-1")
    for tol in (0.01, 0.001):
        n = d / f"S2_cmrr_mc_tol{str(tol).replace('.', 'p')}.net"
        n.write_text(deck.replace("tolr=0.01", f"tolr={tol}"), encoding="latin-1")
        subprocess.run([str(LTSPICE), "-b", n.name], cwd=d, timeout=1800)
        raw = Raw(n.with_suffix(".raw"))
        vals = [float(abs(raw.trace("V(ia_out)", k)[0])) for k in range(raw.step_count)]
        out[str(tol)] = {"Ac": vals}
        print(f"tol={tol}: {len(vals)} runs, {len(set(vals))} different values")
    (RESULTS / "data").mkdir(parents=True, exist_ok=True)
    (RESULTS / "data" / "S2_mc_results.json").write_text(json.dumps(out))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    only = sys.argv[2:] or None
    if cmd in ("build", "all"):
        build(only)
    if cmd in ("run", "all"):
        run(only)
    if cmd in ("mc", "all"):
        mc()
