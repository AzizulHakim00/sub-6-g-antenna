# Failure register and lessons

| Stage | Observed failure | Handling / status |
|---|---|---|
| Early reconstruction | Initial material, port/feed and geometry variants; Python/CST setup issues | Historical prototypes only. Modified model was adopted; exact replication not claimed. |
| Point VBPSO | 236 logged failed attempts: 232 nonpassive, 3 DLL import, 1 other | Repeated >+0.2 dB S11 rejected; no fabricated fitness. Full position schedule completed. |
| Phase A | Two repeatedly nonpassive candidates (75 planned, 73 valid) | Rejected; best geometry moved to B. |
| Phase B | 132 logged failed attempts: 126 nonpassive, 3 DLL, 2 startup, 1 interruption | Resume/checkpoint; no artificial fitness. Lower band incomplete. |
| C1 | One resource-guard failure; C disk below 8 GiB | Free storage, identical resume; all 49 valid. Upper target incomplete. |
| C2 | Six resource-guard failures and one keyboard interruption on configuration 3 | C disk ~6–7 GiB, RAM adequate; TEMP/TMP redirection not enough. Freed C to ~19.6 GiB; all 56 valid, zero both-band passes. |
| D1 smoke | DLL antivirus detection, separate DE startup failure, then M1 mesh count unchanged | Do not bypass security software. Later smoke succeeded in solver startup; same 129402 cells caused correct stop. Manual controls required. |
| M2 export | Accidental duplicate M1 CSV/JSON upload | Byte-identical duplicate excluded; later distinct M2 export retained. |
| M1/M2/M3 | Significant S11 variation; both targets fail | Mesh convergence not established; M2/M3 counts missing. |
| D1A | −60 dB and 50-ohm normalization did not fix broadband mismatch | Retain as controlled negative experiments; exact solver termination evidence missing. |
| D1B initial | Error calculating solver matrix; adaptive port meshing failed after two curves | Preserved partial project; suspected RAM constraint, not proven. |
| D1B rerun | Three visible pass curves, but current-run only export and no termination history | Audit pending. Do not equate three passes with convergence. |

Resource policy: keep at least 8 GiB available system/output disk and 2 GiB available RAM for prior automation; prefer ≥20 GiB system disk and monitor committed memory for dense mesh. Do not lower guards to force execution. Restart only from correct checkpoint. Antivirus detection: verify official signed installation and use security/admin guidance; never blindly allow or disable protection. Distinguish planned positions, valid configurations, attempts, unique full-wave simulations and rejected candidates.
