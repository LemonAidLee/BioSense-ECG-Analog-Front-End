"""Write LTspice plot-settings (.plt) files so each bench opens with the right traces."""
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent / "benches"


def target(name):
    """The .plt goes next to the bench's .asc (sim/benches/<group>/<name>.plt)."""
    return next(BENCH.glob(f"*/{name}.asc")).with_suffix(".plt")
HDR = {"tran": "Transient Analysis", "ac": "AC Analysis", "dc": "DC transfer characteristic",
       "noise": "Noise Spectral Density - (V/Hz\u00bd) or (A/Hz\u00bd)"}


def pane(kind, traces, xlog):
    base = 268959746 if kind == "noise" else 524290
    ids = " ".join(f'{{{base + i},0,"{t}"}}' for i, t in enumerate(traces))
    lines = [f"      traces: {len(traces)} {ids}", "      X: (' ',0,0,0,1)"]
    if kind == "ac":
        lines += ["      Y[0]: (' ',0,1e-6,20,10000)", "      Y[1]: (' ',0,-190,40,190)",
                  "      Log: 1 2 0", "      GridStyle: 1", "      PltMag: 1", "      PltPhi: 1 0"]
    else:
        lines += ["      Y[0]: (' ',0,0,1,5)", "      Y[1]: ('_',0,1e+308,0,-1e+308)"]
        if kind == "noise":
            lines += ["      Units: \"V/Hz½\" ('n',0,0,0,1e-08,1e-08,1e-06)"]
        lines += [
                  f"      Log: {1 if xlog else 0} {2 if kind == 'noise' else 0} 0", "      GridStyle: 1"]
    return "   {\n" + "\n".join(lines) + "\n   }"


def write(name, kind, panes, xlog=False):
    body = ",\n".join(pane(kind, p, xlog) for p in panes)
    txt = f"[{HDR[kind]}]\n{{\n   Npanes: {len(panes)}\n{body}\n}}\n"
    target(name).write_text(txt, encoding="cp1252")


def write_noise(name, trace="V(inoise)"):
    """Noise plots use their own header and trace-id range (copied from LTspice's examples)."""
    half = chr(0xBD)
    lines = [f"[Noise Spectral Density - (V/Hz{half} or A/Hz{half})]", "{", "   Npanes: 1", "   {",
             f'      traces: 1 {{268959746,0,"{trace}"}}',
             "      X: ('K',1,0.1,0,1000)",
             "      Y[0]: ('n',1,5e-08,2e-08,2.5e-07)",
             "      Y[1]: ('_',0,1e+308,0,-1e+308)",
             f"      Units: \"V/Hz{half}\" ('n',0,0,0,5e-08,2e-08,2.5e-07)",
             "      Log: 1 0 0", "      GridStyle: 1", "   }", "}", ""]
    with target(name).open("w", encoding="cp1252", newline="") as f:
        f.write("\r\n".join(lines))


PLOTS = {
    "S0_vref": ("dc", [["V(vref)"]]),
    "S1_inamp_dc": ("dc", [["V(a1out)", "V(a2out)", "V(ia_out)", "V(vcm)"]]),
    "S1_inamp": ("ac", [["V(ia_out)"]]),
    "S2_cmrr_mc_ltspice": ("ac", [["V(ia_out)"]]),
    "S3_rld_loop": ("ac", [["-V(rld_amp)/V(rld_x)"]]),
    "S3_rld_tran_on": ("tran", [["V(body)"], ["V(ia_out)"]]),
    "S3_rld_tran_off": ("tran", [["V(body)"], ["V(ia_out)"]]),
    "S4_chain_ac": ("ac", [["V(ia_out)", "V(g_out)", "V(out)"]]),
    # S5_noise.plt is written by hand (noise header format), see write_noise()
    "S6_transient_sine": ("tran", [["V(out)"], ["V(a1out)", "V(a2out)", "V(ia_out)", "V(g_out)"]]),
    "S6_transient_ecg": ("tran", [["V(out)"], ["V(ia_out)", "V(g_out)"]]),
    "S7_leadoff_LA": ("tran", [["V(lo_hi)", "V(lo_lo)"], ["V(ia_out)"]]),
    "S7_leadoff_RA": ("tran", [["V(lo_hi)", "V(lo_lo)"], ["V(ia_out)"]]),
}

if __name__ == "__main__":
    for n, (k, p) in PLOTS.items():
        write(n, k, p, xlog=(k == "noise"))
    write_noise("S5_noise")
    print("wrote", len(PLOTS) + 1, ".plt files")
