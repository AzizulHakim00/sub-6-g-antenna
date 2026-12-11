# PDG836 — Sub-6 GHz pixelated defected-ground antenna research

## Current checkpoint — December 11, 2026

**[START HERE — resume from any account](START_HERE.md)**

Research archive for a modified compact single-port dual-band pixelated defected ground antenna inspired by [Ullah et al., Scientific Reports (2022)](https://doi.org/10.1038/s41598-022-15604-w). This project is separate from InverseAntenna/FuzzySpec.

| Requirement | Current status |
|---|---|
| B1: 3.3–3.7 GHz (400 MHz) | FF3 bare coverage 35.92%; worst S11 −7.506 dB |
| B2: 5.4–6.0 GHz (600 MHz) | FF3 bare coverage 90.63%; worst S11 −7.845 dB |
| Both bands ≤ −10 dB | Bare FF3 fails; D6 ideal circuit predicts full coverage, worst −11.529 dB |
| 7–8 GHz | Incidental resonance; removed from current optimization target |
| Electromagnetic verification | FF3 far-field consistency 0.059 dB at 3.5 GHz; max power residual 0.594%; adaptive convergence incomplete |
| Manuscript | IEEE Access-style draft, two columns, 9 figures and 9 tables; final validation pending |

FF3 is the **provisional numerical reference, not a validated final antenna**. The original point VBPSO targeted 3.5/5.8 GHz and achieved −15.413/−16.239 dB under historical settings. C2 achieved 99.54% nominal dual-band coverage but not a full pass. C19 is the selected provisional geometry (22×38 binary pixels; 394 copper cells). Later numerical checks showed model sensitivity. Ideal matching is not physical or experimental validation. Do not claim a new swarm algorithm, fabrication, measured performance, full NR-band compliance or combine results from inconsistent models.

## Research recovery and organization

- [Current authoritative research handover](docs/HANDOVER_2026-12-11.md)
- [Windows workstation paths and safe inventory instructions](docs/LOCAL_WORKSPACE.md)
- [Full run register through December 11](results/2026-12-11/run_register.csv)
- [54 candidate-level archived metrics](results/2026-12-11/candidate_metrics_D3_D4C_D5A_E1.csv)
- [Current continuation guide](docs/NEXT_STEPS.md)
- [Portable backup checksum and contents](docs/CONTINUITY_BACKUP.md)
- [Manuscript structure and status](manuscript/README.md)
- [Read-only inventory script](scripts/inventory_workspace.ps1)
- [FF3 gain monitor readings](results/2026-12-11/FF3_gain_monitor_readings.csv)
- [FF3 power audit](results/2026-12-10/FF3_power_audit.csv)
- [C19 actual binary matrix](results/2026-12-10/G1/C19_pixel_matrix.csv)
- [G1 potential corner contacts](results/2026-12-10/G1/corner_candidates.csv)

## Historical evidence

- [Original research history and methodology](docs/RESEARCH_HISTORY.md)
- [Early experiment ledger](results/experiment_ledger.csv)
- [December 8 checkpoint](docs/RESEARCH_CHECKPOINT_2026-12-08.md)
- [December 10 checkpoint](docs/RESEARCH_CHECKPOINT_2026-12-10.md)
- [Failure register](docs/FAILURES.md)
- [Original artifact inventory](docs/ARTIFACTS.md)
- [Literature register](docs/LITERATURE.md)

Earlier checkpoints intentionally retain their original dated objectives and instructions. Their three-band next actions are superseded by the December 11 handover. The only current next action is a read-only existing-candidate selection audit; no new global VBPSO or unbounded solver campaign. Comprehensive final simulation is conditional on selection/verification of one consistent physical configuration.

## Backup boundaries

GitHub contains source code, research records, selected numerical CSVs and recovery instructions. The separately created private evidence ZIP contains available raw archives, radiation exports, manuscript PDF and figures; it has not been uploaded as a GitHub binary. Native CST models/sidecars, licensed software and any earlier missing raw files must be retained on the workstation/private backup. Do not publish private logs, license data or unpublished manuscript without review. The workstation has not been scanned remotely; known paths and unknowns are distinguished in the local workspace map.
