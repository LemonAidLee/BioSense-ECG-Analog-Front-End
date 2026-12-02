"""Turn the LTspice .raw results into labelled result screenshots in results/.

Raw files are read with spicelib. Every figure carries the bench name and a box comparing the hand calculation with the
simulated value. Measured numbers are also written to results/measured.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from rawfile import Raw

SIM = Path(__file__).resolve().parent.parent          # sim/
BENCH = SIM / "benches"
RES = SIM.parent / "results" / "plots"                 # backup plots
DATA = SIM.parent / "results" / "data"                 # measured.json, Monte Carlo results


def RAW(name):
    """Path of a bench's .raw file, wherever its group folder is."""
    hits = list(BENCH.glob(f"*/{name}.raw"))
    if not hits:
        raise FileNotFoundError(f"{name}.raw not found under {BENCH}")
    return hits[0]
M: dict = {}           # measured values for the index
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "font.size": 10,
                     "axes.grid": True, "grid.alpha": 0.3})
BOX = dict(boxstyle="round,pad=0.5", fc="#fffbe6", ec="#c9b458")


def tr(raw, name, step=0):
    want = name.lower()
    for s in raw.signals:
        if s.lower() == want:
            return raw.axis(step) if want == "time" else np.asarray(raw.trace(s, step=step))
    raise KeyError(f"{name} not in {raw.signals[:12]}...")


def steps(raw):
    """List of {param: value} per step (empty dicts if not stepped)."""
    out = []
    for st in (raw.steps or []):
        d = st if isinstance(st, dict) else getattr(st, "__dict__", {})
        vals = d.get("values") or d.get("params") or d
        out.append({str(k).lower(): v for k, v in vals.items()} if isinstance(vals, dict) else {})
    return out or [{}] * max(raw.step_count, 1)


def db(x):
    return 20 * np.log10(np.abs(x))


def finish(fig, name, title, sub):
    h = fig.get_size_inches()[1]
    fig.text(0.01, 1 - 0.12 / h, title, fontsize=13, fontweight="bold", ha="left", va="top")
    fig.text(0.01, 1 - 0.45 / h, sub, fontsize=9.5, color="#444", ha="left", va="top")
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.75 / h))
    fig.savefig(RES / name)
    plt.close(fig)
    print("  wrote", name)


def note(ax, text, loc=(0.02, 0.97), **kw):
    ax.text(*loc, text, transform=ax.transAxes, va="top", ha="left", fontsize=9, bbox=BOX, **kw)


def crossing(x, y, level, rising=None):
    """First x where y crosses level (log-x interpolation)."""
    s = np.sign(y - level)
    idx = np.where(np.diff(s) != 0)[0]
    if rising is not None:
        idx = [i for i in idx if (y[i + 1] > y[i]) == rising]
    if not len(idx):
        return float("nan")
    i = idx[0]
    lx = np.interp(level, [y[i], y[i + 1]], np.log10([x[i], x[i + 1]])) if y[i] < y[i + 1] else \
        np.interp(level, [y[i + 1], y[i]], np.log10([x[i + 1], x[i]]))
    return float(10 ** lx)


def ac_at(f, h, f0):
    return np.interp(np.log10(f0), np.log10(f), np.abs(h))


# =====================================================================
def s0():
    raw = Raw(RAW("S0_vref"))
    i = tr(raw, "iload"); v = tr(raw, "V(vref)")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.6))
    a.plot(i * 1e6, v, lw=2, label="simulated VREF (with follower U6)")
    a.plot(i * 1e6, 2.5 - i * 50e3, "--", label="calculated: bare divider, 2.5 V - I x 50 kOhm")
    a.set(xlabel="Load current drawn from VREF (uA)", ylabel="Voltage (V)", title="VREF vs load")
    a.legend(loc="lower left")
    b.plot(i * 1e6, (v - v[0]) * 1e6, lw=2, color="C0")
    b.set(xlabel="Load current (uA)", ylabel="Change in VREF (uV)", title="Zoom: change with the follower")
    M["S0"] = {"VREF_V": float(v[0]), "dV_100uA_uV": float((v[-1] - v[0]) * 1e6)}
    note(a, f"Hand calc (Step 2): VREF = 2.500 V\nSimulated: VREF = {v[0]:.6f} V\n"
            f"10 uA on a bare divider -> -0.5 V (calc)\n100 uA with U6 -> {(v[-1]-v[0])*1e6:+.3f} uV (sim)",
         loc=(0.35, 0.55))
    finish(fig, "S0_2_vref_vs_load.png", "S0  VREF generator: load regulation  (Step 2)",
           "S0_vref.asc  |  .dc Iload 0 100u  |  LT6020")


