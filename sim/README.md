# sim/: LTspice benches for the BioSense ECG AFE

All verification benches (S0–S8) for the design in [the design documents](../docs/README.md), generated from Python so the schematics, netlists and plot settings stay consistent. The results (images and numbers) are in [`../results/`](../results/README.md).

## Layout

```
sim/
├── tools/                      scripts (run them from this folder)
│   ├── asc_builder.py          draws each stage (VREF, in-amp, HPF+gain, Sallen-Key, RLD, lead-off, body models)
│   ├── benches.py              defines S0–S8 · build (write .asc, check + export .net) · run (LTspice batch) · mc (S2 Monte Carlo)
│   ├── make_plt.py             LTspice plot settings (.plt): which traces each waveform window shows
│   ├── rawfile.py              reads LTspice .raw files (spicelib)
│   ├── plots.py                backup matplotlib plots + results/data/measured.json
│   ├── capture_all.ps1         LTspice's own schematic / waveform images (vector EMF → PNG), one window at a time
│   ├── shot_sch.ps1, shot_wave.ps1, ltwin.ps1   helpers used by capture_all.ps1
│   └── trim_png.py             trims the white margin around exported images
└── benches/                    one folder per bench; each .asc sits with its .net, .plt (+ generated .raw/.log)
    ├── S0_vref/                VREF generator, load regulation                         (docs 04 §1)
    ├── S1_inamp/               S1_inamp_dc (DC input range), S1_inamp (gain, CMRR vs ε)  (04 §2–3)
    ├── S2_cmrr_mc/             S2_cmrr_mc (500 runs per tolerance), S2_cmrr_mc_ltspice (100 runs, for the waveform image)  (04 §3)
    ├── S3_rld/                 S3_rld_loop (loop gain, PM), S3_rld_tran_on / _off (50 Hz on the body)  (04 §6)
    ├── S4_chain_ac/            full-chain Bode plot                                    (04 §4–5)
    ├── S5_noise/               input-referred noise, Rin 510k vs 100k                  (04 §8)
    ├── S6_transient/           full system: 1 mV sine, synthetic ECG (+ ecg_vdp/vdn.txt PWL stimuli)
    ├── S7_leadoff/             LA / RA electrode removed at t = 3 s                    (04 §7)
    └── S8_opamp_swap/          same chain with ideal / LT6020 / LT1013: .op, .ac, .noise  (04 §4)
```

`benches.py build` copies `opamp.sub` (LTspice's ideal op-amp, owned by Analog Devices) from your LTspice install into `S2_cmrr_mc/` and `S8_opamp_swap/`, so each deck finds it next to its netlist.

## Commands

```bash
cd sim/tools
python benches.py build            # all benches, or e.g.: python benches.py build S3 S4
python benches.py run              # LTspice batch runs (the LT6020 model is encrypted, so LTspice runs it itself)
python benches.py mc               # S2 Monte Carlo in LTspice (2 x 500 runs)
python make_plt.py                 # plot settings for the waveform windows
python plots.py                    # backup plots -> results/plots, numbers -> results/data
powershell -File capture_all.ps1 -benches "S4_chain_ac,S5_noise"                  # LTspice schematic images
powershell -File capture_all.ps1 -benches "S4_chain_ac,S5_noise" -kind waveform   # LTspice waveform images
```

`capture_all.ps1` opens LTspice, drives it, and closes it again for every bench. Leave the mouse and keyboard alone while it runs. It turns off LTspice's *Print Monochrome* option only while capturing, so the images keep LTspice's colours, then restores it.

## Model choices (details in [05 — LTspice Simulation](../docs/05_LTspice_Simulation.md))

- Signal path: **LT6020**. The ADA4528-1 model does not converge in the full circuit.
- Lead-off comparators U7/U8: **UniversalOpAmp2 set to OPA2333 values**, because they need rail-to-rail inputs. Aol is 120 dB to keep the transients fast.
- S2 and S8 "ideal": LTspice's `opamp` (`opamp.sub`).

Generated files are not in the repository: `.net` (made by `benches.py build`), `.raw`/`.log` (made by `benches.py run`, ≈ 460 MB in total) and `opamp.sub` (copied from your LTspice install by `build`).
