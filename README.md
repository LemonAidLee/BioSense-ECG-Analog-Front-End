# BioSense: Single-Lead ECG Analog Front End (LTspice)

A single-supply (5 V) analog front end that extracts a **1 mV heartbeat from up to 300 mV of electrode offset and about 100 mV of 50 Hz mains interference**. It is designed by hand from op-amp and active-filter theory, then verified stage by stage in LTspice against those hand calculations.

![Complete schematic in LTspice](results/ltspice/schematics/S6_transient_sine_schematic.png)

| | |
|---|---|
| **Signal path** | 3-op-amp instrumentation amplifier (×5) → 0.48 Hz high-pass → ×125 gain → 2nd-order Sallen-Key Butterworth low-pass (39.6 Hz, ×1.59) → ADC |
| **Interference rejection** | CMRR from matched resistors, plus a **right-leg drive** (integrator) loop that cancels mains pickup on the body |
| **Safety / diagnostics** | Lead-off window comparator (Schmitt triggers) flags a disconnected electrode; RLD current ≤ 9.8 µA |
| **Supply** | Single 5 V rail with a buffered 2.5 V virtual ground (VREF) |
| **Verification** | 9 LTspice test benches (S0–S8): DC range, CMRR (+ Monte Carlo), loop stability, frequency response, noise, full-system transients, lead-off, op-amp comparison |

## Results: hand calculation vs LTspice

| Quantity | Hand calculation | LTspice |
|---|---|---|
| Total gain | 995 V/V (59.96 dB) | 987 V/V (59.89 dB) |
| Pass band (−3 dB) | 0.482 – 39.6 Hz | 0.480 – 39.8 Hz |
| CMRR, worst case with 1 % / 0.1 % resistors | 48.1 / 68.0 dB | 48.2 / 68.0 dB |
| CMRR Monte Carlo, 500 builds each (1 % / 0.1 %) | ≥ 48 / ≥ 68 dB | min 50.4 / 70.4 dB, median 61.8 / 81.8 dB |
| RLD loop, C401 = 2.2 nF: crossover / phase margin | 655 Hz / 65° | 652 Hz / 66.7° |
| 50 Hz common mode on the body, RLD off → on | 103 → 7 mV pk | 98.5 → 6.9 mV pk |
| Input-referred noise, 0.5–40 Hz | 1.0 µV rms (6.8 µVp-p) | 0.98 µV rms (6.5 µVp-p) |
| DC error at the output | ≤ 15 mV | 8.7 mV (LT6020) |
| Lead-off detection (LA or RA removed) | within a few ms | 0.14 ms, no false triggers |

Every image and number is indexed in [results/README.md](results/README.md). The design derivations are in [docs/](docs/README.md).

<table>
<tr>
<td><img src="results/ltspice/waveforms/S4_chain_ac_waveform.png" alt="Bode plot"><br><sub><b>Frequency response</b> at IA_OUT, G_OUT and OUT (phase dotted)</sub></td>
<td><img src="results/ltspice/waveforms/S3_rld_loop_waveform.png" alt="RLD loop gain"><br><sub><b>RLD loop gain</b> for C401 = 0.47 to 10 nF: choosing the phase margin</sub></td>
</tr>
<tr>
<td><img src="results/ltspice/waveforms/S2_cmrr_mc_ltspice_waveform.png" alt="Monte Carlo"><br><sub><b>Monte Carlo</b>: common-mode gain of 100 random builds with 1 % resistors</sub></td>
<td><img src="results/ltspice/waveforms/S6_transient_ecg_waveform.png" alt="ECG transient"><br><sub><b>Full system</b> with a synthetic ECG, 0.3 V electrode offset and mains pickup</sub></td>
</tr>
</table>

## Engineering findings

Simulating the whole system, not just each stage, exposed problems that the stage-by-stage hand calculations had not shown:

