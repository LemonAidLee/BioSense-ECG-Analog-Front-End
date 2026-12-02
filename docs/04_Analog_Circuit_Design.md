# 04 — Analog Circuit Design

[← Documentation index](README.md)

---

## 1. VREF generator (S0)

Divider R601 = R602 = 100 kΩ from 5 V, C601 = 10 µF, buffered by follower U6.

$$R_{th} = 100\text{k}\parallel100\text{k} = 50\ \text{k}\Omega,\qquad f_c = \frac{1}{2\pi R_{th}C_{601}} = 0.32\ \text{Hz}$$

Without the follower, a 10 µA load would pull VREF down by 10 µA × 50 kΩ = 0.5 V. With it, LTspice shows a change of −1 µV at 100 µA.

## 2. Instrumentation amplifier (S1)

Three op-amps: input stage U1A/U1B, difference stage U1C.

$$G_1 = 1 + \frac{2R_f}{R_G} = 1 + \frac{2(20.0\ \text{k})}{2 \times 4.99\ \text{k}} = 5.008$$

**Why only ×5:** the electrode offset passes through at the same gain before the high-pass filter can remove it, so $G_1 \times 0.3\ \text{V} < 2.3\ \text{V}$ gives $G_1 < 7.67$. At +0.3 V offset, IA_OUT = 4.002 V (calculated) and 3.994 V (LTspice).

$R_G$ is split in two, so its midpoint gives the common-mode voltage $V_{CM}$ that the right-leg drive needs.

## 3. CMRR (S1, S2)

For the unity-gain subtractor with one resistor off by a fraction ε, superposition gives

$$A_c = \frac{\epsilon}{2+\epsilon} \approx \frac{\epsilon}{2},\qquad
\text{CMRR}_{diff} \approx \frac{1 + R_2/R_1}{4t}\ \ (\text{four resistors at tolerance } t),\qquad
\text{CMRR}_{total} \approx G_1 \cdot \text{CMRR}_{diff}$$

| Tolerance | CMRR (worst case) | 100 mV of CM appears as | LTspice |
|---|---|---|---|
| 1 % | 250 (48 dB) | 400 µV at the input, 40 % of the ECG | 48.2 dB; Monte Carlo minimum 50.4 dB |
| 0.1 % | 2500 (68 dB) | 40 µV | 68.0 dB; Monte Carlo minimum 70.4 dB |

So the difference-stage resistors R101 – R104 are **0.1 %**.

## 4. High-pass filter + main gain (S4)

C201 = 1 µF (film) with R201 = 330 kΩ to VREF, then a non-inverting stage with R202 = 1.00 kΩ and R203 = 124 kΩ:

$$f_L = \frac{1}{2\pi R_{201}C_{201}} = 0.482\ \text{Hz},\qquad A_3 = 1 + \frac{R_{203}}{R_{202}} = 125$$