def s1():
    raw = Raw(RAW("S1_inamp_dc"))
    vo = np.asarray(raw.axis()).real
    nodes = ["A1OUT", "A2OUT", "IA_OUT", "VCM", "VREF"]
    val = {n: tr(raw, f"V({n})").real for n in nodes}
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for n, sty in zip(nodes, ["o-", "s-", "D-", "^-", "k:"]):
        ax.plot(vo, val[n], sty, label=n, ms=4)
    ax.axhspan(4.8, 5.0, color="red", alpha=0.08); ax.axhspan(0, 0.2, color="red", alpha=0.08)
    ax.axhline(4.8, color="r", lw=0.8); ax.axhline(0.2, color="r", lw=0.8)
    ax.text(-0.29, 4.83, "assumed output limit 4.8 V", color="r", fontsize=8)
    ax.text(-0.29, 0.23, "assumed output limit 0.2 V", color="r", fontsize=8)
    ax.set(xlabel="Electrode DC offset  V_d = V_LA - V_RA  (V)", ylabel="Node voltage (V)", ylim=(0, 5))
    ax.legend(loc="lower right", ncol=5, fontsize=8)
    k = int(np.argmin(abs(vo - 0.3)))
    M["S1_dc"] = {n: float(val[n][k]) for n in nodes}
    note(ax, "At V_d = +0.3 V\n"
             f"IA_OUT: calc 4.002 V | sim {val['IA_OUT'][k]:.3f} V\n"
             f"A2OUT: calc 3.401 V | sim {val['A2OUT'][k]:.3f} V\n"
             f"A1OUT: calc 1.899 V | sim {val['A1OUT'][k]:.3f} V\n"
             "(model A: V_CM = 2.5 + V_d/2, so the A-outputs\n sit 0.15 V above the Step 3 check values)")
    finish(fig, "S1_2_inamp_dc_range.png", "S1a  In-amp DC input range  (Step 3)",
           "S1_inamp_dc.asc  |  .dc VdP -0.3 0.3 0.01  |  every node must stay inside 0.2-4.8 V")

    raw = Raw(RAW("S1_inamp"))
    st = steps(raw)
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5))
    rows = {}
    for k in range(raw.step_count):
        f = tr(raw, "frequency", k).real; h = tr(raw, "V(ia_out)", k)
        mode, eps = st[k].get("mode"), st[k].get("eps")
        rows.setdefault(eps, {})[mode] = ac_at(f, h, 50)
        if mode == 1:
            b.semilogx(f, db(h), label=f"A_c, eps = {eps:g}")
        elif eps == 0:
            a.semilogx(f, db(h), lw=2, label="A_d (differential)")
    a.set(xlabel="Frequency (Hz)", ylabel="|IA_OUT| / input (dB)", title="Differential gain", ylim=(0, 20))
    b.set(xlabel="Frequency (Hz)", ylabel="|IA_OUT| / v_cm (dB)", title="Common-mode gain (R104 = 10k(1+eps))")
    a.legend(); b.legend(loc="lower right")
    calc = {0.0: "op-amp limited", 0.004: "68.0 dB", 0.04: "48.1 dB"}
    txt = ["CMRR at 50 Hz = 20 log(A_d / A_c)"]
    M["S1_ac"] = {}
    for eps in sorted(rows):
        ad, ac = rows[eps].get(0), rows[eps].get(1)
        c = 20 * math.log10(ad / ac) if ad and ac else float("nan")
        M["S1_ac"][f"eps={eps:g}"] = {"Ad": float(ad), "Ac": float(ac), "CMRR_dB": c}
        txt.append(f"eps = {eps:<6g} calc {calc.get(eps, '?'):>15s} | sim {c:6.1f} dB")
    txt.append(f"A_d: calc 5.008 | sim {rows[0.0][0]:.4f}")
    txt.append("(A_d is 0.6 % low: 100M pull-down vs 561k source)")
    note(a, "\n".join(txt), loc=(0.02, 0.6), family="monospace")
    finish(fig, "S1_4_inamp_gain_cmrr.png", "S1b  In-amp gain and single-mismatch CMRR  (Step 4)",
           "S1_inamp.asc  |  .step mode 0/1, .step eps 0/0.004/0.04, .ac dec 50 0.1 1k  |  eps = 0.04 emulates four 1 % resistors at worst case")


