# Artifact inventory and provenance

- Original six main Python sources are exact byte-matched Git blobs (pdg836.py, pdg836_v21.py, BW_Opt/phase_c1.py, phase_c2.py, phase_d1.py, phase_d1b_audit.py). Preserve them; historical D1 legacy mesh controls did not refine the native mesh.
- BW_Opt/initial_pixel_matrix.csv and reference_s11.csv are exact point-optimization inputs. The reference S11 CSV is the original best point-frequency result. Matrices in results/phase_b, phase_c1 and phase_c2 are identical.
- results/validation contains six distinct raw current-run S11 CSV + metrics pairs: M1, M2, M3, accuracy60, normalized50 and adaptive. The duplicate M1 upload is excluded.
- Original four result ZIPs (point, B, C1, C2) are available in the local research package. Original archive SHA-256:
  - PDG836_Final_Results.zip: 10e1c91bc5d0b1efd56cfa845c4d00a5ffdfc3ede9555309fe4638a6905d9a13
  - PDG836_PhaseB_Final_Results.zip: 0891b23b9cfd527da57a7e07e3687fa459d74cdedf5fc63394fecec2a7bea0b7
  - PDG836_PhaseC1_Final_Results.zip: 601b80e96096ab70288012c1ac025be193397aeb90d88aa4054dd36f5c40d69c
  - PDG836_PhaseC2_Final_Results.zip: 2412c3905639dd39b6123b5849bbf90b3de112c8699e7e5899b1512bd786957b
- Original bandwidth engine SHA-256: 7b46fcd59130e48463d440f797e27eee8652dde3badc7d3d6e5da87adb0b4165. Restore exact BW_Opt/bandwidth_optimizer.py and reference_best.json from PDG836_BW_Setup.zip if missing. The original ZIP is not a substitute for the local native CST template and sidecar.
- Native models, individual solver caches, phase A native checkpoint, complete run directories, actual M2/M3 mesh counts, adaptive convergence logs and fabricated measurement data were not supplied. Keep native models on local workstation; recover missing files from there.
- Public-safe package excludes licensed CST binaries, credentials, machine-specific license/hostname details and duplicate unrelated files. Raw ZIPs/terminal logs containing local identifiers should remain private. Any redacted logs must be labeled as redacted; numerical data unchanged.
