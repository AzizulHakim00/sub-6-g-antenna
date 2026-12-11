# Windows workspace map and recovery

## Existing workstation (historical records, not a live disk scan)
Root: E:\PDG_Research. Python 3.11.9 venv at .venv; CST Studio Suite 2025.1, licensed local installation, VS Code/PowerShell. CST Python link was installed from E:\CSt2025. Do not publish the license, API credentials, machine identifiers, raw private logs or the virtual environment. No MATLAB dependency.

Known local files/directories from user logs and prior records:
- E:\PDG_Research\PDG836_Baseline.cst and its PDG836_Baseline sidecar; PDG836_Template.cst and PDG836_Template sidecar; CST_Test_20261125_150447.cst and matching sidecar.
- E:\PDG_Research\pdg836.py; pdg836_v21.py; PDG_Modified.py; PDG_Paper_Complete.py; PDG_Paper_Reproduction (1).py; test_cst.py.
- baseline_export, modified_pdg, paper_complete, paper_reproduction, runs, selftest_v21, BW_Opt, CST_Test_20261125_150447. Early modified_pdg\stage4_20261125_233223_347475 is an exploratory pixelated DGS stage.
- E:\PDG_Research\runs\pilot\...: model subfolder, best.json, best_pixel_matrix.csv, best_s11.csv, best_s11.png, checkpoint.json, convergence.csv, run_config.json (exact pilot timestamp varies).
- E:\PDG_Research\BW_Opt\bandwidth_optimizer.py; phase_c1.py; phase_c2.py; phase_d1.py; phase_d1b_audit.py; phase_d2.py; phase_d3_local20.py; phase_d4c.py. phase_d5a.py was missing at the D5A inspection checkpoint. Never reconstruct it silently and call it original.
- E:\PDG_Research\D2_Screen_Template\PDG836_BW_Template.cst (D3 template); E:\PDG_Research\BW_Opt\runs\phase_d3_local20 (D3 run folder).
- E:\PDG_Research\BW_Opt\runs\D4C_Results_20261208_224618_82922bfc.zip (earlier D4C archive); latest recorded D4C result archive D4C_Results_20261209_022119_63b7ef64.zip.
- E:\PDG_Research\BW_Opt\runs\phase_d4c\evaluations\C19\model\PDG836_BW_Template.cst — frozen C19 physical reference, retain matching sidecar.
- E:\PDG_Research\D5A_Inspection_20261209_025923 and D5A_Inspection_20261209_025923.zip; inspection referenced D2_Original_Template.cst and C19_Frozen.cst.
- E:\PDG_Research\BW_Opt\E2_FF1_20261210_160421 — archived FF1 project folder reference.
- E:\PDG_Research\BW_Opt\E2_FF3_* — pattern, not exact folder name; inspect actual timestamp and native file before using.
- E:\PDG_Research\BW_Opt\E2_Radiation\FF3 — FF3 numerical exports; FF3_Antenna.s1p, FF3_3p5GHz_Directivity_1deg.txt, FF3_3p5GHz_Farfield.ffsv.ffs, FF3_Power_*.txt, FF3_Loss_*.txt.
- E:\PDG_Research\PDG836_Final_Results.zip, PDG836_PhaseB_Final_Results.zip, PDG836_PhaseC1_Final_Results.zip known from prior listing. Phase C2 archive PDG836_PhaseC2_Final_Results.zip is recorded, verify location. Other original ZIP names and hashes in ARTIFACTS.md and dated checkpoints.

Exact paths not supplied: several D1/D2/D5B, M0–M4, MAT1, D6 native project folders; manuscript PDF download path. Do not fabricate them. The attached portable backup is not a complete copy of the Windows root.

## Safe local inventory (no simulation)
Clone the GitHub repository outside the active model folder, or use the existing GitSync checkout. Do not git pull into the active CST run directory.
```powershell
Set-Location E:\PDG_Research
git clone https://github.com/AzizulHakim00/sub-6-g-antenna.git PDG836_GitSync
Set-Location .\PDG836_GitSync
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\inventory_workspace.ps1 -Root E:\PDG_Research
```

If PDG836_GitSync already exists, use it and check git status before git pull --ff-only. The inventory defaults to a CSV in Documents; optional -IncludeHash computes SHA256 for each listed file. Review inventory privately before publishing; it may contain private filenames. It does not launch CST or change the project. Keep native CST project plus matching sidecar folder together. Copy while CST is closed and do not move or rename original active runs.

Historical run commands (documentation only; DO NOT rerun now):
```powershell
Set-Location E:\PDG_Research
.\.venv\Scripts\Activate.ps1
python .\BW_Opt\phase_d3_local20.py plan
# Earlier workflow: smoke then run, only on verified template. Do not execute now.
# D4C previously: python .\BW_Opt\phase_d4c.py run --project "$($model.FullName)" --confirm-template --geometry-checked
# D4C collect: python .\BW_Opt\phase_d4c.py collect
```

Never resume without checking the original run_config.json, checkpoint.json, template SHA and seed. Check script --help before executing. Missing files should be restored from the original archive, not guessed. Git contains portable sources/summary, not licensed CST software.

## Recommended future paper folder (not created on your PC)
E:\PDG_Research\PAPER_FINAL\
  01_Algorithm\ original point and broadband optimization exports, scripts and convergence
  02_Antenna_Optimization\ representative matrices, A/B/C2/D4C result archives
  03_Numerical_Validation\ historical mesh, material, boundary and power checks
  04_Final_Antenna_Results\ one verified final model, complete S11, impedance, VSWR, E/H field, surface current, radiation, gain and efficiency
  05_Manuscript\ PDF, editable Word export and figure sources
  06_Archive\ raw ZIPs and private logs
This is a suggested copy-only layout, not a claim the folders exist or that final validation is done.

## Backup across accounts / PCs
Keep a separate private drive or external disk backup of the complete E:\PDG_Research tree, including all native models and sidecars, checkpoints and source exports. Use SHA256 receipts. Do not blindly commit native projects, logs or secrets to the public repo. Keep the manuscript Google Doc with the same Google account or download a Word/PDF copy before switching ChatGPT accounts; switching ChatGPT does not transfer Google Drive permissions. The portable evidence ZIP distributed in this conversation contains available files only. Preserve and verify it locally, then optionally upload to a PRIVATE backup store. Repo navigation and handover are account-independent.
