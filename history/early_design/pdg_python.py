#!/usr/bin/env python3
"""No-MATLAB 32x16 pixelated-DGS research starter.

Backends:
  openems   - FDTD solver, free (NOT the same solver as CST)
  cst       - CST COM on Windows, requires a compatible/full CST installation

The script contains no fabricated electromagnetic measurements. 'preview' is
geometry only; 'once' and 'optimize' ask a real EM solver for S11.
OpenEMS feed is an IDEALIZED 50-ohm lumped probe; the CST .bas models a physical
coax with discrete-port feed. These two models must not be claimed equivalent.

Not runtime-tested with CST or openEMS in this execution environment.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PIXELS = 512
NROWS, NCOLS = 16, 32
F_TARGETS = {"single_3p5": [3.5], "single_5p2": [5.2],
             "single_5p8": [5.8], "dual_3p5_5p8": [3.5, 5.8]}
PATCH_RECT = (-9.3, 9.3, -8.2, 8.6)


def read_bits(path: Path) -> np.ndarray:
    m = np.loadtxt(path, delimiter=',', dtype=int)
    if m.shape != (NROWS, NCOLS) or not np.all((m == 0) | (m == 1)):
        raise ValueError(f'{path}: expected binary matrix of shape (16,32)')
    return m.reshape(-1).astype(np.int8)


def write_bits(path: Path, bits: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(path, np.asarray(bits).reshape(16, 32), fmt='%d', delimiter=',')


def read_cuts(path: Path):
    with path.open(newline='', encoding='utf-8') as f:
        records = list(csv.DictReader(f))
    return [(float(row['Xmin_mm']), float(row['Xmax_mm']),
             float(row['Ymin_mm']), float(row['Ymax_mm'])) for row in records]


def patch_rectangles(cuts):
    """Partition the precise rectangular patch-minus-21-cuts into metal boxes.

    Nonoverlapping exact coordinate geometry; not a raster approximation.
    Coalesce adjoining y-intervals where possible for fewer CAD solids.
    """
    px0, px1, py0, py1 = PATCH_RECT
    xs = sorted(set([px0, px1] + [max(px0, min(px1, v)) for c in cuts for v in c[:2]]))
    ys = sorted(set([py0, py1] + [max(py0, min(py1, v)) for c in cuts for v in c[2:]]))
    rects = []
    for i in range(len(xs)-1):
        for j in range(len(ys)-1):
            x0, x1, y0, y1 = xs[i], xs[i+1], ys[j], ys[j+1]
            if x1 - x0 < 1e-8 or y1 - y0 < 1e-8:
                continue
            xc, yc = (x0+x1)/2, (y0+y1)/2
            if any(a < xc < b and c < yc < d for a,b,c,d in cuts):
                continue
            rects.append((x0, x1, y0, y1))
    if not rects:
        raise ValueError('Top-patch geometry is empty after cuts')
    return rects


def plot_preview(bits: np.ndarray, cuts, out: Path):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from matplotlib.collections import PatchCollection
    rects = patch_rectangles(cuts)
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    top, bottom = axes
    for ax in axes:
        ax.add_patch(Rectangle((-15,-14), 30, 28, facecolor='#b7d9ec', edgecolor='black', linewidth=1.5))
        ax.set_xlim(-16,16); ax.set_ylim(-15,15); ax.set_aspect('equal'); ax.set_xlabel('X (mm)'); ax.set_ylabel('Y (mm)')
    metal_rects = [Rectangle((x0,y0), x1-x0, y1-y0) for x0,x1,y0,y1 in rects]
    top.add_collection(PatchCollection(metal_rects, facecolor='#edc631', edgecolor='none'))
    top.plot([1.8],[-6.2], marker='o', markersize=7, markerfacecolor='red', markeredgecolor='black', label='Feed')
    top.plot([6.2],[-6.2], marker='o', markersize=7, markerfacecolor='black', markeredgecolor='white', label='Short')
    top.legend(loc='lower left',fontsize=8)
    top.set_title('Top: custom patch, coax feed and shorting via')
    bottom.add_patch(Rectangle((-15,-14),30,28,facecolor='#edc631',edgecolor='black'))
    bottom.add_patch(Rectangle((-8,0),16,8,facecolor='#b7d9ec',edgecolor='black'))
    m = bits.reshape(16,32)
    for r in range(16):
        for c in range(32):
            x=-8+0.5*c; y=8-0.5*(r+1)
            if m[r,c]:
                bottom.add_patch(Rectangle((x,y),.5,.5,facecolor='#edc631',edgecolor='#333333',linewidth=.23))
            else:
                bottom.add_patch(Rectangle((x,y),.5,.5,facecolor='#b7d9ec',edgecolor='#333333',linewidth=.23))
    bottom.set_title('Bottom: 32 × 16 mosaic DGS (1=metal)')
    fig.suptitle('Concept geometry — simulation NOT performed', fontsize=13)
    fig.tight_layout(); out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=170); plt.close(fig)


def openems_s11(bits, cuts, run_dir: Path, keep_solver_files=False):
    """Free openEMS solver with z-directed lumped probe feed approximation.

    Not an exact model of the CST macro's coax construction; needs mesh / port
    convergence validation before reporting publication-grade RF data.
    """
    try:
        from CSXCAD import ContinuousStructure
        from openEMS import openEMS
        from openEMS.physical_constants import C0, EPS0
    except ImportError as exc:
        raise RuntimeError('openEMS Python bindings not installed. See README for the official Windows installer and Python wheel instructions.') from exc

    f_low, f_high = 2e9, 7e9
    f0 = (f_low+f_high)/2
    fc = (f_high-f_low)/2
    fdtd = openEMS(NrTS=30000, EndCriteria=1e-4)
    fdtd.SetGaussExcite(f0, fc)
    fdtd.SetBoundaryCond(['PML_8']*6)
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    mesh = csx.GetGrid()
    mesh.SetDeltaUnit(1e-3)
    max_res = (C0/f_high)/1e-3/20.0  # ~2.14 mm maximum free-space cell
    mesh.AddLine('x',[-62.0,62.0]); mesh.AddLine('y',[-62.0,62.0]); mesh.AddLine('z',[-43.0,48.0])

    substrate = csx.AddMaterial('RO4003C_initial', epsilon=3.55,
                               kappa=2*math.pi*f0*EPS0*3.55*0.0027)
    substrate.AddBox(priority=0, start=[-15,-14,0],stop=[15,14,1.52])
    mesh.AddLine('z',np.linspace(0,1.52,6))

    # Copper is approximated by zero-thickness PEC surfaces in this first-run model.
    metal = csx.AddMetal('top_patch_PEC')
    rects = patch_rectangles(cuts)
    for x0,x1,y0,y1 in rects:
        metal.AddBox(priority=10,start=[x0,y0,1.52],stop=[x1,y1,1.52])

    gnd=csx.AddMetal('bottom_PEC')
    # Four perimeter boxes leave a rectangular 16x8 mm DGS region.
    for xa,xb,ya,yb in [(-15,-8,-14,14),(8,15,-14,14),(-8,8,-14,0),(-8,8,8,14)]:
        gnd.AddBox(priority=10,start=[xa,ya,0],stop=[xb,yb,0])
    for r in range(16):
        for c in range(32):
            if bits[r*32+c]:
                x0=-8+c*.5; y0=8-(r+1)*.5
                gnd.AddBox(priority=10,start=[x0,y0,0],stop=[x0+.5,y0+.5,0])

    short=csx.AddMetal('shorting_via_PEC')
    short.AddCylinder(start=[6.2,-6.2,0],stop=[6.2,-6.2,1.52],radius=.35,priority=30)

    # The openEMS counterpart uses a lumped 50-ohm port from ground to patch.
    # This is a practical initial EM model, NOT a physical coax shield/cable model.
    port=fdtd.AddLumpedPort(1,50,[1.8,-6.2,0],[1.8,-6.2,1.52], 'z',1.0,
                            priority=50,edges2grid='all')

    # Capture exact cell boundaries (0.5-mm squares) and every patch-cut edge.
    mesh.AddLine('x',np.arange(-8,8.0001,.5))
    mesh.AddLine('y',np.arange(0,8.0001,.5))
    mesh.AddLine('x',[-15,15,-9.3,9.3,1.8,6.2,1.45,2.15,5.85,6.55])
    mesh.AddLine('y',[-14,14,-8.2,8.6,-6.2,-6.55,-5.85])
    for x0,x1,y0,y1 in cuts:
        mesh.AddLine('x',[x0,x1]); mesh.AddLine('y',[y0,y1])
    mesh.SmoothMeshLines('all',max_res,1.4)

    run_dir.mkdir(parents=True,exist_ok=True)
    csx.Write2XML(str(run_dir/'antenna_geometry.xml'))
    fdtd.Run(str(run_dir),cleanup=True)
    freqs=np.linspace(f_low,f_high,501)
    port.CalcPort(str(run_dir), freqs)
    u_inc=np.asarray(port.uf_inc,dtype=np.complex128)
    u_ref=np.asarray(port.uf_ref,dtype=np.complex128)
    if np.any(np.abs(u_inc)<1e-14):
        raise RuntimeError('openEMS port excitation spectrum contains zeros; cannot compute S11')
    s11=20*np.log10(np.maximum(np.abs(u_ref/u_inc),1e-12))
    if not np.all(np.isfinite(s11)):
        raise RuntimeError('openEMS produced non-finite S11')
    export=run_dir/'s11_GHz_dB.csv'
    np.savetxt(export,np.column_stack([freqs/1e9,s11]),delimiter=',',
               fmt='%.9g',header='frequency_GHz,S11_dB',comments='')
    if not keep_solver_files:
        # Keep small input / results, remove large FDTD field files only.
        for p in list(run_dir.iterdir()):
            if p.is_file() and p.name not in ('antenna_geometry.xml','s11_GHz_dB.csv'):
                p.unlink()
    return freqs/1e9, s11


class CSTComBackend:
    """Optional Windows full-CST backend. Uses legacy COM/result tree APIs.

    It is deliberately strict: failures terminate rather than replacing missing
    S11 with guessed data. Importing does not install or license CST.
    """
    def __init__(self, project: Path, initial_bits: np.ndarray):
        if sys.platform != 'win32':
            raise RuntimeError('CST COM automation requires Windows')
        if not project.is_file():
            raise FileNotFoundError(f'First create and save project with .bas in FULL CST: {project}')
        try:
            import win32com.client
        except ImportError as exc:
            raise RuntimeError('Install pywin32 using: py -m pip install pywin32') from exc
        self.cst=win32com.client.Dispatch('CSTStudio.Application')
        self.mws=self.cst.OpenFile(str(project.resolve()))
        self.current=initial_bits.copy()
        self.solver=self.mws.Solver()

    def _apply_bits(self,new_bits):
        if np.array_equal(new_bits,self.current):
            return
        blocks=[]
        for k,(old,new) in enumerate(zip(self.current,new_bits)):
            if old==new:
                continue
            r,c=divmod(k,32)
            obj=f'PX_R{r+1:02d}_C{c+1:02d}'
            if old==1:
                blocks.append(f'Solid.Delete "Pixels:{obj}"')
            else:
                x=-8+c*.5; y=8-(r+1)*.5
                blocks.append('\n'.join([
                    'With Brick','.Reset',f'.Name "{obj}"','.Component "Pixels"',
                    '.Material "PEC"',f'.Xrange "{x:.3f}", "{x+.5:.3f}"',
                    f'.Yrange "{y:.3f}", "{y+.5:.3f}"',
                    '.Zrange "-0.035", "0"','.Create','End With']))
        self.mws.AddToHistory('Python PDG pixel update','\n'.join(blocks))
        self.mws.Rebuild()
        self.current=new_bits.copy()

    def evaluate(self,bits,run_dir:Path):
        self._apply_bits(bits)
        self.solver.Start()
        # Legacy CST result path, may differ by CST release.
        result=self.mws.Result1D('a1(1)1(1)')
        n=int(result.GetN())
        if n<10:
            raise RuntimeError('CST result missing/too few samples; verify S1,1 exists')
        f=np.array([float(result.GetX(i)) for i in range(n)])
        mag=np.array([float(result.GetY(i)) for i in range(n)])
        if np.any(~np.isfinite(mag)) or np.min(mag)<-1e-6 or np.max(mag)>2.5:
            raise RuntimeError('Legacy result is not identifiable as linear S11 magnitude; check CST result API')
        if f.min()>2.001 or f.max()<6.999:
            raise RuntimeError('CST 2-7 GHz S11 sweep not found; do not use cached/stale data')
        sort=np.argsort(f)
        f=f[sort]; s11=20*np.log10(np.maximum(abs(mag[sort]),1e-12))
        run_dir.mkdir(parents=True,exist_ok=True)
        np.savetxt(run_dir/'s11_GHz_dB.csv',np.column_stack([f,s11]),delimiter=',',
                   fmt='%.9g',header='frequency_GHz,S11_dB',comments='')
        self.mws.Save()
        return f,s11


def fitness_from_s11(fGHz,s11dB,targets):
    if np.min(fGHz)>min(targets) or np.max(fGHz)<max(targets):
        raise ValueError('Solver result does not cover optimization target frequencies')
    matched=np.interp(targets,fGHz,s11dB)
    if not np.all(np.isfinite(matched)):
        raise RuntimeError('Invalid S11 values')
    # Transparent working interpretation of minimization at target frequencies.
    return float(np.mean(np.maximum(matched,-40.0))), matched


def make_backend(args, initial, cuts):
    if args.backend=='cst':
        if not args.project:
            raise ValueError('--project C:\\...\\project.cst required for CST')
        backend=CSTComBackend(Path(args.project),initial)
        return backend.evaluate
    return lambda bits,path: openems_s11(bits,cuts,path, args.keep_files)


def checkpoint(save_dir:Path, **kwargs):
    # Use only numeric NumPy arrays; no pickle/deserialization of untrusted data.
    tmp=save_dir/'checkpoint.tmp.npz'
    np.savez_compressed(tmp,**kwargs)
    tmp.replace(save_dir/'checkpoint.npz')


def optimize(args, initial, cuts, evaluator):
    out=Path(args.out).resolve(); out.mkdir(parents=True,exist_ok=True)
    n=int(args.particles); generations=int(args.iterations)
    if n<2 or generations<1: raise ValueError('Use at least 2 particles and 1 iteration')
    rng=np.random.default_rng(20261121)
    targets=F_TARGETS[args.goal]
    x=rng.integers(0,2,size=(n,512),dtype=np.int8)
    x[0]=initial
    v=np.zeros((n,512),dtype=float)
    pbest=x.copy(); pscore=np.full(n,np.inf)
    gbest=initial.copy(); gscore=np.inf
    log=out/'evaluations.csv'
    if args.resume:
        save=np.load(out/'checkpoint.npz',allow_pickle=False)
        x=save['x']; v=save['v']; pbest=save['pbest']; pscore=save['pscore']
        gbest=save['gbest']; gscore=float(save['gscore'])
        start_iter=int(save['iteration'])+1
        rng=np.random.default_rng(int(save['next_seed']))
        print(f'Resuming after complete iteration {start_iter}; CST project must correspond to last logged pattern.')
    else:
        start_iter=0
        with log.open('w',newline='') as f:
            csv.writer(f).writerow(['iteration','particle','fitness_dB','S11_target1_dB','S11_target2_dB'])
    for it in range(start_iter,generations):
        for p in range(n):
            f,s=evaluator(x[p],out/'runs'/f'iter_{it+1:03d}_particle_{p+1:02d}')
            score,vals=fitness_from_s11(np.asarray(f),np.asarray(s),targets)
            with log.open('a',newline='') as file:
                csv.writer(file).writerow([it+1,p+1,score,vals[0],vals[1] if len(vals)>1 else ''])
            if score<pscore[p]:
                pscore[p]=score; pbest[p]=x[p].copy()
            if score<gscore:
                gscore=score; gbest=x[p].copy()
                write_bits(out/'best_32x16.csv',gbest)
            print(f'iteration {it+1}/{generations} particle {p+1}/{n} score {score:.3f} dB; best {gscore:.3f} dB',flush=True)
        # V-shaped bit-flip BPSO as in the source paper.
        w=.9+(.4-.9)*it/max(1,generations-1)
        v=np.clip(w*v + 2*rng.random((n,512))*(pbest-x) +
                  2*rng.random((n,512))*(gbest-x),-6.0,6.0)
        flip=rng.random((n,512)) < np.abs(v)/np.sqrt(1+v*v)
        x=np.logical_xor(x.astype(bool),flip).astype(np.int8)
        next_seed=int(rng.integers(0,2**31-1))
        checkpoint(out,iteration=np.array(it),x=x,v=v,pbest=pbest,pscore=pscore,
                   gbest=gbest,gscore=np.array(gscore),next_seed=np.array(next_seed))
        rng=np.random.default_rng(next_seed)
    write_bits(out/'final_best_32x16.csv',gbest)
    print(f'Optimization complete. Best objective = {gscore:.4f} dB (solver-derived, not gain).')
    print(f'Final binary matrix: {out / "final_best_32x16.csv"}')
    return gbest


def main():
    parser=argparse.ArgumentParser(description='Free Python VBPSO controller for 512-pixel DGS antenna')
    parser.add_argument('--backend',choices=['openems','cst'],default='openems')
    parser.add_argument('--mode',choices=['preview','once','optimize'],default='preview')
    parser.add_argument('--project',default='',help='FULL CST project path (only for --backend cst)')
    parser.add_argument('--initial',type=Path,default=HERE/'initial_random_mosaic_32x16.csv')
    parser.add_argument('--cuts',type=Path,default=HERE/'top_patch_cuts_CST_coordinates.csv')
    parser.add_argument('--out',default=str(HERE/'results'))
    parser.add_argument('--goal',choices=list(F_TARGETS),default='dual_3p5_5p8')
    parser.add_argument('--particles',type=int,default=3)
    parser.add_argument('--iterations',type=int,default=2)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--keep-files',action='store_true')
    args=parser.parse_args()
    bits=read_bits(args.initial); cuts=read_cuts(args.cuts)
    out=Path(args.out).resolve(); out.mkdir(parents=True,exist_ok=True)
    if args.mode=='preview':
        output=out/'geometry_preview.png'; plot_preview(bits,cuts,output)
        print(f'Geometry-only preview: {output}\n512 cells: {int(bits.sum())} metal / {int(512-bits.sum())} etched')
        print('NO electromagnetic simulation has been performed.')
        return
    if args.resume and args.backend == 'cst':
        raise RuntimeError('CST COM auto-resume disabled: project pixel state cannot be verified after an interrupted run. Use a fresh project or openEMS resume.')
    evaluate=make_backend(args,bits,cuts)
    if args.mode=='once':
        f,s=evaluate(bits,out/'baseline_run')
        score,vals=fitness_from_s11(f,s,F_TARGETS[args.goal])
        print(f'Solver-reported S11 at targets: {vals} dB (objective: {score:.3f} dB)')
    else:
        optimize(args,bits,cuts,evaluate)


if __name__=='__main__':
    main()
