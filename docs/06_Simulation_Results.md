# 06 — Simulation Results

[← Documentation index](README.md)

---

Values come from [`../results/data/measured.json`](../results/data/measured.json), extracted from the `.raw` files by `sim/tools/plots.py`. All images: [results index](../results/README.md).

## 1. Headline matrix

| Quantity | Calculated | LTspice | Source | Status |
|---|---:|---:|---|---|
| VREF | 2.500 V | 2.500007 V | `S0_vref` | ✅ |
| IA_OUT at +0.3 V offset | 4.002 V | 3.994 V | `S1_inamp_dc` | ✅ |
| In-amp gain at 50 Hz | 5.008 | 4.981 | `S1_inamp` | ✅ see §2 |
| CMRR, ε = 0.04 / 0.004 | 48.1 / 68.0 dB | 48.2 / 68.0 dB | `S1_inamp` | ✅ |
| Midband gain | 995 V/V | 987 V/V | `S4_chain_ac` | ✅ −0.8 % |
| f_L / f_H | 0.482 / 39.6 Hz | 0.480 / 39.8 Hz | `S4_chain_ac` | ✅ |
| 50 Hz relative to midband | −5.5 dB | −5.5 dB | `S4_chain_ac` | ✅ |
| Input noise, 0.5–40 Hz | 1.0 µV rms | 0.98 µV rms | `S5_noise` | ✅ |
| RLD phase margin, 2.2 nF | 65° | 66.7° | `S3_rld_loop` | ✅ |
| DC error at OUT | ≤ 15 mV (OPA2333) | 8.7 mV (LT6020) | `S8_LT6020_op` | ⚠️ different part |
| Lead-off delay | few ms | 0.14 ms | `S7_leadoff_*` | ✅ |

## 2. In-amp and CMRR

The gain is 0.6 % low because the 100 MΩ pull-downs load the 561 kΩ source resistance (100/100.561 = 0.9944).

![CMRR Monte Carlo](../results/plots/S2_2_cmrr_monte_carlo.png)

| Tolerance | Worst case, calculated | Minimum of 500 | Median |
|---|---:|---:|---:|
| 1 % | 48.0 dB | 50.4 dB | 61.8 dB |
| 0.1 % | 68.0 dB | 70.4 dB | 81.8 dB |

## 3. Frequency response

![Bode plot](../results/ltspice/waveforms/S4_chain_ac_waveform.png)

## 4. Right-leg drive

![Loop gain](../results/ltspice/waveforms/S3_rld_loop_waveform.png)

| 50 Hz amplitude | RLD off | RLD on | Ratio |
|---|---:|---:|---:|
| BODY | 98.5 mV pk | 6.95 mV pk | 14.2 (loop gain at 50 Hz: 14.5) |
| IA_OUT, matched resistors | 0.222 µV pk | 0.015 µV pk | 14.3 |

Amplitudes are least-squares fits at 50 Hz. A peak-to-peak reading of IA_OUT is not usable here: settling drift of 50–60 µV hides the 50 Hz component.

## 5. Noise

![Input noise](../results/ltspice/waveforms/S5_noise_waveform.png)

*Rin = 510 kΩ (upper) and 100 kΩ (lower). The protection resistors dominate.*

## 6. Full system

![Synthetic ECG](../results/ltspice/waveforms/S6_transient_ecg_waveform.png)

*Synthetic ECG (sum of Gaussians, not a recording), 0.3 V offset, mains coupled. The R wave at OUT is 907 mV against 995 mV for an unfiltered 1 mV peak.*

## 7. Device substitution

| Op-amp | OUT − VREF | Gain at 10 Hz | Noise |
|---|---:|---:|---:|
| Ideal (Aol = 100k) | −5.0 mV | 985.7 | 0.86 µV rms |
| LT6020 | +8.7 mV | 986.9 | 0.98 µV rms |
| LT1013 | +782 mV | 986.1 | 0.91 µV rms |
| LT1013, R201 = 1 Ω | −4.0 mV | — | — |

The ideal error is finite open-loop gain: 2.5 V / 100k = 25 µV, × 125 = 3.1 mV at G_OUT. The LT1013 error is bias current through R201.

---

**Previous:** [05 — LTspice Simulation](05_LTspice_Simulation.md) · **Next:** [07 — Components and BOM](07_Components_and_BOM.md)
