# PDG836 research checkpoint — 2026-12-10

## Status and scope
Continuation of the 2026-12-08 checkpoint; separate from InverseAntenna. C19 is the provisional 394-copper-pixel, 22 x 38 DGS design (patch 8.675 x 9.850 mm). Original primary bands B1 3.3–3.7 and B2 5.4–6.0 GHz; B3 7.0–8.0 GHz is now a mandatory engineering target for the three-band extension. B3 is above sub-6 GHz. Optional B4 near 9.4–9.9 GHz. No fabricated measurements, final convergence, physical matching, or standardized allocation claims.

## Experiment history (previous checkpoint results, not all re-audited in this update)
- D3 Local20: targeted local changes, followed by current-guided D4C. D4C C19 bare weighted coverage 93.6582%; D5A feed study retained the C19 reference. 
- D5B.3: original ideal four-element matching circuit cross-checked in CST circuit simulation; worst B1/B2/B3 -11.6847/-10.7395/-10.7268 dB. D5B.4 practical-component screening was provisional, not physical validation.
- E1 M0–M4: original material model passed four adaptive frequencies at M4; later substrate loss issue invalidates treating that as final corrected-material convergence.
- MAT1: activate RO4003C_modified dielectric loss tangent 0.0027 at 10 GHz, epsilon_r 3.55. Bare coverage 93.31%, far-field normalization 58.76%.
- FF1: increase nominal boundary padding to 24.98 mm (3 GHz reference, quarter wavelength), retain Zmin open and other five open/add space. Bare coverage 93.92%; far-field normalization 66.16%; maximum absolute power residual 3.97% of input.
- FF3: explicitly PML (low reflection), same intended geometry/material/monitor set. Bare coverage 83.40% and aggregate matched bandwidth 2.8493 GHz (previous analysis); not fully converged.

## FF3 primary evidence, rechecked 2026-12-10
Touchstone: 1010 unique points, 3–12 GHz, S RI, 50 ohm. Three duplicate re-uploads byte-identical. Full directivity export: 65160 samples, spherical mean linear D = 1.013561899. Complex far-field source: 65341 rows including duplicate phi=360; peak-phasor free-space convention, integrated radiation 0.390085053 W vs embedded 0.3848656 W, ratio 1.01356175; +0.058502 dB. Rounded directivity peak 2.655 dBi; multiple angular samples may tie after export rounding. This is a consistency check, not independent EM validation.
Ten common power monitor frequencies: mean radiation efficiency 94.51834%, mean total efficiency 87.89934%; max absolute residual 0.59364049% of input (3.7 GHz). See power CSV. Negative residuals retained. All values simulated bare antenna.
Solver log: 10 warnings, including two maximum-pass terminations, four low-memory events, port nodes, conductor intersections modeled as infinitely thin PEC wires, allocator and decoupling plane. Broadband sweep convergence satisfied, but adaptive mesh is not fully converged. Prior audited final Delta S at 3.5/3.6/5.4/5.7 GHz: 0.00183285/0.00139094/0.00071144/0.00114464; threshold 0.00125 for two consecutive passes. 651702 cells and 4301529 DOF (prior audit); low memory as little as 1.21 GB reported. Do not increase mesh passes blindly.

## D6 preliminary matching (recalculated with FF3 complex impedance)
50 ohm source -> shunt L1 -> series C1 -> shunt L2 -> series L3 -> antenna.
L1 2.243666 nH; C1 0.756168 pF; L2 2.659573 nH; L3 0.370303 nH.
Using piecewise linear complex S11 interpolation on original samples plus a 0.25 MHz grid and exact band edges, rechecked worst B1/B2/B3 -11.529347/-11.529360/-11.529370 dB, all pass in ideal circuit prediction. Bare worst -7.505928/-7.845038/-9.303588 dB. Previous refined circuit -9.175962/-11.124880/-9.631598 dB. Not a CST circuit rerun, practical implementation, or new full-wave result. Values must be retuned after geometry/mesh validation.

## G1 — read-only topology audit
Archived C19 matrix verified: 22 x 38, 394 ones, 97 checkerboard 2x2 diagonal-only contacts, 78 four-neighbour and 10 eight-neighbour components. Replayed the archived D1 pixel creation names and final D4C add/delete operations; all 394 names exactly match the matrix. Archived CAD pitch 18.8/38 mm by 11.1/22 mm; grid spans x=-9.4..9.4 and y=-1.1..10 mm, top row at y=10. This is a matrix and archived history audit, NOT verification of current FF3 CAD geometry, actual solver-highlighted edges, or connectivity through unpixelated metal. Isolated islands may be intentional. No geometry edited.
Next: preserve FF3; inspect clickable PEC-wire warning and actual ground plane, compare highlighted edges to candidate grid junctions. If confirmed, test finite bridge/gap alternatives in separate copies only, with manufacturing dimensions justified and identical PML/material/feed settings. No global BPSO restart. Select a manufacturable candidate, demonstrate convergence/independent solver consistency, retune D6, verify ideal CST circuit, then practical matching and full-band radiation/tolerance characterization. Compare conventional full ground under same settings.
Proposed gates (not standards): three mandatory bands S11 <= -10 dB; nominal ideal margin >=1 dB if feasible; power residual <1% input; absolute far-field consistency error <0.1 dB; two successive adaptive Delta S <=0.00125 at each of four frequencies; inspect conductor/port warnings and physical realization.

## Source identifiers
FF3_Antenna.s1p SHA256 266900001e05fb6410b18a516c9b8839c7f1ba91508ec12a78b410f374c18464
FF3_3p5GHz_Directivity_1deg.txt SHA256 8b0e352232698f9396c943e7a10fdced67f48bd5f76c776c9f0340e6404b0140
FF3_3p5GHz_Farfield.ffsv.ffs SHA256 ecda9699e7370306f87928f18fc4b68a4f7a4a212e06b1adc8fd8780728e1fd4
Raw archive synchronization is separate from this text commit. Do not infer binary artifacts are already pushed. Original CST projects and licensed software remain local; no credentials or license data should be published.
