"""Phase C2: high-resolution patch refinement of the completed PDG836 Phase C1 design.
Place this script beside bandwidth_optimizer.py in E:\\PDG_Research\\BW_Opt.
"""
from pathlib import Path
import argparse, hashlib, json, os, csv, tempfile
import numpy as np
import bandwidth_optimizer as bw

ROOT = Path(__file__).resolve().parent
PHASE_C1 = ROOT / 'runs' / 'phase_c1'
OUT = ROOT / 'runs' / 'phase_c2'
TEMPLATE = ROOT / 'PDG836_BW_Template.cst'
EXPECTED_ENGINE = '7b46fcd59130e48463d440f797e27eee8652dde3badc7d3d6e5da87adb0b4165'
EXPECTED_MATRIX = '5fa4ea2cd8d2c145eb6e3a180879339ec885e1b6640cb05aac946485dce6e5bb'
EXPECTED_KEY = '8d12227e0fcd234ac11e5e3a8c64173c86fa2b2920666234744055feea122b2e'
EXPECTED_TEMPLATE = '06c6b122b229cf70a9ea4987e3b221cf96955fca59c9cde012842b58a973c057'
BASE = (1.524, 8.65, 9.85)
SMOKE = (1.524, 8.625, 9.85)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def designs():
    # Region A: 9 lengths x 5 widths, in integer micrometers.
    a = [bw.design_values((1.524,l/1000,w/1000))
         for l in range(8550,8751,25) for w in range(9800,9901,25)]
    a.sort(key=lambda d: ((d[1]-BASE[1])**2+(d[2]-BASE[2])**2,d[1],d[2]))
    # Region B: test interpolated crossover, but do not treat it as a result.
    b = [bw.design_values((1.524,8.95,w/1000)) for w in range(9800,9851,5)]
    b.sort(key=lambda d: (abs(d[2]-9.828),d[2]))
    # Smoke controls first, then interleave B with A for early exploration.
    a = [d for d in a if d not in (BASE,SMOKE)]
    grid=[BASE,SMOKE]
    for i in range(max(len(a),len(b))):
        if i<len(a): grid.append(a[i])
        if i<len(b): grid.append(b[i])
    return grid


def reference():
    if sha(bw.__file__) != EXPECTED_ENGINE:
        raise RuntimeError('Existing engine differs from verified version. Do not replace it blindly.')
    best = bw.load_json(PHASE_C1/'best.json')
    cfg = bw.load_json(PHASE_C1/'run_config.json')
    cp = bw.load_json(PHASE_C1/'sweep_checkpoint.json')
    a = bw.read_matrix(PHASE_C1/'best_pixel_matrix.csv')
    ref = PHASE_C1/'best_s11.csv'
    if bw.pixel_key(a)!=EXPECTED_MATRIX or int(a.sum())!=394 or best['key']!=EXPECTED_KEY or bw.design_key(a,BASE)!=EXPECTED_KEY or best['pixel_sha256']!=EXPECTED_MATRIX:
        raise RuntimeError('Phase C1 best matrix/design mismatch.')
    if (best['synthetic'] is not False or cfg['template_sha256']!=EXPECTED_TEMPLATE or cfg['engine_sha256']!=EXPECTED_ENGINE or cfg['matrix_sha256']!=EXPECTED_MATRIX or cfg['version']!='C1.0' or cp['next_design']!=49 or len(cp['rows'])!=49):
        raise RuntimeError('Phase C1 configuration or completion mismatch.')
    rows=cp['rows']
    if len(cfg['grid'])!=49 or any(r['status']!='valid' or r['synthetic'] is not False or r['key']!=bw.design_key(a,d) for r,d in zip(rows,cfg['grid'])):
        raise RuntimeError('Phase C1 checkpoint row mismatch.')
    if min(rows,key=lambda r:r['fitness'])['key']!=EXPECTED_KEY:
        raise RuntimeError('Phase C1 best does not match completed sweep.')
    m=bw.metrics(*bw.reference_curve(ref))
    for k in ('fitness','band1_worst_db','band2_worst_db','band1_coverage_pct','band2_coverage_pct'):
        if abs(m[k]-best[k])>1e-6: raise RuntimeError('Phase C1 S11 mismatch: '+k)
    if abs(m['fitness']+9.638584384589642)>1e-6: raise RuntimeError('Unexpected reference fitness.')
    return a,ref,m


