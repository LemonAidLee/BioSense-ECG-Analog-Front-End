# BioSense ECG AFE: LTspice results (benches S0–S8)

Every number below is **simulated** in LTspice 24.0.12 and compared with the **hand calculation** in [the design documents](../docs/README.md). The raw values are in [data/measured.json](data/measured.json).

- **LTspice captures are the primary images** (folder [`ltspice/`](ltspice/): `schematics/` and `waveforms/`). Each is exported by LTspice itself as a vector EMF (*Export image to .emf*), one window at a time: the schematic alone, or the waveform window alone, maximised. They are then rendered to PNG. Colours are LTspice's own; your *Print Monochrome* setting is switched off only during capture and then restored. To regenerate: `sim/tools/capture_all.ps1`.
- **Matplotlib plots** (folder [`plots/`](plots/)) are the **backup / repo versions**: the same `.raw` data with titles, hand-calc vs simulated boxes, and annotations ([`sim/tools/plots.py`](../sim/tools/plots.py)).
- **Op-amp:** the LT6020 throughout the signal path. U7/U8 (lead-off comparators) are LTspice's UniversalOpAmp2 set to OPA2333 values, because they need rail-to-rail inputs. See "Model notes" below.


## LTspice captures (primary)

| Bench / step | Schematic | Waveform window | What the waveform shows |
|---|---|---|---|
| S0 / Step 2 | [schematic](ltspice/schematics/S0_vref_schematic.png) | [waveform](ltspice/waveforms/S0_vref_waveform.png) | V(vref) vs load current 0–100 µA |
| S1a / Step 3 | [schematic](ltspice/schematics/S1_inamp_dc_schematic.png) | [waveform](ltspice/waveforms/S1_inamp_dc_waveform.png) | A1OUT, A2OUT, IA_OUT, VCM vs electrode offset −0.3…+0.3 V |
| S1b / Step 4 | [schematic](ltspice/schematics/S1_inamp_schematic.png) | [waveform](ltspice/waveforms/S1_inamp_waveform.png) | IA_OUT for differential and common-mode input, ε = 0 / 0.004 / 0.04 |
| S2 / Step 4 | [schematic](ltspice/schematics/S2_cmrr_mc_ltspice_schematic.png) | [waveform](ltspice/waveforms/S2_cmrr_mc_ltspice_waveform.png) | 100 Monte Carlo builds (1 %): common-mode gain spread |
| S3a / Step 10 | [schematic](ltspice/schematics/S3_rld_loop_schematic.png) | [waveform](ltspice/waveforms/S3_rld_loop_waveform.png) | RLD loop gain −V(rld_amp)/V(rld_x) for C401 = 0.47…10 nF (phase dotted) |
| S3b / Step 10 | [schematic, RLD off](ltspice/schematics/S3_rld_tran_off_schematic.png) | [RLD on](ltspice/waveforms/S3_rld_tran_on_waveform.png) · [RLD off](ltspice/waveforms/S3_rld_tran_off_waveform.png) | 50 Hz on BODY and at IA_OUT |
| S4 / Steps 5, 8, 9 | [schematic](ltspice/schematics/S4_chain_ac_schematic.png) | [waveform](ltspice/waveforms/S4_chain_ac_waveform.png) | Bode plot of IA_OUT, G_OUT, OUT |
| S5 / Step 12 | [schematic](ltspice/schematics/S5_noise_schematic.png) | [waveform](ltspice/waveforms/S5_noise_waveform.png) | Input-referred noise, Rin = 510k (blue) and 100k (green) |
| S6 | [schematic (full system)](ltspice/schematics/S6_transient_sine_schematic.png) | [sine](ltspice/waveforms/S6_transient_sine_waveform.png) · [synthetic ECG](ltspice/waveforms/S6_transient_ecg_waveform.png) | OUT and internal nodes, 0–6 s |
| S7 / Step 11 | [schematic](ltspice/schematics/S7_leadoff_LA_schematic.png) | [LA off](ltspice/waveforms/S7_leadoff_LA_waveform.png) · [RA off](ltspice/waveforms/S7_leadoff_RA_waveform.png) | IA_OUT, LO_HI, LO_LO; electrode removed at 3 s |
| S8 / Step 6 | [schematic (ideal op-amps)](ltspice/schematics/S8_ideal_ac_schematic.png) | numeric table only ([S8_2](plots/S8_2_opamp_comparison.png)) | |

