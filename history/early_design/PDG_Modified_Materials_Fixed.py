r"""Modified PDG antenna for CST Studio Suite 2025.
Run from the PDG_Research folder:
    .\.venv\Scripts\python.exe PDG_Modified_Materials_Fixed.py --stage 1
Stages: 1 full ground, 2 shorted, 3 expanded slot, 4 seeded/CSV pixel matrix.
Geometry and port only; no simulation or optimization is started.
"""
import argparse
import csv
import json
import math
import random
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
# Paper Table 1: x is L, y is W, z is thickness. Board/ground centered.
L, W, LP, WP, LG, WG = 24.8, 26.0, 8.95, 9.85, 18.8, 20.0
L1, L2, L3, L4, L5 = 2.5, 5.5, 16.0, 8.0, 8.9
H, ER = 0.508, 3.55
# Reconstruction assumptions (not specified exactly by authors):
T = 0.035                 # copper thickness, mm
TAND = 0.0027             # RO4003C typical at 10 GHz; constant-loss approximation
FX = 0.6                  # common x-center of patch/feed/via, estimated from Fig.2
FY = -WG/2 + L2           # L2 interpreted from lower ground edge (Fig.2 drawing ambiguity)
VY = FY + L1              # center-to-center separation interpretation
PY0 = FY - 1.3            # feed-center to patch lower edge estimated from drawing
PROBE_R = 0.35
VIA_R = 0.35
PTFE_ER = 2.1
PTFE_TAND = 0.0002        # nominal solid PTFE; actual cable grade unknown
LOSS_REF_GHZ = 10.0
COPPER_SIGMA = 5.8e7
COAX_B = PROBE_R * math.exp(50 * math.sqrt(PTFE_ER) / 60)
COAX_R = 1.4              # outer shield radius
COAX_Z = -8.0              # longer uniform coax launch; reconstruction assumption
FMIN, FMAX = 3.0, 12.0   # common four-stage comparison sweep
GX0, GX1 = -LG/2, LG/2
GY0, GY1 = -WG/2, WG/2
# Expanded design area: full upper ground, preserving the lower 8.9 mm.
SX0, SX1 = GX0, GX1
SY0, SY1 = GY0 + L5, GY1
ROWS, COLS = 22, 38
DX, DY = (SX1-SX0)/COLS, (SY1-SY0)/ROWS


