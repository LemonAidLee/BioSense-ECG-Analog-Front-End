# 08 — Engineering Decision

[← Documentation index](README.md)

---

Each entry gives the decision, the alternative, the reasoning and the evidence.

## 1. Only ×5 before the high-pass

**Decision:** G₁ = 5.008.

**Alternative:** put most of the gain in the in-amp, which would improve CMRR.

**Reasoning:** the ±300 mV offset is amplified by G₁ before anything removes it. G₁ × 0.3 V < 2.3 V gives G₁ < 7.67.

**Evidence:** `S1_inamp_dc`: IA_OUT = 3.994 V at +0.3 V, inside 4.8 V.

---

## 2. 0.1 % resistors in the difference stage

**Decision:** R101–R104 at 0.1 %.

**Alternative:** 1 % parts, since a typical build is much better than worst case.

**Reasoning:** 1 % guarantees only 48 dB, so 100 mV of common mode could appear as 400 µV, or 40 % of a 1 mV ECG.

**Evidence:** `S1_inamp`, `S2_cmrr_mc`.

---

## 3. C401 = 2.2 nF in the RLD

**Decision:** 2.2 nF, phase margin 67°.

**Alternative:** 1 nF gives 7 dB more rejection at 50 Hz, with 51° of margin.

**Reasoning:** the body model is an assumption, so margin is worth more than rejection.

**Evidence:** `S3_rld_loop`.

---

## 4. Equal-component Sallen-Key with gain 1.59

**Decision:** K = 1.590, Q = 0.709.

**Alternative:** unity gain with unequal components.

**Reasoning:** with equal components Q = 1/(3 − K), so Butterworth needs K = 1.586. The extra gain is absorbed by reducing the main stage to ×125.

**Evidence:** `S4_chain_ac`: f_H = 39.8 Hz.

---

## 5. No bias-current compensation resistor

**Decision:** R201 = 330 kΩ with no matching resistor.

**Alternative:** R_comp, or a smaller R201 with a larger C201.

**Reasoning:** at the OPA2333's 200 pA limit the error is 8 mV at G_OUT. This makes **bias current a selection criterion**: the choice fails with a bipolar-input part.

**Evidence:** `S8_LT1013_op` (782 mV) against `S8_LT1013_op_r201_1ohm` (−4 mV).

---

## 6. Rail-to-rail-input lead-off comparators

**Decision:** U7, U8 need rail-to-rail inputs.

**Alternative:** reuse any op-amp in the chain.

**Reasoning:** the high threshold is 4.5 V on a 5 V rail. During development, with an LT6020 as U7, removing RA drove IA_OUT to 4.93 V but LO_HI stayed low.

**Evidence:** `S7_leadoff_RA` shows the working version. The failing LT6020 run was not kept.

---

**Previous:** [07 — Components and BOM](07_Components_and_BOM.md)