## Index (numbers + backup plots)

| # | File | Bench / guide step | What it shows | Hand calc | Simulated |
|---|---|---|---|---|---|
| 1 | [S0_vref_schematic.png](ltspice/schematics/S0_vref_schematic.png) | S0 / Step 2 | VREF generator + load source | | |
| 2 | [S0_2_vref_vs_load.png](plots/S0_2_vref_vs_load.png) | S0 / Step 2 | VREF vs a 0–100 µA load | 2.500 V; a bare divider would drop 0.5 V at 10 µA | 2.500007 V; −1.0 µV at 100 µA |
| 3 | [S1_inamp_dc_schematic.png](ltspice/schematics/S1_inamp_dc_schematic.png) | S1a / Step 3 | In-amp + body model A (plain DC sources) | | |
| 4 | [S1_2_inamp_dc_range.png](plots/S1_2_inamp_dc_range.png) | S1a / Step 3 | Node voltages for −0.3…+0.3 V electrode offset | IA_OUT 4.002 V at +0.3 V | 3.994 V; all nodes inside 0.2–4.8 V |
| 5 | [S1_inamp_schematic.png](ltspice/schematics/S1_inamp_schematic.png) | S1b / Step 4 | In-amp with R104 = 10k(1+ε) | | |
| 6 | [S1_4_inamp_gain_cmrr.png](plots/S1_4_inamp_gain_cmrr.png) | S1b / Step 4 | A_d and A_c vs frequency | G₁ 5.008; CMRR 48.1 dB (ε = 0.04), 68.0 dB (ε = 0.004) | 4.98 (100 M pull-down loading); 48.2 dB, 68.0 dB; 127 dB with ε = 0 |
| 7 | [S2_cmrr_mc_ltspice_schematic.png](ltspice/schematics/S2_cmrr_mc_ltspice_schematic.png) | S2 / Step 4 | Monte Carlo deck: R101–R104 = mc(10k, tolr), ideal op-amps | | |
| 8 | [S2_2_cmrr_monte_carlo.png](plots/S2_2_cmrr_monte_carlo.png) | S2 / Step 4 | CMRR histograms, 500 runs per tolerance | worst case 48.0 dB (1 %), 68.0 dB (0.1 %) | min / median: 50.4 / 61.8 dB (1 %), 70.4 / 81.8 dB (0.1 %); 0 runs below worst case |
| 9 | [S3_rld_loop_schematic.png](ltspice/schematics/S3_rld_loop_schematic.png) | S3a / Step 10 | In-amp + RLD + body model B, Vinj loop break | | |
| 10 | [S3_2_rld_loop_gain.png](plots/S3_2_rld_loop_gain.png) | S3a / Step 10 | Loop gain T for C401 = 0.47…10 nF | 2.2 nF: f_c 655 Hz, PM 65°, \|T(50)\| 14.5 | 652 Hz, 66.7°, 14.2 (all five rows within 2°) |
| 11 | [S3_rld_tran_off_schematic.png](ltspice/schematics/S3_rld_tran_off_schematic.png) | S3b / Step 10 | "No RLD" version (R402 to VREF) | | |
| 12 | [S3_3_rld_cm_suppression.png](plots/S3_3_rld_cm_suppression.png) | S3b / Step 10 | 50 Hz on the body, RLD off vs on | 103 mV → 7 mV peak (14.5×) | 98.5 mV → 6.9 mV (14.2×); IA_OUT 50 Hz, fitted: 0.222 → 0.015 µV |
| 13 | [S4_chain_ac_schematic.png](ltspice/schematics/S4_chain_ac_schematic.png) | S4 / Steps 5, 8 | Full signal chain + body model A | | |
| 14 | [S4_2_chain_bode.png](plots/S4_2_chain_bode.png) | S4 / Steps 5, 8, 9 | Bode plot at IA_OUT, G_OUT, OUT | 995 V/V, f_L 0.482 Hz, f_H 39.6 Hz, −5.5 dB at 50 Hz | 987 V/V, 0.480 Hz, 39.8 Hz, −5.5 dB |
| 15 | [S5_noise_schematic.png](ltspice/schematics/S5_noise_schematic.png) | S5 / Step 12 | Noise deck (Rin stepped) | | |
| 16 | [S5_2_noise.png](plots/S5_2_noise.png) | S5 / Step 12 | Input-referred noise density | 1.0 µV rms, 6.8 µVp-p (Rin 510k) | 0.98 µV rms, 6.5 µVp-p; 0.62 µV rms with 100k |
| 17 | [S6_transient_sine_schematic.png](ltspice/schematics/S6_transient_sine_schematic.png) | S6 | Complete system: body model B, in-amp, HPF, gain, SK, RLD, lead-off | | |
| 18 | [S6_2_transient_sine.png](plots/S6_2_transient_sine.png) | S6 | 1 mV 10 Hz sine + 0.3 V offset + mains | 995 mV peak at OUT, no clipping | 987 mV peak; nodes 1.51–3.50 V; flags stay low |
| 19 | [S6_3_transient_synthetic_ecg.png](plots/S6_3_transient_synthetic_ecg.png) | S6 | **Synthetic** 72 bpm ECG (not a recording) | ≈ 995 mV R wave | 907 mV (39.6 Hz LPF rounds the 12 ms R wave) |
| 20 | [S7_leadoff_LA_schematic.png](ltspice/schematics/S7_leadoff_LA_schematic.png) | S7 / Step 11 | Full system + electrode switch S1 | | |
| 21 | [S7_2_leadoff_LA.png](plots/S7_2_leadoff_LA.png) | S7 / Step 11 | LA removed at t = 3 s | LO_LO high "within a few ms" | 0.14 ms; no false trigger |
| 22 | [S7_3_leadoff_RA.png](plots/S7_3_leadoff_RA.png) | S7 / Step 11 | RA removed at t = 3 s | LO_HI high | 0.14 ms; no false trigger |
| 23 | [S8_ideal_ac_schematic.png](ltspice/schematics/S8_ideal_ac_schematic.png) | S8 / Step 6 | Signal chain with ideal op-amps | | |
| 24 | [S8_2_opamp_comparison.png](plots/S8_2_opamp_comparison.png) | S8 / Step 6 | Same circuit with ideal / LT6020 / LT1013 | DC error at OUT ≤ 15 mV (OPA2333) | ideal −5.0 mV (finite Aol), LT6020 +8.7 mV, LT1013 +782 mV (bias current; −4 mV with R201 = 1 Ω) |