def reproduce(saved,ref):
    f,s=bw.reference_curve(saved); g,t=bw.reference_curve(ref)
    def interp(x,y,q): return np.interp(q,x,y.real)+1j*np.interp(q,x,y.imag)
    errs=[]
    for lo,hi in bw.BANDS:
        q=np.unique(np.r_[lo,hi,f[(f>lo)&(f<hi)],g[(g>lo)&(g<hi)]])
        errs.append(float(np.max(np.abs(bw.db(interp(f,s,q))-bw.db(interp(g,t,q))))))
    result={'max_band_curve_error_db':errs,'tolerance_db':.10,'passed':max(errs)<=.10}
    if not result['passed']: raise RuntimeError('Reference reproduction failed; investigate before sweeping: '+str(result))
    return result


def run_grid(ev,a,grid):
    out=ev.out; cp=out/'sweep_checkpoint.json'
    q=bw.load_json(cp) if cp.exists() else {'next_design':0,'rows':[]}
    n=q['next_design']; rows=q['rows']
    if not 0<=n<=len(grid) or len(rows)!=n: raise RuntimeError('Checkpoint cursor mismatch.')
    for i,r in enumerate(rows):
        if r['key']!=bw.design_key(a,grid[i]): raise RuntimeError('Checkpoint design mismatch.')
    def guard():
        if len(rows)>=10 and sum(r['status']=='rejected' for r in rows)/len(rows)>.20:
            raise RuntimeError('Over 20% numerical rejections. Inspect solver before further optimization; do not bypass passivity.')
    guard()
    for i in range(n,len(grid)):
        d=grid[i]
        print(f'Phase C2 {i+1}/{len(grid)}: h,Lx,Wy={d}',flush=True)
        m=ev.evaluate(a,d)
        row=dict(m,status='valid') if m is not None else dict(key=bw.design_key(a,d),substrate_h_mm=d[0],patch_x_length_mm=d[1],patch_y_width_mm=d[2],status='rejected')
        rows.append(row); q['next_design']=i+1
        bw.atomic_json(cp,q); bw.write_summary(out,rows)
        guard()
    bw.write_summary(out,rows)
    valid=[r for r in rows if r['status']=='valid']
    if not valid: raise RuntimeError('No valid designs.')
    best=bw.load_json(out/'best.json')
    if best['fitness']!=min(r['fitness'] for r in valid): raise RuntimeError('Best score inconsistent with sweep.')
    return best