**DC error budget** (gain stage and Sallen-Key; the HPF blocks the in-amp's own offset):

$$V_{ooT} = (1 + R_{203}/R_{202})\,V_{io} + I_B R_{201} \times 125$$

| Op-amp | At G_OUT | At OUT (×1.59) |
|---|---|---|
| OPA2333 (Vio ≤ 10 µV, IB ≤ 200 pA) | 9.5 mV | **15 mV** (LTspice with LT6020: 8.7 mV) |
| MCP6004 (Vio ≤ 4.5 mV) | 0.56 V | 0.89 V, rejected |

**Which term dominates depends on the op-amp.** `S8_LT1013_op` gives 782 mV at OUT. With R201 = 1 Ω (`S8_LT1013_op_r201_1ohm`) it is −4.0 mV, so almost all of that error is bias current through R201, not offset voltage.

Bandwidth: GBW / noise gain = 350 kHz / 125 = 2.8 kHz, far above 40 Hz.

## 5. Sallen-Key low-pass (S4)

Equal components, R301 = R302 = 40.2 kΩ, C301 = C302 = 100 nF. Butterworth needs $A_F = 1.586$, set with R303 = 10.0 kΩ and R304 = 5.90 kΩ:

$$f_H = \frac{1}{2\pi RC} = 39.6\ \text{Hz},\qquad A_F = 1 + \frac{R_{304}}{R_{303}} = 1.590,\qquad Q = \frac{1}{3 - A_F} = 0.709$$

Attenuation: −5.5 dB at 50 Hz (so the low-pass does **not** remove mains; the RLD and CMRR do) and −20 dB at the 125 Hz Nyquist frequency of a 250 SPS ADC.

**Total gain:** 5.008 × 125 × 1.590 = **995 V/V (59.96 dB)**. LTspice: 987 V/V, 0.480 – 39.8 Hz. The largest input before clipping is 2.3 V / 995 ≈ 2.3 mV, so a 4 mV QRS would clip. This is a recorded trade-off (use A₃ ≈ 50 for 4 mV of range).

## 6. Right-leg drive (S3)

VCM → follower U4 → R401 = 100 kΩ → inverting integrator U5 (C401, + input at VREF) → R402 = 510 kΩ → RL electrode.

Body model (an assumption): mains 325 V pk couples through $C_{pwr}$ = 1.8 pF, the body has $C_{body}$ = 200 pF to earth, and each electrode is 51 kΩ ∥ 47 nF. Without RLD the body carries $I_d \times 561\ \text{k}\Omega \approx 103$ mV pk.

$$T(f) \approx \frac{1}{j2\pi f R_{401}C_{401}}\cdot\frac{1}{1 + jf/f_p},\qquad f_p = \frac{1}{2\pi (561\ \text{k})(201.8\ \text{pF})} = 1.40\ \text{kHz}$$

| C401 | Crossover (calc / sim) | Phase margin (calc / sim) | \|T(50 Hz)\| (calc / sim) |
|---|---|---|---|
| 470 pF | 1970 / 2009 Hz | 35° / 36° | 68 / 66 |
| 1 nF | 1210 / 1220 Hz | 49° / 51° | 32 / 31 |
| **2.2 nF** | **655 / 652 Hz** | **65° / 67°** | **14.5 / 14.2** |
| 4.7 nF | 330 / 325 Hz | 77° / 78° | 6.8 / 6.6 |
| 10 nF | 158 / 155 Hz | 84° / 84° | 3.2 / 3.1 |

2.2 nF is chosen for margin, since the body model is uncertain. In the time domain the 50 Hz on the body falls from 98.5 mV to 6.9 mV pk. Worst-case current into the body is 5 V / 510 kΩ = 9.8 µA.

## 7. Lead-off detector (S7)

100 MΩ pull-downs on both in-amp inputs. When an electrode comes off, its input falls to 0 V, so IA_OUT saturates: **low** if LA is lost, **high** if RA is lost. A window comparator catches either case:

- **U7 (high side), non-inverting Schmitt:** R505 = 20 kΩ, R506 = 1 MΩ, reference 4.41 V (10 kΩ / 75 kΩ). $V_{UT} = V_R(1 + R_{505}/R_{506}) = 4.5$ V, $H = 5\ \text{V}\cdot R_{505}/R_{506} = 98$ mV.
- **U8 (low side), inverting Schmitt:** reference divider 196 kΩ / 22.1 kΩ (0.507 V, 19.9 kΩ Thevenin) with R507 = 1 MΩ; trips at 0.5 V.

The pull-down current shifts both inputs by 25 nA × 561 kΩ = 14 mV, which is common mode and so harmless. The comparators **must have rail-to-rail inputs**, because the 4.5 V threshold is outside a standard op-amp's input range on a 5 V supply.

## 8. Noise (S5)

Sources (root-sum-square): two 510 kΩ input resistors (92 nV/√Hz each), two 51 kΩ electrodes (29 nV/√Hz), two op-amps (≈ 55 nV/√Hz). Total ≈ 157 nV/√Hz. Over a 43 Hz noise bandwidth that is about **1.0 µV rms ≈ 6.8 µVp-p**. LTspice gives 0.98 µV rms, and 0.62 µV rms with 100 kΩ input resistors, which confirms the 510 kΩ protection resistors dominate.

---

**Previous:** [03 — Signal Path](03_Signal_Path.md) · **Next:** [05 — LTspice Simulation](05_LTspice_Simulation.md)
