# PDG836 — Sub-6 GHz pixelated defected-ground antenna research
## Latest checkpoint — December 10, 2026

**FF3 is the provisional reference, not a validated final antenna.** Explicit low-reflection PML yields 1.356% far-field power discrepancy (0.059 dB) at 3.5 GHz and <0.594% maximum power residual across ten monitors. Bare three-band coverage 83.40%; preliminary ideal matching predicts 100% coverage with worst S11 -11.529 dB; physical matching and two adaptive frequencies remain unresolved. B3 (7–8 GHz) is above sub-6 GHz and is a later engineering target.

- [Current checkpoint and next steps](docs/RESEARCH_CHECKPOINT_2026-12-10.md)
- [FF3 power audit](results/2026-12-10/FF3_power_audit.csv)
- [G1 C19 matrix](results/2026-12-10/G1/C19_pixel_matrix.csv)
- [G1 potential corner contacts](results/2026-12-10/G1/corner_candidates.csv)

Next: inspect actual CST PEC-wire warning locations; do not modify or rerun FF3 yet. Raw evidence archives require separate synchronization. The original description below is retained as historical context.

---

Research archive for a compact single-port dual-band antenna, inspired by [Ullah et al., Scientific Reports (2022)](https://doi.org/10.1038/s41598-022-15604-w). This is a modified design, not an exact reproduction.

**Historical status (prior to December 10 checkpoint):** preliminary impedance optimization completed; adaptive mesh convergence audit pending. No fabricated or measured performance is claimed.

## Targets and results

- Target bands: 3.3–3.7 and 5.4–6.0 GHz, with S11 ≤ −10 dB throughout both.
- Ground representation: 22 × 38 = 836 binary pixels; best broadband designs have 394 copper pixels.
- CST Studio Suite 2025.1 + Python 3.11, Windows, time-domain FIT solver.
- Original point-frequency VBPSO: −15.413 dB at 3.5 GHz and −16.239 dB at 5.8 GHz; point target passed, broadband target not achieved.
- Best nominal Phase C2: worst S11 −10.167 / −9.837 dB; 100% / 99.238% target coverage; both-band gate failed.
- Latest adaptive current-run export: −9.839 / −6.561 dB; 82.591% / 81.919% coverage; both-band gate failed. Three adaptive pass curves visible, termination/convergence evidence still pending.

## Start here

- [Research history and methodology](docs/RESEARCH_HISTORY.md)
- [Experiment ledger](results/experiment_ledger.csv)
- [Failure register](docs/FAILURES.md)
- [Continuation instructions](docs/NEXT_STEPS.md)
- [Literature review register](docs/LITERATURE.md)
- [Source and evidence inventory](docs/ARTIFACTS.md)

Do not select the coarse-mesh optimum as a validated antenna. Preserve negative results; do not restart optimization before establishing reliable mesh/port/solver behavior. The original CST projects and licensed software remain local. No credentials or machine-specific license information should be published.

The intended application is sub-6 GHz 5G/WLAN-oriented research, not a claim of complete standardized NR band coverage. Journal submission readiness: pending numerical and experimental validation.
