# 03 — Signal Path

[← Documentation index](README.md)

---

Node by node, using the net names in the schematics. All entries are **calculated**; simulated values are in [06](06_Simulation_Results.md).

| Node | What it is | DC with +300 mV offset | 1 mV ECG |
|---|---|---|---|
| RA, LA | After the electrode model | 300 mV differential | 1 mV differential |
| INN, INP | After 510 kΩ protection | 300 mV differential | 1 mV differential |
| A1OUT, A2OUT | In-amp input-stage outputs | ∓0.75 V about V_CM | ∓2.5 mV |
| VCM | R_G midpoint | common-mode voltage | — |
| IA_OUT | In-amp output | VREF + 1.502 V | 5.01 mV |
| HP | After C201 / R201 | VREF (offset blocked) | 5.01 mV |
| G_OUT | After ×125 | VREF + op-amp error | 626 mV |
| OUT | After Sallen-Key | VREF + op-amp error | 995 mV |

**Polarity.** Lead I = V_LA − V_RA. LA feeds U1B → A2OUT → the (+) side of U1C.

**Side branches.** VCM → U4 → U5 → R402 → RL. IA_OUT → U7/U8 → LO_HI, LO_LO.

---

**Previous:** [02 — System Architecture](02_System_Architecture.md) · **Next:** [04 — Analog Circuit Design](04_Analog_Circuit_Design.md)
