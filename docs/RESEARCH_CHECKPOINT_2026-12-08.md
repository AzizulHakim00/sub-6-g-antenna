# PDG836 research checkpoint — 2026-12-08

## Scope and status
Original mandatory bands: 3.3–3.7 and 5.4–6.0 GHz, S11 <= -10 dB throughout. New secondary preservation objective: 7.0–8.0 GHz, S11 <= -10 dB. No triple-band success yet. Do not change the primary optimization target or restart the global VBPSO. D3 Local20 is prepared, not executed as of this checkpoint.

## D1 numerical validation
D1C.3 has 324875 tetrahedral cells, all 8 discrete-frequency Delta S checks <=0.005, but strict full-curve and independent solver agreement remain unresolved. D1C.3 worst B1/B2 S11 = -10.148520/-5.687495 dB; coverage 100/76.382466%. G00 is a provisional screening reference.

## D2 geometry screening — all 13 candidates
Source: D2_Geometry_Screening_Results(1).zip; all 69 ZIP entries valid. 13 candidates, zero full mandatory-band successes. B1/B2 metrics from ranked.csv, B3 recomputed from piecewise linear complex S11 with exact 7/8 GHz endpoints; continuous crossing intervals are interpolated, not native measured frequencies. G00 primary seed, G06 secondary, G02 reserve.

|ID|L mm|W mm|B1 worst dB|B2 worst dB|B1 coverage %|B2 coverage %|B3 worst dB|B3 coverage %|B3 matching interval GHz|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
|G00|8.675|9.85|-10.0104|-5.8641|100|77.5387|-11.2611|100|6.972154–8.362571|
|G01|8.875|9.85|-9.2148|-6.3979|48.2748|82.2197|-13.1879|100|6.936074–8.252090|
|G02|8.475|9.85|-10.8361|-5.4154|100|72.1221|-9.0614|96.9229|7.030771–8.462253|
|G03|8.675|10.05|-7.4762|-5.8732|21.1541|77.9616|-11.9329|100|6.961887–8.332326|
|G04|8.675|9.65|-6.7443|-5.8115|89.3881|76.5651|-10.7563|100|6.980747–8.397149|
|G05|8.875|10.05|-7.0009|-6.3849|12.3661|82.5396|-12.6845|100|6.942300–8.220108|
|G06|8.875|9.65|-8.6789|-6.3281|96.3194|81.0755|-12.1735|100|6.947729–8.291146|
|G07|8.475|10.05|-7.9861|-5.3784|30.4849|73.4397|-11.2792|100|6.962578–8.438196|
|G08|8.475|9.65|-5.1994|-5.4207|81.5319|71.9997|-9.4424|98.4987|7.015013–8.501988|
|G09|9.075|9.85|-8.4783|-7.0432|34.0873|84.9404|-12.0012|100|6.900942–8.121380|
|G10|8.275|9.85|-8.2460|-4.9702|95.0191|66.9188|-8.6297|96.2742|7.037258–8.553120|
|G11|8.675|10.25|-5.7598|-5.8304|0|77.8251|-11.8107|100|6.965117–8.311499|
|G12|8.675|9.45|-3.4669|-5.7857|67.4062|75.2166|-9.9906|99.9716|7.000284–8.447657|

## Third-band solver evidence
|Stage|B3 worst dB|Coverage %|Matching interval GHz|
|---|---:|---:|---|
|D1B TD|-10.397640|100|6.991877–8.323967|
|D1C FD|-10.519369|100|6.988932–8.346736|
|D1C.2 FD|-10.405009|100|6.991103–8.384936|
|D1C.3 FD|-10.284010|100|6.993893–8.388222|

B3 has 100% coverage for 9/13 D2 designs. Preserve it as a secondary objective; assess every D3 curve without additional simulation. A dual-band success losing B3 remains a dual-band success, not a triple-band success. Prefer triple-band passing designs when selecting final candidates. Future final validation must include S11 convergence, radiation/gain/efficiency at all claimed bands. 7–8 GHz is above sub-6 GHz. No standard allocation, application suitability or novelty is asserted.

## Source archive SHA-256 (original uploaded bytes)
These are provenance identifiers, not a claim the binary archives are present in GitHub. Raw data is retained separately in a synchronization package.
- PDG836_Final_Results.zip: 10e1c91bc5d0b1efd56cfa845c4d00a5ffdfc3ede9555309fe4638a6905d9a13
- PDG836_PhaseB_Final_Results.zip: 0891b23b9cfd527da57a7e07e3687fa459d74cdedf5fc63394fecec2a7bea0b7
- PDG836_PhaseC1_Final_Results.zip: 601b80e96096ab70288012c1ac025be193397aeb90d88aa4054dd36f5c40d69c
- PDG836_PhaseC2_Final_Results.zip: 2412c3905639dd39b6123b5849bbf90b3de112c8699e7e5899b1512bd786957b
- d1b_audit_20261206_144108_894434.zip: c08cfe39133e97914f784d8fb8ee32b47e52a307af2ac30c80bb8a8dec84b374
- d1b_audit_20261206_151033_506270.zip: 45333a48de9bf098aa9a20d3a3bff39bd1b3b28a5f44ecf36420b4f846728a5b
- d1b_audit_20261206_155327_883753.zip: 60cdcc430074454f4d83fbb763396b7d74e01eab38724f5cc33d67621332679c
- d1b_audit_20261207_150120_063549.zip: 6e839abd51b86afd2cfa4774af28107ddaeaaea07b54b9229969f98d2ddfca13
- D2_Geometry_Screening_Results.zip: b311fa4ee1d68a0d6416648e8e5b3201be39f48df8fefba1eedce268e5a68556
- D2_Geometry_Screening_Results(1).zip: b4b44be7ea2d4f7822764c020ec033ec1ea6f598d8a829865fcf70977ec64950
- PDG836_D2_Compact_Optimization.zip: 187b4d5cc75b538420b7ca51f0ba9a88d24ab735acab142e5091671ccb336a18
- PDG836_D3_Local20_Optimization.zip: f4104e8501a03d9243d148487df3e2ddb39ce955bd4f98b47f4fb58f748669a5

## Next
Run the capped D3 Local20 smoke and search, preserve the 394-pixel seed and the fixed G00 dimensions. Evaluate B3 from exported complex curves. Do not edit the active D3 script or invalidate its run identity after execution starts. If no primary-band success, reassess with targeted surface currents; if success, select promising candidates and validate all claimed bands.