1. **The lead-off comparators need rail-to-rail inputs.** The high-side threshold (4.5 V) sits near the 5 V rail. With a non-rail-to-rail-input op-amp (LT6020) as U7, a disconnected RA electrode was **never flagged**. With an OPA2333-class rail-to-rail-input model, both electrodes trip in 0.14 ms.
2. **Typical vs worst case.** Four 1 % resistors guarantee only 48 dB of CMRR, but the median random build reaches 61.8 dB. The design therefore uses 0.1 % parts for the difference stage and relies on the RLD for the rest.
3. **Bias current, not offset, rules out the LT1013.** It gives **+782 mV** of DC error at OUT (LT6020: +8.7 mV). Replacing R201 = 330 kΩ with 1 Ω drops it to −4 mV, so the error is bias current through R201.
4. **Settling drift can masquerade as hum.** A peak-to-peak reading of the in-amp output suggested microvolts of 50 Hz leak; fitting the 50 Hz component gives 0.22 µV, or 0.015 µV with the RLD on.

## Repository layout

```
├── docs/                 numbered engineering documents 01–08 and index
├── figures/              circuitikz source + PNGs of the circuit at each design step
├── sim/
│   ├── benches/          LTspice benches S0–S8 (.asc schematics + .plt plot settings)
│   └── tools/            Python/PowerShell: generate the schematics, run LTspice, plot, capture LTspice images
└── results/
    ├── ltspice/          schematic and waveform images exported by LTspice itself
    ├── plots/            matplotlib versions annotated with hand calc vs simulation
    └── data/             every measured number (measured.json) and the Monte Carlo runs
```

## Reproducing the results

**You need:** Windows, [LTspice 24](https://www.analog.com/ltspice), Python 3.11+, and `pip install -r requirements.txt`.

To just look at the circuits, open any `.asc` in `sim/benches/` with LTspice and press Run; the `.plt` next to it opens the matching traces.

To regenerate everything:

```bash
cd sim/tools
python benches.py build      # write the .asc files and export netlists with LTspice
python benches.py run        # run every bench in LTspice batch mode
python benches.py mc         # CMRR Monte Carlo, 1000 runs
python plots.py              # annotated plots + results/data/measured.json
python make_plt.py           # LTspice plot settings
powershell -File capture_all.ps1 -benches "S4_chain_ac"                  # LTspice schematic image
powershell -File capture_all.ps1 -benches "S4_chain_ac" -kind waveform   # LTspice waveform image
```

Details for each script are in [sim/README.md](sim/README.md). The capture script drives the LTspice window, so leave the mouse and keyboard alone while it runs.

## Verification status

| Item | Calculated | Simulated | Built |
|---|:--:|:--:|:--:|
| Signal chain (gain, band, noise) | ✓ | ✓ | — |
| CMRR (resistor mismatch) | ✓ | ✓ | — |
| RLD loop | ✓ | ✓ (assumed body model) | — |
| Lead-off | ✓ | ✓ (behavioural comparator) | — |
| Electrode mismatch, supply ripple | — | — | — |

## Limitations

- **A 4 mV QRS would clip** (limit about 2.3 mV); see [04](docs/04_Analog_Circuit_Design.md).
- **Electrodes are modelled as perfectly matched**, so real CMRR may be lower.

- **Simulation only.** Nothing here has been built or measured on hardware yet.
- **The body model is an assumption** (1.8 pF coupling to 325 V pk mains, 200 pF to earth, 51 kΩ ∥ 47 nF electrodes). Real interference levels depend on the room.
- **The ECG in S6 is synthetic** (sum of Gaussians, 72 bpm), not a recording.
- **The design op-amp (OPA2333) is approximated.** The signal path uses the LT6020; the comparators use LTspice's UniversalOpAmp2 set to OPA2333 datasheet values.
- **Not a medical device.** Do not connect a circuit like this to a person while it is powered from mains.

## License

[MIT](LICENSE). LTspice and its device models (including `opamp.sub`) belong to Analog Devices and are not included. The build script copies `opamp.sub` from your own LTspice installation.
