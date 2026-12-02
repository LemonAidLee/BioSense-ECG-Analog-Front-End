# 05 — LTspice Simulation

[← Documentation index](README.md)

---

All runs use **LTspice 24.0.12**. Files: [`../sim/`](../sim/README.md).

## 1. Strategy

| Phase | Objective | Benches |
|---|---|---|
| **A — Stages** | Check each block against its equation | S0, S1, S2, S3 |
| **B — Chain** | Frequency response and noise of the cascade | S4, S5 |
| **C — System** | Everything together, including fault cases | S6, S7 |
| **D — Device substitution** | Same chain, different op-amps, with an ideal control | S8 |

## 2. File inventory

| Bench | Analysis | Purpose |
|---|---|---|
| `S0_vref` | `.dc` | VREF against load current |
| `S1_inamp_dc` | `.dc` | Electrode-offset range |
| `S1_inamp` | `.ac`, stepped | Differential and common-mode gain against ε |
| `S2_cmrr_mc` | `.ac lin 2 50 51` | 2 × 500 Monte Carlo runs with `mc()` |
| `S2_cmrr_mc_ltspice` | `.ac`, `mc()` | 100 builds drawn in LTspice |
| `S3_rld_loop` | `.ac`, stepped | RLD loop gain, voltage injection at RLD_AMP / RLD_X |
| `S3_rld_tran_on`, `_off` | `.tran` | 50 Hz on the body |
| `S4_chain_ac` | `.ac` | Full-chain response |
| `S5_noise` | `.noise` | Input-referred noise |
| `S6_transient_sine`, `_ecg` | `.tran` | Full system |
| `S7_leadoff_LA`, `_RA` | `.tran` | Electrode removed at 3 s |
| `S8_*` | `.op`, `.ac`, `.noise` | Ideal / LT6020 / LT1013, plus the R201 bias-current control |

## 3. Body models

| Model | Contents | Used by |
|---|---|---|
| **A** | Ideal common-mode and differential sources | S1, S2, S4, S5, S8 |
| **B** | 325 V pk mains through 1.8 pF, 200 pF to earth, three 51 kΩ ∥ 47 nF electrodes | S3, S6, S7 |

Both are assumptions, and both use **perfectly matched electrodes**.

## 4. Op-amp models

| Where | Model | Why |
|---|---|---|
| Signal path, RLD | LT6020 | Converges in every circuit used here |
| U7, U8 | UniversalOpAmp2 with OPA2333 datasheet values, Aol reduced to 120 dB | Needs rail-to-rail input; 130 dB stalled the 6 s runs |
| S2, S8 control | LTspice ideal `opamp` | Isolates resistor mismatch; control case |

The intended part, OPA2333, was **not** simulated with a vendor model.

## 5. Convergence and pitfalls

- The ADA4528-1 did not find an operating point in the full chain in the attempts made (the longest was stopped after 13 minutes).
- Model-B circuits need LTspice's pseudo-transient to find the operating point.
- A stepped parameter named `tol` was silently ignored.
- `mc()` with the encrypted ADA4528-1 model was impractically slow; S2 uses ideal op-amps.
- A `.dc` sweep of a source that also has AC/SINE settings returned wrong points; `S1_inamp_dc` uses plain DC sources.

---

**Previous:** [04 — Analog Circuit Design](04_Analog_Circuit_Design.md) · **Next:** [06 — Simulation Results](06_Simulation_Results.md)