def s2():
    d = json.loads((DATA / "S2_mc_results.json").read_text())
    res = {float(t): [20 * math.log10(5.008 / a) for a in v["Ac"]] for t, v in d.items()}
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.8))
    M["S2"] = {}
    for ax, (tol, wc) in zip(axs, ((0.01, 48.0), (0.001, 68.0))):
        x = np.array(res[tol])
        ax.hist(x, bins=40, color="C0", alpha=0.8)
        ax.axvline(wc, color="r", ls="--", lw=1.5, label=f"hand-calc worst case {wc:.1f} dB")
        ax.set(xlabel="CMRR at 50 Hz (dB)", ylabel="Runs", title=f"Resistor tolerance {tol*100:g} %  ({len(x)} runs)")
        ax.legend(loc="upper right")
        M["S2"][f"tol={tol:g}"] = {"min": float(x.min()), "median": float(np.median(x)), "max": float(x.max()),
                                   "below_worst": int((x < wc - 0.05).sum())}
        note(ax, f"min    {x.min():6.1f} dB\nmedian {np.median(x):6.1f} dB\nmax    {x.max():6.1f} dB\n"
                 f"runs below worst case: {(x < wc - 0.05).sum()}", loc=(0.55, 0.75), family="monospace")
    finish(fig, "S2_2_cmrr_monte_carlo.png", "S2  CMRR Monte Carlo: typical vs worst case  (Step 4)",
           "S2_cmrr_mc.asc  |  R101-R104 = mc(10k, tolr), 500 runs per tolerance  |  "
           ".ac lin 2 50 51  |  ideal op-amps (op-amp CMRR >> resistor CMRR, see S1)")


