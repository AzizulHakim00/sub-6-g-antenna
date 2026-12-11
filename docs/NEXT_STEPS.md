# Current continuation guide — 2026-12-11

**Do not start a new CST run now.** The old D1B.2 instructions below are retained for provenance, not execution. Read [canonical handover](HANDOVER_2026-12-11.md), [local workspace](LOCAL_WORKSPACE.md), [run register](../results/2026-12-11/run_register.csv), [54 candidate metrics](../results/2026-12-11/candidate_metrics_D3_D4C_D5A_E1.csv), [backup receipt](CONTINUITY_BACKUP.md) and [manuscript index](../manuscript/README.md).

Current goal: 3.3–3.7 and 5.4–6.0 GHz throughout <= -10 dB. No B3 constraint. First compare existing raw S11 and corresponding settings, preserving source files. If none meets both bands with reliable corrected settings, document the gap and assess the existing matching network separately; do not restart global optimization. FF3 is provisional (partial convergence, bare failure); D6 is ideal prediction. Final comprehensive run only after final configuration is chosen and verified. See handover for acceptance gates and exact status.

Historical note: the 54 rows extracted from D3, D4C, D5A and E1 raw archived metrics on December 11 are all bare non-passes for the reconfirmed full two-band spec under their own respective configurations. Values are rounded to six decimals; weighted coverage recomputed from archived percentages. They do not constitute a new solve or identical-setting comparison.

---

## Historical D1B.2 continuation (superseded)
# Continuation guide — resume at D1B.2

**Do not rerun the original 1300-position optimizer or failed D1 automated sweep.** The current task is read-only adaptive convergence evidence collection.

## Immediate commands (existing Windows workspace)
Save and close the adaptive rerun CST project after collecting screenshots of 1D Results > Adaptive Meshing, convergence/Delta S and mesh-cell history if present, solver completion messages, final mesh count, Adaptive Properties, port reference impedance and energy decay. Preserve the native project plus sidecar.

```powershell
cd E:\PDG_Research
& .\.venv\Scripts\Activate.ps1
$model = Get-ChildItem "E:\PDG_Research\D1B_Adaptive_Rerun" -Filter "*.cst" -File | Select-Object -First 1
if (-not $model) { throw "Saved adaptive project not found" }
python .\BW_Opt\phase_d1b_audit.py --project "$($model.FullName)"
explorer E:\PDG_Research\BW_Opt\runs
```

Upload the generated d1b_audit_*.zip for review. Script enumerates result paths and run IDs, with explicit unavailable entries; run IDs are not presumed mesh-pass IDs. Audit source is verified byte-identical to original but actual CST compatibility is not tested in this repository. If API cannot enumerate adaptive histories, export each pass/Delta S manually in CST and record mapping.

## Gates
1. Verify actual solver termination, requested −60 dB decay, fixed 50 Ω, port mode/impedance, actual mesh counts for all adaptive passes. Capture M2/M3 counts from preserved projects if possible.
2. Compare mapped successive complex S11 curves on common frequency grid. Proposed gates: worst-band delta ≤0.1 dB, pointwise dB delta ≤0.2 dB and relevant crossing delta ≤2 MHz across two successive fine refinements; compare complex reflection as well, as dB near deep nulls can amplify small differences. These are study-specific engineering criteria, not journal standards. Native sampling should be ≤2 MHz for a tighter crossing study; do not mistake interpolation for independent frequency resolution.
3. If convergence incomplete or error recurs, diagnose feed/via and port mesh, solver logs and RAM/commit; test port-modes only on a copy. Use adaptive refinement from a documented smaller starting mesh if resources limit, keeping controlled comparisons. Avoid changing geometry and numerical controls together.
4. D1C: independent CST frequency-domain solver, same geometry and 50 Ω reference, independently converged mesh, target-band response. Compare methods; if agreement fails, investigate before optimization.
5. D2: local topology/geometry improvement using verified numerical settings. Start with existing 394-pixel topology; treat lower internal mismatch (~69.6 MHz) and upper edge gap (~108.5 MHz) as latest adaptive-export observations, not validated final physical band edges. Target nominal worst-band ≤−11 dB if achievable with manufacturable constraints, final required ≤−10 dB everywhere. Examine finite bridges/gaps and controlled island removal, quantify effects; no blind pixel deletion.
6. D3/D4: radiation efficiency, total efficiency, gain/realized gain, directivity, co/cross polarization, 2D and 3D patterns, input impedance/VSWR at verified 50 Ω, surface currents at edges/resonances/worst frequencies. Mesh and dense frequency checks on final selected candidate.
7. E: matched-budget comparison random search, GA, S-shaped BPSO, V-shaped BPSO, greedy and proposed hybrid; independent seeds; ablations of objective/geometry/local search/robustness; pixel resolution study as resources permit. Report failures and solver calls.
8. F: manufacturer tolerance specifications, robustness/yield, prototype fabrication, calibrated VNA, radiation measurement. Q1/Q2 submission only when supported by literature, experiments and fair comparisons.

## Reproduce historical commands (only in original workspace, not needed now)
```powershell
python .\pdg836_v21.py full --confirm-template --mesh-validated --pilot-out .\runs\pilot_v2 --reject-nonpassive
python .\BW_Opt\bandwidth_optimizer.py sweep --confirm-template --geometry-checked --reject-nonpassive
python .\BW_Opt\bandwidth_optimizer.py pixels --confirm-template --geometry-checked --reject-nonpassive --particles 13 --iterations 100
python .\BW_Opt\phase_c1.py sweep --confirm-template --geometry-checked
python .\BW_Opt\phase_c2.py sweep --confirm-template --geometry-checked
```
Flags are operator confirmations, not proof of mesh/geometry validation. Run selftest and smoke first if recreating; never reuse changed run identities or delete live locks. Existing D1 source is historical and its automated mesh settings did not increase the mesh; use manual verified controls until corrected.
