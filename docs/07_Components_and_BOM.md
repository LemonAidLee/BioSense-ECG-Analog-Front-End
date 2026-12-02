# 07 — Components and BOM

[← Documentation index](README.md)

---

## 1. Component values

| Ref | Stage | Value |
|---|---|---|
| R601, R602, C601, U6 | VREF | 100 k, 100 k, 10 µF, follower |
| Rin (×2), Rpd (×2) | Input protection, lead-off pull-downs | 510 k, 100 M |
| R105, R106 / R107, R108 | In-amp $R_f$ / $R_G/2$ | 20.0 k / 4.99 k |
| R101 – R104 | Difference stage | 10.0 k, **0.1 %** |
| C201, R201 | High-pass | 1 µF film, 330 k |
| R202, R203 | Gain ×125 | 1.00 k, 124 k |
| R301, R302, C301, C302 | Sallen-Key | 40.2 k, 40.2 k, 100 nF, 100 nF |
| R303, R304 | Sallen-Key gain | 10.0 k, 5.90 k |
| U4, R401, C401, R402 | Right-leg drive | follower, 100 k, 2.2 nF, 510 k |
| R501/R502, R503/R504, R505, R506, R507 | Lead-off | 10.0 k/75.0 k, 196 k/22.1 k, 20.0 k, 1 M, 1 M |

## 2. Op-amps

| Ref | Function | Requirement | Intended part |
|---|---|---|---|
| U1A–C, U2, U3 | Signal path | Low offset **and** low bias current (R201 = 330 kΩ) | OPA2333 class |
| U4, U5 | RLD | Unity-gain stable | OPA2333 class |
| U6 | VREF buffer | Unity-gain stable | OPA2333 class |
| U7, U8 | Lead-off | **Rail-to-rail input** | OPA2333 class |

Ten op-amps in total. No footprints are assigned yet.

---

**Previous:** [06 — Simulation Results](06_Simulation_Results.md) · **Next:** [08 — Engineering Decision](08_Engineering_Decision.md)