def s3():
    raw = Raw(RAW("S3_rld_loop"))
    st = steps(raw)
    calc = {470e-12: (1.97e3, 35, 68), 1e-9: (1.21e3, 49, 32), 2.2e-9: (655, 65, 14.5),
            4.7e-9: (330, 77, 6.8), 10e-9: (158, 84, 3.2)}
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    lines = ["Cf      fc calc/sim     PM calc/sim   |T50| calc/sim"]
    M["S3_loop"] = {}
    for k in range(raw.step_count):
        f = tr(raw, "frequency", k).real
        T = -tr(raw, "V(rld_amp)", k) / tr(raw, "V(rld_x)", k)
        cf = float(st[k].get("cf", list(calc)[k]))
        mag = db(T); ph = np.degrees(np.unwrap(np.angle(T)))
        fc = crossing(f, mag, 0.0)
        pm = 180 + float(np.interp(np.log10(fc), np.log10(f), ph))
        pm = (pm + 180) % 360 - 180
        t50 = ac_at(f, T, 50)
        a.semilogx(f, mag, label=f"C401 = {cf*1e9:g} nF"); b.semilogx(f, ph)
        a.plot(fc, 0, "ko", ms=4)
        cc = min(calc, key=lambda c: abs(math.log(c / cf)))
        M["S3_loop"][f"{cf*1e9:g}nF"] = {"fc_Hz": fc, "PM_deg": pm, "T50": float(t50)}
        lines.append(f"{cf*1e9:<5g}n  {calc[cc][0]:6.0f}/{fc:6.0f} Hz  {calc[cc][1]:3.0f}/{pm:5.1f} deg  "
                     f"{calc[cc][2]:5.1f}/{t50:5.1f}")
    a.axhline(0, color="k", lw=0.8); b.axhline(-180, color="r", lw=0.8, ls="--")
    a.set(ylabel="|T| (dB)", title="Loop gain T = -V(rld_amp)/V(rld_x)", ylim=(-60, 80)); a.legend(loc="upper right")
    b.set(xlabel="Frequency (Hz)", ylabel="Phase of T (deg)")
    note(b, "\n".join(lines), loc=(0.01, 0.55), family="monospace")
    finish(fig, "S3_2_rld_loop_gain.png", "S3a  RLD loop gain and phase margin  (Step 10)",
           "S3_rld_loop.asc  |  Vinj AC 1 between RLD_AMP and RLD_X  |  .step Cf, .ac dec 100 1 100k  |  PM = 180 + phase at |T| = 1")

    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4.8))
    amp = {}
    for tag, col in (("off", "C3"), ("on", "C0")):
        r = Raw(RAW(f"S3_rld_tran_{tag}"))
        t = tr(r, "time").real; t = t - t[0] + 1.0; body = tr(r, "V(body)").real; ia = tr(r, "V(ia_out)").real
        u = np.arange(1.4, 1.9, 5e-5)          # 25 mains cycles, uniform grid

        def fit50(y):
            """Amplitude of the 50 Hz component and the cubic settling drift under it."""
            v = np.interp(u, t, y); q = u - 1.4
            A = np.c_[np.ones_like(q), q, q**2, q**3, np.sin(100*np.pi*q), np.cos(100*np.pi*q)]
            k = np.linalg.lstsq(A, v, rcond=None)[0]
            q = t - 1.4
            return float(np.hypot(k[4], k[5])), k[0] + k[1]*q + k[2]*q**2 + k[3]*q**3

        (ab, db_), (ai, di) = fit50(body), fit50(ia)
        body, ia = body - db_, ia - di
        amp[tag] = (ab, ai)
        z = (t > 1.5) & (t < 1.56)
        a.plot((t[z] - 1.5) * 1e3, body[z] * 1e3, color=col, label=f"RLD {tag}")
        b.plot((t[z] - 1.5) * 1e3, ia[z] * 1e6, color=col, label=f"RLD {tag}  ({amp[tag][1]*1e6:.3f} uV pk)")
    a.set(xlabel="Time (ms, from t = 1.5 s)", ylabel="BODY, 50 Hz part (mV)", title="50 Hz common mode on the body")
    b.set(xlabel="Time (ms, from t = 1.5 s)", ylabel="IA_OUT, 50 Hz part (uV)",
          title="Leak into IA_OUT (50 Hz fit, settling drift removed)")
    a.legend(); b.legend()
    M["S3_tran"] = {k: {"body_pk_mV": v[0] * 1e3, "ia_out_pk_uV": v[1] * 1e6} for k, v in amp.items()}
    note(a, f"Body CM peak (calc / sim)\n RLD off: 103 mV / {amp['off'][0]*1e3:.1f} mV\n"
            f" RLD on :   7 mV / {amp['on'][0]*1e3:.2f} mV\n reduction: {amp['off'][0]/amp['on'][0]:.1f}x "
            f"(calc 14.5x)", loc=(0.02, 0.3), family="monospace")
    finish(fig, "S3_3_rld_cm_suppression.png", "S3b  Common-mode suppression by the RLD in time  (Step 10)",
           "S3_rld_tran_on.asc / S3_rld_tran_off.asc  |  body model B: 325 V pk mains through 1.8 pF, 200 pF to earth  |  .tran 0 2 1 10u")