def selftest():
    grid=designs()
    assert len(grid)==len(set(grid))==56 and grid[:2]==[BASE,SMOKE]
    assert min(d[1] for d in grid)==8.55 and max(d[1] for d in grid)==8.95
    assert min(d[2] for d in grid)==9.80 and max(d[2] for d in grid)==9.90
    for d in grid: assert len(bw.geometry_vba(d)) in (4,5)
    a,ref,m=reference()
    assert reproduce(ref,ref)['passed']
    assert len({bw.design_key(a,d) for d in grid})==56
    old={tuple(d) for d in bw.load_json(PHASE_C1/'run_config.json')['grid']}
    assert len(old.intersection(grid))==3
    # Test checkpoint/resume in disposable folder. No production cache or fake EM output.
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)
        class Mock:
            def __init__(self): self.out=out; self.calls=0
            def evaluate(self,a,d):
                self.calls+=1
                r=dict(m,key=bw.design_key(a,d),substrate_h_mm=d[0],patch_x_length_mm=d[1],patch_y_width_mm=d[2])
                r['fitness']=-float(grid.index(d)+1)
                bp=out/'best.json'
                if not bp.exists() or r['fitness']<bw.load_json(bp)['fitness']: bw.atomic_json(bp,r)
                return r
        ev=Mock(); run_grid(ev,a,grid[:2]); assert ev.calls==2
        run_grid(ev,a,grid); assert ev.calls==56
        run_grid(ev,a,grid); assert ev.calls==56
    print('SELFTEST PASSED: verified Phase C1 reference, 56 designs, unique cache keys, checkpoint resume. CST NOT run.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['selftest','smoke','sweep','status'])
    p.add_argument('--confirm-template',action='store_true'); p.add_argument('--geometry-checked',action='store_true')
    args=p.parse_args()
    if args.mode=='selftest': selftest(); return
    a,ref,m=reference()
    if args.mode=='status':
        print('Phase C1 reference:',json.dumps(m,indent=2))
        for name in ['sweep_checkpoint.json','best.json']:
            path=OUT/name
            if path.exists():
                q=bw.load_json(path); print(f'Processed {q["next_design"]}/56' if name.startswith('sweep') else json.dumps(q,indent=2))
        return
    if not args.confirm_template: p.error('Confirm original unsolved empty-pixel template is unchanged and closed.')
    if args.mode=='sweep' and not args.geometry_checked: p.error('Inspect modified smoke geometry before running sweep.')
    if bw.template_hash(TEMPLATE)!=EXPECTED_TEMPLATE: raise RuntimeError('Template hash differs from Phase C1. Preserve original and inspect before continuing.')
    OUT.mkdir(parents=True,exist_ok=True); lock=OUT/'RUNNING.lock'
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError: raise RuntimeError('RUNNING.lock exists. Verify no optimizer or CST worker is active before clearing a stale lock.')
    try:
        with os.fdopen(fd,'w') as f: f.write(str(os.getpid()))
        identity=dict(version='C2.0',script_sha256=sha(__file__),engine_sha256=EXPECTED_ENGINE,template_sha256=EXPECTED_TEMPLATE,reference_sha256=sha(ref),matrix_sha256=EXPECTED_MATRIX,grid=[list(d) for d in designs()],reject_nonpassive=True,min_disk_GiB=8,min_ram_GiB=2)
        bw.setup_run(OUT,identity)
        ev=bw.Evaluator(OUT,bw.CSTBackend(TEMPLATE,timeout=1200,min_ram=2,min_disk=8),keep_all=True,reject_nonpassive=True)
        if args.mode=='smoke':
            base=ev.evaluate(a,BASE)
            if base is None: raise RuntimeError('Reference rejected. Investigate mesh and solver.')
            match=reproduce(OUT/'evaluations'/base['key']/'s11.csv',ref)
            changed=ev.evaluate(a,SMOKE)
            if changed is None: raise RuntimeError('Modified reference rejected. Inspect numerical issue.')
            if abs(changed['fitness']-base['fitness'])<1e-6: raise RuntimeError('Changed result indistinguishable from reference. Inspect geometry.')
            bw.atomic_json(OUT/'smoke_pass.json',dict(identity=identity,reproduction=match,baseline=base,changed=changed))
            print('SMOKE PASSED. Inspect modified CST model at:',OUT/'evaluations'/changed['key']/'model')
            print('Baseline reproduction:',json.dumps(match,indent=2))
        else:
            check=bw.load_json(OUT/'smoke_pass.json')
            if check['identity']!=identity or not check['reproduction']['passed']: raise RuntimeError('Smoke verification mismatch.')
            best=run_grid(ev,a,designs())
            print('PHASE C2 COMPLETE. BEST:',json.dumps(best,indent=2))
            print('Best model:',OUT/'evaluations'/best['key']/'model')
            rows=bw.load_json(OUT/'sweep_checkpoint.json')['rows']
            valid=[r for r in rows if r['status']=='valid']
            summary=dict(planned=len(designs()),valid=len(valid),rejected=len(rows)-len(valid),
                         both_pass=sum(r['both_bands_pass'] for r in valid),
                         margin_1dB=sum(r['fitness']<=-11 for r in valid),
                         margin_2dB=sum(r['fitness']<=-12 for r in valid),
                         best=best,reference_fitness=m['fitness'],
                         improvement_db=m['fitness']-best['fitness'],
                         note='Nominal impedance screening only; mesh and radiation validation pending.')
            bw.atomic_json(OUT/'phase_c2_summary.json',summary)
            print('SUMMARY:',json.dumps(summary,indent=2))
    finally: lock.unlink(missing_ok=True)

if __name__=='__main__': main()
