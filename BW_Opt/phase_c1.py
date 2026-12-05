"""Phase C1: local patch refinement of the completed PDG836 Phase B design.
Place this script beside bandwidth_optimizer.py in E:\\PDG_Research\\BW_Opt.
"""
from pathlib import Path
import argparse, hashlib, json, os, csv, tempfile
import numpy as np
import bandwidth_optimizer as bw

ROOT = Path(__file__).resolve().parent
PHASE_B = ROOT / 'runs' / 'pixels'
OUT = ROOT / 'runs' / 'phase_c1'
TEMPLATE = ROOT / 'PDG836_BW_Template.cst'
EXPECTED_ENGINE = '7b46fcd59130e48463d440f797e27eee8652dde3badc7d3d6e5da87adb0b4165'
EXPECTED_MATRIX = '5fa4ea2cd8d2c145eb6e3a180879339ec885e1b6640cb05aac946485dce6e5bb'
EXPECTED_KEY = '349bfdfb74552118bf34efd6b948f766d7a0af6c7786efee1023c9b153c58f30'
EXPECTED_TEMPLATE = '06c6b122b229cf70a9ea4987e3b221cf96955fca59c9cde012842b58a973c057'
BASE = (1.524, 8.95, 9.85)
SMOKE = (1.524, 9.05, 9.85)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def designs():
    offsets = [(i,j) for i in range(-3,4) for j in range(-3,4)]
    offsets.sort(key=lambda ij: (ij[0]**2+ij[1]**2, abs(ij[1]), -ij[0], -ij[1]))
    return [bw.design_values((BASE[0],BASE[1]+i*.1,BASE[2]+j*.1)) for i,j in offsets]


def reference():
    if sha(bw.__file__) != EXPECTED_ENGINE:
        raise RuntimeError('Existing engine differs from verified Phase B version. Do not replace it or proceed blindly; inspect the file.')
    best = bw.load_json(PHASE_B/'best.json')
    cfg = bw.load_json(PHASE_B/'run_config.json')
    cp = bw.load_json(PHASE_B/'checkpoint.json')
    a = bw.read_matrix(PHASE_B/'best_pixel_matrix.csv')
    ref = PHASE_B/'best_s11.csv'
    if bw.pixel_key(a)!=EXPECTED_MATRIX or int(a.sum())!=394 or best['key']!=EXPECTED_KEY or bw.design_key(a,BASE)!=EXPECTED_KEY or best['pixel_sha256']!=EXPECTED_MATRIX:
        raise RuntimeError('Phase B best matrix/design mismatch.')
    if best['synthetic'] is not False or cfg['template_sha256']!=EXPECTED_TEMPLATE or cfg['design']!=list(BASE) or cfg['iterations']!=100 or cfg['particles']!=13 or cp['next_iteration']!=100 or cp['next_particle']!=0:
        raise RuntimeError('Phase B configuration or completion mismatch.')
    m=bw.metrics(*bw.reference_curve(ref))
    for k in ('fitness','band1_worst_db','band2_worst_db','band1_coverage_pct','band2_coverage_pct'):
        if abs(m[k]-best[k])>1e-6: raise RuntimeError('Phase B S11 mismatch: '+k)
    if abs(m['fitness']+9.542539134170685)>1e-6: raise RuntimeError('Unexpected reference fitness.')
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
        print(f'Phase C1 {i+1}/{len(grid)}: h,Lx,Wy={d}',flush=True)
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
    assert len(grid)==len(set(grid))==49 and grid[0]==BASE and SMOKE in grid
    assert min(d[1] for d in grid)==8.65 and max(d[1] for d in grid)==9.25
    assert min(d[2] for d in grid)==9.55 and max(d[2] for d in grid)==10.15
    for d in grid: assert len(bw.geometry_vba(d)) in (4,5)
    a,ref,m=reference()
    assert reproduce(ref,ref)['passed']
    assert len({bw.design_key(a,d) for d in grid})==49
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
        run_grid(ev,a,grid); assert ev.calls==49
        run_grid(ev,a,grid); assert ev.calls==49
    print('SELFTEST PASSED: verified Phase B reference, 49 designs, unique cache keys, checkpoint resume. CST NOT run.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['selftest','smoke','sweep','status'])
    p.add_argument('--confirm-template',action='store_true'); p.add_argument('--geometry-checked',action='store_true')
    args=p.parse_args()
    if args.mode=='selftest': selftest(); return
    a,ref,m=reference()
    if args.mode=='status':
        print('Phase B reference:',json.dumps(m,indent=2))
        for name in ['sweep_checkpoint.json','best.json']:
            path=OUT/name
            if path.exists():
                q=bw.load_json(path); print(f'Processed {q["next_design"]}/49' if name.startswith('sweep') else json.dumps(q,indent=2))
        return
    if not args.confirm_template: p.error('Confirm original unsolved empty-pixel template is unchanged and closed.')
    if args.mode=='sweep' and not args.geometry_checked: p.error('Inspect modified smoke geometry before running sweep.')
    if bw.template_hash(TEMPLATE)!=EXPECTED_TEMPLATE: raise RuntimeError('Template hash differs from Phase B. Preserve original and inspect before continuing.')
    OUT.mkdir(parents=True,exist_ok=True); lock=OUT/'RUNNING.lock'
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError: raise RuntimeError('RUNNING.lock exists. Verify no optimizer or CST worker is active before clearing a stale lock.')
    try:
        with os.fdopen(fd,'w') as f: f.write(str(os.getpid()))
        identity=dict(version='C1.0',script_sha256=sha(__file__),engine_sha256=EXPECTED_ENGINE,template_sha256=EXPECTED_TEMPLATE,reference_sha256=sha(ref),matrix_sha256=EXPECTED_MATRIX,grid=[list(d) for d in designs()],reject_nonpassive=True,min_disk_GiB=8,min_ram_GiB=2)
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
            print('PHASE C1 COMPLETE. BEST:',json.dumps(best,indent=2))
            print('Best model:',OUT/'evaluations'/best['key']/'model')
    finally: lock.unlink(missing_ok=True)

if __name__=='__main__': main()