def s4():
    raw = Raw(RAW("S4_chain_ac"))
    f = tr(raw, "frequency").real
    h = {n: tr(raw, f"V({n})") for n in ("ia_out", "g_out", "out")}
    g = np.abs(h["out"]); gmid = g.max()
    fl = crossing(f, g, gmid / math.sqrt(2), rising=True)
    fh = crossing(f, g, gmid / math.sqrt(2), rising=False)
    a50 = 20 * math.log10(ac_at(f, h["out"], 50) / gmid)
    M["S4"] = {"Gmid": float(gmid), "Gmid_dB": 20 * math.log10(gmid), "fL_Hz": fl, "fH_Hz": fh, "A50_rel_dB": a50}
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 8), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    for n, lab in (("ia_out", "IA_OUT (in-amp)"), ("g_out", "G_OUT (after HPF + x125)"), ("out", "OUT (after Sallen-Key)")):
        a.semilogx(f, db(h[n]), lw=2, label=lab)
    a.axvline(fl, color="k", ls=":"); a.axvline(fh, color="k", ls=":"); a.axvline(50, color="r", ls="--", lw=0.8)
    a.text(52, 5, "50 Hz", color="r")
    a.set(ylabel="Gain from LA-RA (dB)", ylim=(-10, 70), title="Magnitude"); a.legend(loc="lower center")
    b.semilogx(f, np.degrees(np.unwrap(np.angle(h["out"]))), color="C2"); b.set(xlabel="Frequency (Hz)", ylabel="Phase OUT (deg)")
    note(a, f"            calc        sim\nGmid    995 V/V   {gmid:7.1f} V/V\n       59.96 dB   {20*math.log10(gmid):7.2f} dB\n"
            f"fL     0.482 Hz  {fl:7.3f} Hz\nfH      39.6 Hz  {fh:7.1f} Hz\n50 Hz   -5.5 dB  {a50:7.1f} dB",
         loc=(0.02, 0.97), family="monospace")
    finish(fig, "S4_2_chain_bode.png", "S4  Full-chain frequency response  (Steps 5, 8, 9)",
           "S4_chain_ac.asc  |  body model A, differential AC 1 V  |  .ac dec 100 0.01 1k  |  LT6020")


def s5():
    raw = Raw(RAW("S5_noise"))
    st = steps(raw)
    fig, ax = plt.subplots(figsize=(11, 5))
    M["S5"] = {}
    txt = ["Input noise, 0.5-40 Hz        calc      sim"]
    for k in range(raw.step_count):
        f = tr(raw, "frequency", k).real; n = np.abs(tr(raw, "V(inoise)", k))
        rin = st[k].get("rin", [510e3, 100e3][k])
        band = (f >= 0.5) & (f <= 40)
        rms = math.sqrt(np.trapezoid(n[band] ** 2, f[band]))
        ax.loglog(f, n * 1e9, lw=2, label=f"Rin = {rin/1e3:g} k")
        M["S5"][f"Rin={rin/1e3:g}k"] = {"rms_uV": rms * 1e6, "pp_uV": 6.6 * rms * 1e6,
                                         "density_10Hz_nV": float(np.interp(1, np.log10(f), n)) * 1e9}
        c = "1.0 uV rms" if rin > 2e5 else "   -      "
        txt.append(f"Rin={rin/1e3:>3g}k  rms            {c}  {rms*1e6:.2f} uV\n          p-p (x6.6)     "
                   f"{'6.8 uV' if rin > 2e5 else '  -   '}     {6.6*rms*1e6:.1f} uV")
    ax.axvspan(0.5, 40, color="g", alpha=0.07); ax.text(0.55, ax.get_ylim()[0] * 1.3 if ax.get_ylim()[0] > 0 else 10, "0.5-40 Hz band", color="g")
    ax.set(xlabel="Frequency (Hz)", ylabel="Input-referred noise density (nV/sqrt(Hz))")
    ax.legend(loc="lower left")
    note(ax, "\n".join(txt) + "\nTarget: < 30 uVp-p", loc=(0.4, 0.97), family="monospace")
    finish(fig, "S5_2_noise.png", "S5  Input-referred noise  (Step 12)",
           "S5_noise.asc  |  .noise V(out) VdP dec 50 0.1 1k  |  .step Rin 510k / 100k  |  rms = sqrt(integral of density^2 over 0.5-40 Hz)")