def make_matrix(seed, path=None):
    """Row 1 is +Y edge; column 1 is -X edge. 1=copper, 0=empty."""
    if path is not None:
        with Path(path).open(newline='', encoding='utf-8-sig') as f:
            matrix = [[int(x.strip()) for x in row] for row in csv.reader(f)]
        if len(matrix) != ROWS or any(len(row) != COLS for row in matrix):
            raise ValueError(f'Matrix must have {ROWS} rows and {COLS} columns.')
        if any(b not in (0, 1) for row in matrix for b in row):
            raise ValueError('Matrix must contain only 0 and 1.')
        return matrix
    # Reproducible 50% metal starting pattern; not a VBPSO solution.
    indices = set(random.Random(seed).sample(range(ROWS*COLS), ROWS*COLS//2))
    return [[int(r*COLS+c in indices) for c in range(COLS)] for r in range(ROWS)]


def n(v):
    return f'{v:.8f}'.rstrip('0').rstrip('.') or '0'

def brick(comp, name, mat, x0,x1,y0,y1,z0,z1):
    return f'''With Brick
.Reset
.Name "{name}"
.Component "{comp}"
.Material "{mat}"
.Xrange "{n(x0)}", "{n(x1)}"
.Yrange "{n(y0)}", "{n(y1)}"
.Zrange "{n(z0)}", "{n(z1)}"
.Create
End With'''

def cyl(comp,name,mat,x,y,outer,inner,z0,z1):
    return f'''With Cylinder
.Reset
.Name "{name}"
.Component "{comp}"
.Material "{mat}"
.Axis "z"
.Xcenter "{n(x)}"
.Ycenter "{n(y)}"
.OuterRadius "{n(outer)}"
.InnerRadius "{n(inner)}"
.Zrange "{n(z0)}", "{n(z1)}"
.Segments "0"
.Create
End With'''

def material(name, er, tan):
    # Explicit high-frequency material definition; dielectric loss via tan delta.
    return f'''With Material
.Reset
.Name "{name}"
.Folder ""
.FrqType "all"
.Type "Normal"
.MaterialUnit "Frequency", "GHz"
.MaterialUnit "Geometry", "mm"
.Epsilon "{er}"
.Mue "1"
.Sigma "0"
.TanD "{tan}"
.TanDFreq "{LOSS_REF_GHZ}"
.TanDGiven "True"
.TanDModel "ConstTanD"
.SigmaM "0"
.TanDM "0"
.TanDMGiven "False"
.Create
End With'''

def history(stage, metal, matrix, fmin, fmax):
    blocks = [('Units', '''With Units
.Geometry "mm"
.Frequency "GHz"
.Time "ns"
End With'''), ('Substrate material', material('RO4003C_modified',ER,TAND)),
              ('Coax dielectric material', material('PTFE_reconstruction',PTFE_ER,PTFE_TAND))]
    if metal != 'PEC':
        blocks.append(('Copper material', f'''With Material
.Reset
.Name "Copper_reconstruction"
.Folder ""
.FrqType "all"
.Type "Lossy metal"
.Sigma "{COPPER_SIGMA:.8g}"
.Mue "1"
.Create
End With'''))
    blocks.extend([
        ('Substrate',brick('Antenna','Substrate','RO4003C_modified',-L/2,L/2,-W/2,W/2,0,H)),
        ('Ground',brick('Antenna','Ground',metal,GX0,GX1,GY0,GY1,-T,0)),
        ('Rectangular patch',brick('Antenna','Patch',metal,FX-LP/2,FX+LP/2,PY0,PY0+WP,H,H+T)),
        ('Ground clearance',cyl('Cutters','Clearance','Vacuum',FX,FY,COAX_B,0,-T-0.001,0)+'\nSolid.Subtract "Antenna:Ground", "Cutters:Clearance"'),
        ('Substrate feed hole',cyl('Cutters','ProbeHole','Vacuum',FX,FY,PROBE_R,0,0,H)+'\nSolid.Subtract "Antenna:Substrate", "Cutters:ProbeHole"'),
        ('Coax outer shield',cyl('Coax','Outer',metal,FX,FY,COAX_R,COAX_B,COAX_Z,-T)),
        ('Coax dielectric',cyl('Coax','Dielectric','PTFE_reconstruction',FX,FY,COAX_B,PROBE_R,COAX_Z,0)),
        ('Coax center conductor',cyl('Coax','Inner',metal,FX,FY,PROBE_R,0,COAX_Z,H)),
    ])
    if stage>=2:
        blocks.extend([
            ('Via hole',cyl('Cutters','ViaHole','Vacuum',FX,VY,VIA_R,0,0,H)+'\nSolid.Subtract "Antenna:Substrate", "Cutters:ViaHole"'),
            ('Shorting via',cyl('Antenna','ShortingVia',metal,FX,VY,VIA_R,0,0,H)),
        ])
    if stage>=3:
        blocks.append(('Open-ended rectangular DGS',brick('Cutters','DGS','Vacuum',SX0-0.001,SX1+0.001,SY0,SY1+0.001,-T-0.001,0.001)+'\nSolid.Subtract "Antenna:Ground", "Cutters:DGS"'))
    if stage==4:
        # Each 1-cell is independently named for subsequent automation.
        for r,row in enumerate(matrix):
            for c,b in enumerate(row):
                if b:
                    x0 = SX0+c*DX
                    x1 = SX0+(c+1)*DX
                    y1 = SY1-r*DY
                    y0 = SY1-(r+1)*DY
                    blocks.append((f'Pixel R{r+1:02d} C{c+1:02d}',brick('Pixels',f'PX_R{r+1:02d}_C{c+1:02d}',metal,x0,x1,y0,y1,-T,0)))
    blocks.append(('Initial frequency sweep',f'Solver.FrequencyRange "{fmin}", "{fmax}"'))
    blocks.append(('Open boundaries with coax launch at Zmin','''With Boundary
.Xmin "expanded open"
.Xmax "expanded open"
.Ymin "expanded open"
.Ymax "expanded open"
.Zmin "open"
.Zmax "expanded open"
End With
With Background
.ZminSpace "0"
End With'''))
    blocks.append(('Boundary waveguide port 1',f'''With Port
.Reset
.PortNumber "1"
.NumberOfModes "1"
.Coordinates "Free"
.Orientation "zmin"
.PortOnBound "True"
.Xrange "{n(FX-COAX_R)}", "{n(FX+COAX_R)}"
.Yrange "{n(FY-COAX_R)}", "{n(FY+COAX_R)}"
.Zrange "{n(COAX_Z)}", "{n(COAX_Z)}"
.XrangeAdd "0", "0"
.YrangeAdd "0", "0"
.ZrangeAdd "0", "0"
.ReferencePlaneDistance "0"
.Create
End With'''))
    return blocks

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=int, choices=[1,2,3,4], default=1)
    parser.add_argument('--seed', type=int, default=42, help='Seed for initial 50 percent random mosaic')
    parser.add_argument('--matrix', type=Path, help='Optional 22-row by 38-column binary CSV for Stage 4')
    parser.add_argument('--fmin', type=float, default=FMIN)
    parser.add_argument('--fmax', type=float, default=FMAX)
    parser.add_argument('--dry-run', action='store_true', help='Generate settings and history, do not open CST')
    args = parser.parse_args()
    if not (math.isfinite(args.fmin) and math.isfinite(args.fmax) and 0 < args.fmin < args.fmax):
        parser.error('Require finite 0 < fmin < fmax.')
    if args.matrix is not None and args.stage != 4:
        parser.error('--matrix applies to stage 4 only.')
    matrix = make_matrix(args.seed, args.matrix) if args.stage == 4 else None
    assert ROWS*COLS == 836
    assert abs(COLS*DX-18.8)<1e-9 and abs(ROWS*DY-11.1)<1e-9
    assert COAX_R>COAX_B>PROBE_R
    assert FY+COAX_R<SY0 and VY+VIA_R<SY0
    assert math.hypot(0,VY-FY)>COAX_B+VIA_R
    assert PY0 < FY-PROBE_R and VY+VIA_R < PY0+WP
    metal = 'Copper_reconstruction'
    folder = ROOT/'modified_pdg_materials_fixed'/f'stage{args.stage}_{datetime.now().strftime("%Y%m%d_%H%M%S_%f")}'
    folder.mkdir(parents=True)
    project_path = folder/f'PDG_Modified_Stage{args.stage}.cst'
    blocks = history(args.stage, metal, matrix, args.fmin, args.fmax)
    (folder/'CST_history.txt').write_text('\n\n'.join(f"' {title}\n{code}" for title,code in blocks), encoding='utf-8')
    if matrix is not None:
        with (folder/'pixel_matrix.csv').open('w', newline='') as f:
            csv.writer(f).writerows(matrix)
    settings = dict(stage=args.stage, design='Modified PDG, not exact paper reproduction', reference_doi='10.1038/s41598-022-15604-w',
                    board_mm=[L,W,H], patch_mm=[LP,WP], ground_mm=[LG,WG],
                    substrate='RO4003C_modified', er=ER, tand_assumed=TAND, copper_thickness_mm=T,
                    material_types={"RO4003C_modified":"Normal", "PTFE_reconstruction":"Normal", "Copper_reconstruction":"Lossy metal"},
                    dielectric_conductivity_S_per_m=0, dielectric_loss_reference_GHz=LOSS_REF_GHZ,
                    ptfe_er=PTFE_ER, ptfe_tand_assumed=PTFE_TAND, copper_conductivity_S_per_m=COPPER_SIGMA,
                    dgs_bounds_mm=[SX0,SX1,SY0,SY1], pixel_rows=ROWS, pixel_columns=COLS,
                    pixel_size_mm=[DX,DY], pixel_order='rows top (+Y) to bottom; columns -X to +X',
                    matrix_source=(str(args.matrix) if args.matrix else f'random seed {args.seed}, 50 percent metal') if matrix is not None else None,
                    metal_cells=sum(map(sum,matrix)) if matrix is not None else None,
                    feed_xy_mm=[FX,FY], via_xy_mm=[FX,VY] if args.stage>=2 else None,
                    patch_ymin_mm=PY0, coax_inner_radius_mm=PROBE_R, coax_dielectric_radius_mm=COAX_B,
                    coax_outer_radius_mm=COAX_R, coax_z_mm=COAX_Z,
                    frequency_range_GHz=[args.fmin,args.fmax], port_on_boundary=True, port_orientation='zmin',
                    port_reference_distance_mm=0, port_aperture_mm=[FX-COAX_R,FX+COAX_R,FY-COAX_R,FY+COAX_R,COAX_Z],
                    assumptions='Feed/via XY and coax dimensions retained from previous reconstruction. RO4003C loss tangent nominal at 10 GHz; PTFE loss tangent assumed; both constant-tanD approximations. Material settings require manual CST readback. New rectangular grid fills full upper ground. No solver validation.')
    (folder/'settings.json').write_text(json.dumps(settings,indent=2),encoding='utf-8')
    print(f'Stage {args.stage}: {len(blocks)} history operations', flush=True)
    print(f'RO4003C: h={H} mm; er={ER}; copper={T} mm',flush=True)
    if matrix is not None:
        print(f'{ROWS} x {COLS} = {ROWS*COLS} cells; {sum(map(sum,matrix))} metal',flush=True)
    print(f'Output: {folder}',flush=True)
    if args.dry_run:
        print('DRY RUN ONLY: no CST project or EM results created.')
        return
    import cst.interface
    de = cst.interface.DesignEnvironment()
    project = de.new_mws()
    for title,code in blocks:
        print(f'Creating: {title}', flush=True)
        try:
            project.model3d.add_to_history(title,code)
        except Exception:
            print(f'FAILED at {title}. Check CST Messages and CST_history.txt.',flush=True)
            raise
    project.save(str(project_path))
    print(f'SUCCESS: geometry saved: {project_path}',flush=True)
    print('Waveguide port and boundaries configured. No EM simulation has been run.',flush=True)
    print('VERIFY in CST Materials: both dielectrics Normal, copper Lossy metal, epsilon and loss settings as in settings.json.',flush=True)
    print('Open saved project if needed; inspect mesh and run Time Domain Solver.',flush=True)

if __name__ == '__main__':
    main()
