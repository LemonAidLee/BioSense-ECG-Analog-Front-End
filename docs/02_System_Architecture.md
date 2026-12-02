# 02 — System Architecture

[← Documentation index](README.md)

---

## 1. Block diagram

![Block diagram](../figures/png/step01_block_diagram.png)

## 2. Blocks

| Block | Devices | Function |
|---|---|---|
| VREF generator | U6 | Buffered 2.5 V virtual ground |
| Instrumentation amplifier | U1A, U1B, U1C | ×5.008 differential gain, common-mode rejection |
| High-pass + gain | U2 | 0.482 Hz corner, ×125 |
| Sallen-Key low-pass | U3 | 39.6 Hz Butterworth, ×1.590 |
| Right-leg drive | U4, U5 | Senses V_CM, drives the inverse into RL |
| Lead-off detector | U7, U8 | 0.5 V / 4.5 V window on IA_OUT |

## 3. Single-supply rule

Every node a textbook connects to ground as a *signal reference* connects to **VREF = 2.5 V**. Real 0 V is used only for supplies, the reference dividers and the lead-off pull-downs. Usable output swing is taken as 0.2–4.8 V (an assumption, ±2.3 V about VREF).

## 4. Complete schematic

![Complete LTspice schematic](../results/ltspice/schematics/S6_transient_sine_schematic.png)

*`S6_transient_sine.asc`, exported by LTspice. The body model on the left exists only in simulation.*

---

**Previous:** [01 — Project Overview](01_Project_Overview.md) · **Next:** [03 — Signal Path](03_Signal_Path.md)