def s6():
    for tag, fname, ttl in (("sine", "S6_2_transient_sine.png", "1 mV, 10 Hz sine"),
                            ("ecg", "S6_3_transient_synthetic_ecg.png", "synthetic ECG")):
        raw = Raw(RAW(f"S6_transient_{tag}"))
        t = tr(raw, "time").real
        v = {n: tr(raw, f"V({n})") for n in ("ia_out", "g_out", "out", "vref", "a1out", "a2out", "lo_hi", "lo_lo")}
        fig, (a, b) = plt.subplots(2, 1, figsize=(12, 7.5))
        for n in ("a1out", "a2out", "ia_out", "g_out", "out"):
            a.plot(t, v[n], label=n.upper(), lw=1)
        a.axhline(4.8, color="r", lw=0.8); a.axhline(0.2, color="r", lw=0.8)
        a.set(xlabel="Time (s)", ylabel="V", title="All signal nodes, 0-6 s (red: 0.2 / 4.8 V limits)", ylim=(0, 5))
        a.legend(loc="lower right", ncol=5, fontsize=8)
        w = (t > 4) & (t < 6)
        o = v["out"] - v["vref"]
        b.plot(t[w], o[w] * 1e3, color="C4")
        b.set(xlabel="Time (s)", ylabel="OUT - VREF (mV)", title="Output, 4-6 s")
        lo_, hi_ = b.get_ylim(); b.set_ylim(lo_, hi_ + 0.75 * (hi_ - lo_))
        pk = (o[w].max() - o[w].min()) / 2 if tag == "sine" else o[w].max()
        M[f"S6_{tag}"] = {"out_pk_mV": float(pk * 1e3), "lo_hi_max_V": float(v["lo_hi"].max()),
                          "lo_lo_max_V": float(v["lo_lo"].max()),
                          "min_node_V": float(min(v[n][t > 0.5].min() for n in ("a1out", "a2out", "g_out", "out"))),
                          "max_node_V": float(max(v[n][t > 0.5].max() for n in ("a1out", "a2out", "g_out", "out")))}
        exp = ("995 mV peak (1 mV x 995)" if tag == "sine" else
               "~995 mV R-wave (1 mV x 995), a little less because the\n  39.6 Hz LPF rounds off the 12 ms-wide R wave")
        note(b, f"Expected: {exp}\nSimulated: {pk*1e3:.0f} mV {'peak' if tag=='sine' else 'R-wave peak'}\n"
                f"Lead-off flags stay low: LO_HI max {v['lo_hi'].max():.2f} V, LO_LO max {v['lo_lo'].max():.2f} V")
        finish(fig, fname, f"S6  Full system transient: {ttl}  (bench S6)",
               f"S6_transient_{tag}.asc  |  body model B (mains + RLD), 0.3 V electrode offset  |  .tran 0 6 0 0.2m"
               + ("  |  SYNTHETIC ECG (sum of Gaussians), not a recording" if tag == "ecg" else ""))


def s7():
    for el, flag, fname in (("LA", "lo_lo", "S7_2_leadoff_LA.png"), ("RA", "lo_hi", "S7_3_leadoff_RA.png")):
        raw = Raw(RAW(f"S7_leadoff_{el}"))
        t = tr(raw, "time").real
        ia, hi, lo = tr(raw, "V(ia_out)"), tr(raw, "V(lo_hi)"), tr(raw, "V(lo_lo)")
        trig = hi if flag == "lo_hi" else lo
        idx = np.where((t > 3) & (trig > 2.5))[0]
        delay = (t[idx[0]] - 3) * 1e3 if len(idx) else float("nan")
        M[f"S7_{el}"] = {"flag": flag.upper(), "delay_ms": delay, "false_before_3s": bool((trig[(t > 0.5) & (t < 3)] > 2.5).any())}
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.plot(t, ia, label="IA_OUT"); ax.plot(t, hi, label="LO_HI (U7)"); ax.plot(t, lo, label="LO_LO (U8)", ls="--")
        ax.axvline(3, color="k", ls=":"); ax.text(3.02, 4.6, f"{el} electrode disconnects (t = 3 s)")
        ax.axhline(4.5, color="r", lw=0.6); ax.axhline(0.5, color="r", lw=0.6)
        ax.set(xlabel="Time (s)", ylabel="V", xlim=(2.5, 4), ylim=(-0.2, 5.2)); ax.legend(loc="center left")
        note(ax, f"Expected: {flag.upper()} goes high within a few ms\nSimulated: {flag.upper()} high after "
                 f"{delay:.2f} ms\nRed lines: 0.5 V / 4.5 V window thresholds", loc=(0.02, 0.35))
        finish(fig, fname, f"S7  Lead-off: {el} electrode removed  (Step 11)",
               f"S7_leadoff_{el}.asc  |  switch S1 in series with the {el} electrode opens at 3 s  |  .tran 0 4 0 50u")


