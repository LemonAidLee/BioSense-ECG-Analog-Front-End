# 01 — Project Overview

[← Documentation index](README.md)

---

## 1. What I designed

A **single-lead ECG analog front end** that runs from one 5 V rail: from two arm electrodes to the input of a 16-bit ADC, with a right-leg-drive loop and lead-off detection.

## 2. The engineering problem

| Property at the electrodes | Consequence | What handles it |
|---|---|---|
| QRS of about 1 mV | Far too small for the ADC range | Total gain of 995 |
| Up to ±300 mV electrode DC offset | 300× the signal; saturates a high-gain first stage | In-amp limited to ×5, then a 0.48 Hz high-pass |
| About 100 mV of 50 Hz common mode | 100× the signal, next to the ECG band | CMRR (0.1 % resistors) and right-leg drive |
| Wideband noise | Degrades the trace and aliases | 39.6 Hz Butterworth low-pass |
| An electrode can fall off | The output looks valid but is not | Window comparator with hysteresis |

## 3. Where each number comes from

| Level | Meaning | Example |
|---|---|---|
| **Calculated** | Hand calculation | f_L = 1/(2π·330 kΩ·1 µF) = 0.482 Hz |
| **Simulated** | LTspice, with the bench named | `S4_chain_ac`: f_L = 0.480 Hz |
| **Measured** | Bench hardware | None. Nothing has been built |

## 4. Current status

- Circuit design and hand calculations: complete
- LTspice benches S0–S8: complete
- PCB, firmware, hardware: not started

> **Not a medical device.** Never connect a circuit like this to a person while it is powered from mains.

---

**Next:** [02 — System Architecture](02_System_Architecture.md)
