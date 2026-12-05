r"""Ullah et al. (2022), DOI 10.1038/s41598-022-15604-w.
CST 2025 reconstruction with longer coax launch and boundary waveguide port.
No simulation or optimization is started.
Run: .\.venv\Scripts\python.exe PDG_Paper_Complete.py --stage 1
Stages follow Fig.12. Stage 4 uses Fig.9/10's published bit pattern.
Dimensions absent/ambiguous in the publication are explicit assumptions below.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
# Paper Table 1: x is L, y is W, z is thickness. Board/ground centered.
L, W, LP, WP, LG, WG = 24.8, 26.0, 8.95, 9.85, 18.8, 20.0
L1, L2, L3, L4, L5 = 2.5, 5.5, 16.0, 8.0, 8.9
H, ER = 1.52, 3.55
# Reconstruction assumptions (not specified exactly by authors):
T = 0.035                 # copper thickness, mm
TAND = 0.0027             # nominal substrate loss tangent
FX = 0.6                  # common x-center of patch/feed/via, estimated from Fig.2
FY = -WG/2 + L2           # L2 interpreted from lower ground edge (Fig.2 drawing ambiguity)
VY = FY + L1              # center-to-center separation interpretation
PY0 = FY - 1.3            # feed-center to patch lower edge estimated from drawing
PROBE_R = 0.35
VIA_R = 0.35
PTFE_ER = 2.1
COAX_B = PROBE_R * math.exp(50 * math.sqrt(PTFE_ER) / 60)
COAX_R = 1.4              # outer shield radius
COAX_Z = -8.0              # longer uniform coax launch; reconstruction assumption
FMIN, FMAX = 2.0, 7.0     # initial analysis sweep, not an exact reported solver setup
GX0, GX1 = -LG/2, LG/2
GY0, GY1 = -WG/2, WG/2
SX0, SX1 = GX1-L3, GX1
SY0, SY1 = GY0+L5, GY0+L5+L4
PITCH = 0.5
# Figure 9, ordered from bit 1 to 512. Fig.3 numbering starts bottom right,
# rises along each column, then moves one column left.
BITS = ''.join([
'110100100010100111101111000001100000011110001001',
'010100000010100100100001110000111111000010010111',
'110100000010001101001110000010001110001000101011',
'001011111000110110111000100010111000101101101110',
'101000101000010110011110111110010000111001110100',
'110001000010010100011000110011001011010011111001',
'111000001001010111011010111100001000101110010010',
'010100100010001101001010110011101011100000010010',
'011110101100010011010110000011001010001010110110',
'010100010000010000100010111001010110000100110100',
'00100000001010110010001100100100',
])
MATRIX = [[int(BITS[(31-c)*16+(15-r)]) for c in range(32)] for r in range(16)]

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
    return f'''With Material
.Reset
.Name "{name}"
.Type "Normal"
.Epsilon "{er}"
.Mue "1"
.TanD "{tan}"
.Create
End With'''

def history(stage, metal):
    blocks = [('Units', '''With Units
.Geometry "mm"
.Frequency "GHz"
.Time "ns"
End With'''), ('Substrate material', material('RO4003_reconstruction',ER,TAND)),
              ('Coax dielectric material', material('PTFE_reconstruction',PTFE_ER,0.0))]
    if metal != 'PEC':
        blocks.append(('Copper material', '''With Material
.Reset
.Name "Copper_reconstruction"
.Type "Lossy metal"
.Sigma "5.8e7"
.Mue "1"
.Create
End With'''))
    blocks.extend([
        ('Substrate',brick('Antenna','Substrate','RO4003_reconstruction',-L/2,L/2,-W/2,W/2,0,H)),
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
        blocks.append(('Open-ended rectangular DGS',brick('Cutters','DGS','Vacuum',SX0,SX1+0.001,SY0,SY1,-T-0.001,0)+'\nSolid.Subtract "Antenna:Ground", "Cutters:DGS"'))
    if stage==4:
        # Each 1-cell is independently named for subsequent automation.
        for r,row in enumerate(MATRIX):
            for c,b in enumerate(row):
                if b:
                    x0 = SX0+c*PITCH
                    y1 = SY1-r*PITCH
                    blocks.append((f'Pixel R{r+1:02d} C{c+1:02d}',brick('Pixels',f'PX_R{r+1:02d}_C{c+1:02d}',metal,x0,x0+PITCH,y1-PITCH,y1,-T,0)))
    blocks.append(('Initial frequency sweep',f'Solver.FrequencyRange "{FMIN}", "{FMAX}"'))
    blocks.append(('Open boundaries with coax launch at Zmin','''With Boundary
.Xmin "open (add space)"
.Xmax "open (add space)"
.Ymin "open (add space)"
.Ymax "open (add space)"
.Zmin "open"
.Zmax "open (add space)"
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
    # Use the standard Solid mesh-property commands. If rejected by this CST
    # version, fail explicitly; the saved geometry/port project is retained.
    for name in ('Outer','Dielectric','Inner'):
        blocks.append((f'Coax local mesh: {name}',f'Solid.SetMeshStepWidth "Coax:{name}", "0.15", "0.15", "0.25"\nSolid.SetMaterialBasedRefinement "Coax:{name}", "False"'))
    return blocks

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',type=int,choices=[1,2,3,4],default=1)
    parser.add_argument('--pec',action='store_true',help='Use PEC instead of assumed copper for diagnostic tests only')
    parser.add_argument('--try-local-mesh',action='store_true',help='Attempt experimental CST local mesh commands; disabled by default because their compatibility is unverified')
    parser.add_argument('--dry-run',action='store_true',help='Write history and settings without opening CST')
    args=parser.parse_args()
    assert len(BITS)==512 and BITS.count('1')==226
    assert abs(SX1-SX0-16)<1e-9 and abs(SY1-SY0-8)<1e-9
    assert COAX_R>COAX_B>PROBE_R
    assert VY+VIA_R<SY0
    assert math.hypot(0,VY-FY)>COAX_B+VIA_R
    metal='PEC' if args.pec else 'Copper_reconstruction'
    folder=ROOT/'paper_complete'/f'stage{args.stage}_{datetime.now().strftime("%Y%m%d_%H%M%S_%f")}'
    folder.mkdir(parents=True)
    project_path=folder/f'PDG_Paper_Stage{args.stage}.cst'
    blocks=history(args.stage,metal)
    if not args.try_local_mesh:
        blocks=[b for b in blocks if not b[0].startswith("Coax local mesh:")]
    (folder/'CST_history.txt').write_text('\n\n'.join(f"' {title}\n{code}" for title,code in blocks),encoding='utf-8')
    with (folder/'published_matrix.csv').open('w',newline='') as f: csv.writer(f).writerows(MATRIX)
    settings=dict(stage=args.stage,source='https://doi.org/10.1038/s41598-022-15604-w',board=[L,W,H],patch=[LP,WP],ground=[LG,WG],dgs=[SX0,SX1,SY0,SY1],feed=[FX,FY],via=[FX,VY],patch_ymin=PY0,copper_thickness=T,metal=metal,tand=TAND,coax_inner_radius=PROBE_R,coax_dielectric_radius=COAX_B,coax_outer_radius=COAX_R,coax_z=COAX_Z,frequency_range=[FMIN,FMAX],port_aperture=[FX-COAX_R,FX+COAX_R,FY-COAX_R,FY+COAX_R,COAX_Z],assumptions='Feed/via placement inferred from Fig.2; L2 interpreted from lower ground edge; conductor and coax details and loss tangent assumed; extended 8 mm coax and boundary port for longitudinal mesh correction; reference plane at cable end; no solver validation.')
    settings.update(port_on_boundary=True, port_orientation='zmin', port_reference_distance=0.0, local_mesh_mm=None if not args.try_local_mesh else [0.15,0.15,0.25])
    (folder/'settings.json').write_text(json.dumps(settings,indent=2),encoding='utf-8')
    print(f'Stage {args.stage}; {len(blocks)} history operations; {metal}',flush=True)
    print(f'Output: {folder}',flush=True)
    if args.dry_run:
        print('DRY RUN ONLY: no CST geometry or EM result created.')
        return
    import cst.interface
    de=cst.interface.DesignEnvironment()
    project=de.new_mws()
    for title,code in blocks:
        print(f'Creating: {title}',flush=True)
        try:
            project.model3d.add_to_history(title,code)
        except Exception:
            print(f'FAILED at {title}. Inspect CST Messages and CST_history.txt. No successful model claimed.',flush=True)
            if title.startswith("Coax local mesh:"):
                project.save(str(project_path))
                print(f"Partial project with geometry and port saved: {project_path}",flush=True)
            raise
    project.save(str(project_path))
    print(f'SUCCESS: geometry saved: {project_path}',flush=True)
    print('Port and boundaries configured. No EM simulation has been run. Inspect mesh and start Time Domain Solver in CST.',flush=True)
    if not args.try_local_mesh:
        print('Automatic local mesh commands skipped (CST version compatibility not verified). Check the coax mesh before solving.',flush=True)
    print('Port face at z=-8 mm, x/y limits:',settings['port_aperture'],flush=True)
    print('Done. Open the saved project in CST if it is not already visible.', flush=True)

if __name__=='__main__':
    main()