def s8():
    d = BENCH / "S8_opamp_swap"
    rows = []
    for amp, tag in (("ideal opamp", "ideal"), ("LT6020", "LT6020"), ("LT1013", "LT1013")):
        op = Raw(d / f"S8_{tag}_op.raw")
        dc_out = (tr(op, "V(out)")[0] - tr(op, "V(vref)")[0]) * 1e3
        dc_g = (tr(op, "V(g_out)")[0] - tr(op, "V(vref)")[0]) * 1e3
        ac = Raw(d / f"S8_{tag}_ac.raw")
        g10 = ac_at(tr(ac, "frequency").real, tr(ac, "V(out)"), 10)
        nz = Raw(d / f"S8_{tag}_noise.raw")
        f = tr(nz, "frequency").real; n = np.abs(tr(nz, "V(inoise)")); band = (f >= 0.5) & (f <= 40)
        rms = math.sqrt(np.trapezoid(n[band] ** 2, f[band])) * 1e6
        rows.append((amp, dc_g, dc_out, g10, rms))
        M[f"S8_{tag}"] = {"G_OUT_minus_VREF_mV": dc_g, "OUT_minus_VREF_mV": dc_out, "gain_10Hz": g10, "noise_rms_uV": rms}
    for tag in ("LT1013",):
        try:
            op = Raw(RAW(f"S8_{tag}_op_r201_1ohm"))
            M[f"S8_{tag}"]["OUT_minus_VREF_mV_R201_1ohm"] = float((tr(op, "V(out)")[0] - tr(op, "V(vref)")[0]) * 1e3)
        except Exception as e:
            print("  no R201 control for", tag, e)
    fig, ax = plt.subplots(figsize=(12, 3.6)); ax.axis("off")
    tbl = ax.table(cellText=[[r[0], f"{r[1]:+.3f}", f"{r[2]:+.3f}", f"{r[3]:.1f}", f"{r[4]:.2f}"] for r in rows],
                   colLabels=["Op-amp model", "G_OUT - VREF (mV)", "OUT - VREF (mV)", "Gain at 10 Hz (V/V)",
                              "Input noise 0.5-40 Hz (uV rms)"], loc="center", cellLoc="center")
    tbl.scale(1, 2.2); tbl.auto_set_font_size(False); tbl.set_fontsize(10)
    ax.text(0, -0.02, "Hand calc (Step 6, OPA2333 limits): DC error at OUT <= 15 mV; gain 995 V/V; noise ~1 uV rms. "
                      "\nIdeal 'opamp' (Aol = 100k): holding G_OUT at 2.5 V needs 2.5 V / 100k = 25 uV at its inputs, x125 = 3.1 mV "
                      "(finite-gain error, W8 §12.1), not an offset.\nLT1013: almost all of its error is bias current through R201 = 330k; "
                      "with R201 = 1 ohm its error at OUT is only a few mV (S8_LT1013_op_r201_1ohm).",
            transform=ax.transAxes, fontsize=9, color="#444")
    finish(fig, "S8_2_opamp_comparison.png", "S8  Same circuit, three op-amp models  (Step 6)",
           "S8_opamp_swap/*.asc  |  body model A, voff = 0  |  .op for DC error, .ac for gain, .noise for noise")


if __name__ == "__main__":
    RES.mkdir(exist_ok=True)
    for fn in (s0, s1, s2, s3, s4, s5, s6, s7, s8):
        try:
            fn()
        except Exception as e:  # keep going, report at the end
            print(f"!! {fn.__name__}: {type(e).__name__}: {e}")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "measured.json").write_text(json.dumps(M, indent=1, default=float))