## Model notes (what differs from the guide's first plan)

1. **The ADA4528-1 was replaced by the LT6020.** In the full circuit, the ADA4528 model did not find a DC operating point in the attempts made (Gmin and source stepping both fail). The same circuit solves in milliseconds with ideal op-amps. The LT6020 (micropower, rail-to-rail output) converges in the full circuit.
2. **The lead-off comparators need rail-to-rail inputs.** With an LT6020 as U7, the RA-off case never trips: its inputs sit near 4.4 V, outside the LT6020's input range. U7/U8 therefore use UniversalOpAmp2 set to OPA2333 values (rail-to-rail inputs, GBW 350 kHz, 0.16 V/µs, Vos 10 µV). Their open-loop gain is set to 120 dB rather than 130 dB, because 130 dB made the 6 s transients stall. This is a real design point: **choose a rail-to-rail-input part for the comparators.**
3. **S2 uses ideal op-amps.** LTspice's own `mc()` was extremely slow with the vendor models. The op-amps don't matter for this bench: S1 shows 127 dB op-amp-limited CMRR, against 48–68 dB from the resistors.
4. **Body model B needs LTspice's "pseudo transient" to find the operating point** (about 2 s per run). That's normal for a high-gain loop closed through the body.

## Folder layout

```
results/
├── README.md               this index
├── ltspice/schematics/     LTspice schematic exports (primary)
├── ltspice/waveforms/      LTspice waveform-window exports (primary)
├── plots/                  matplotlib versions with hand-calc vs simulated annotations (backup / repo)
└── data/                   measured.json (every number in the tables), S2_mc_results.json (1000 Monte Carlo runs)
```

## Reproduce

See [`sim/README.md`](../sim/README.md) for all the commands (build, run, Monte Carlo, plots, LTspice captures).
