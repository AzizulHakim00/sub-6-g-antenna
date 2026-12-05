"""PDG836 Phase D1: mesh convergence (CST 2025, Python 3.11).
Place beside bandwidth_optimizer.py. Use selftest, smoke, sweep, status, export.
No production synthetic data. Each case/mesh is a separate fresh CST project.
"""
from pathlib import Path
import argparse, csv, hashlib, json, os, shutil, subprocess, sys, time, traceback, uuid, zipfile, tempfile
import numpy as np
import bandwidth_optimizer as bw

ROOT=Path(__file__).resolve().parent
C2=ROOT/'runs'/'phase_c2'
TEMPLATE=ROOT/'PDG836_BW_Template.cst'
OUT=ROOT/'runs'/'phase_d1'
ENGINE='7b46fcd59130e48463d440f797e27eee8652dde3badc7d3d6e5da87adb0b4165'
MATRIX='5fa4ea2cd8d2c145eb6e3a180879339ec885e1b6640cb05aac946485dce6e5bb'
TEMPLATE_HASH='06c6b122b229cf70a9ea4987e3b221cf96955fca59c9cde012842b58a973c057'
DESIGNS={'V1':(1.524,8.675,9.85),'V2':(1.524,8.65,9.85),'V3':(1.524,8.95,9.83),'V4':(1.524,8.95,9.835),'V5':(1.524,8.95,9.85)}
# Provisional manual refinement requests, NOT measured mesh counts.
# M0 deliberately leaves every mesh parameter untouched. Legacy mesh setters
# must be verified by actual cell counts AND by inspection of the GUI.
LEVELS={'M0':None,'M1':(20,15),'M2':(30,20),'M3':(40,25)}
CASES=[(v,m) for v in DESIGNS for m in LEVELS]
# Run V1 M0/M1 first as real smoke; then finish remaining 18.
WINDOWS=((3.1,3.95),(5.1,6.3))
WORST_TOL=.1; CURVE_TOL=.2; EDGE_TOL_MHZ=2.; NATIVE_STEP_MHZ=2.


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def key(a,v,m):
    return hashlib.sha256(json.dumps([bw.design_key(a,DESIGNS[v]),m,LEVELS[m]],sort_keys=True).encode()).hexdigest()
def curve(p): return bw.reference_curve(p)
def interp(f,s,q): return np.interp(q,f,s.real)+1j*np.interp(q,f,s.imag)

def references(root=C2, require_all=True):
    if sha(bw.__file__)!=ENGINE: raise RuntimeError('Engine hash mismatch. Preserve original engine.')
    cfg=bw.load_json(root/'run_config.json'); cp=bw.load_json(root/'sweep_checkpoint.json'); best=bw.load_json(root/'best.json')
    a=bw.read_matrix(root/'best_pixel_matrix.csv')
    if bw.pixel_key(a)!=MATRIX or int(a.sum())!=394: raise RuntimeError('C2 matrix mismatch.')
    if cfg['version']!='C2.0' or cfg['engine_sha256']!=ENGINE or cfg['template_sha256']!=TEMPLATE_HASH or cfg['matrix_sha256']!=MATRIX or cp['next_design']!=56 or len(cp['rows'])!=56 or len(cfg['grid'])!=56: raise RuntimeError('C2 completion or provenance mismatch.')
    rows={r['key']:r for r in cp['rows']}
    if len(rows)!=56 or any(r['status']!='valid' or r['synthetic'] is not False or r['pixel_sha256']!=MATRIX or r['key']!=bw.design_key(a,d) for r,d in zip(cp['rows'],cfg['grid'])): raise RuntimeError('C2 sweep record mismatch.')
    if best['key']!=bw.design_key(a,DESIGNS['V1']) or best['fitness']!=min(r['fitness'] for r in rows.values()): raise RuntimeError('C2 best mismatch.')
    refs={}
    for v,d in DESIGNS.items():
        k=bw.design_key(a,d); r=rows[k]
        path=root/'evaluations'/k/'s11.csv'
        if v=='V1' and not path.exists(): path=root/'best_s11.csv'
        if not path.exists():
            if require_all: raise RuntimeError('Missing saved C2 curve: '+str(path))
            continue
        met=bw.metrics(*curve(path))
        if any(abs(met[n]-r[n])>1e-6 for n in ('fitness','band1_worst_db','band2_worst_db','band1_coverage_pct','band2_coverage_pct')): raise RuntimeError('C2 curve does not match saved metrics: '+v)
        refs[v]={'path':str(path),'sha256':sha(path),'fitness':r['fitness']}
    return a,refs


def mesh_vba(m):
    if m=='M0': return ''
    lpw,minsteps=LEVELS[m]
    return f'With Mesh\n.LinesPerWavelength "{lpw}"\n.MinimumStepNumber "{minsteps}"\nEnd With'


def bands(f,s):
    # Exact crossing on each piecewise-linear COMPLEX segment, not extra solver samples.
    limit=10**(-10/20); intervals=[]
    for i in range(len(f)-1):
        z=s[i]; dz=s[i+1]-z
        aa=abs(dz)**2; bb=2*(z.conjugate()*dz).real; cc=abs(z)**2-limit**2
        cuts=[0.,1.]
        if aa>1e-30:
            disc=bb*bb-4*aa*cc
            if disc>=0:
                cuts+= [float(t) for t in ((-bb-disc**.5)/(2*aa),(-bb+disc**.5)/(2*aa)) if 0<t<1]
        cuts=sorted(set(cuts))
        for l,r in zip(cuts[:-1],cuts[1:]):
            if abs(z+dz*(l+r)/2)<=limit:
                x=float(f[i]+l*(f[i+1]-f[i])); y=float(f[i]+r*(f[i+1]-f[i]))
                if intervals and abs(x-intervals[-1][1])<1e-10: intervals[-1][1]=y
                else: intervals.append([x,y])
    return intervals


def delta(f,s,g,t,windows=bw.BANDS):
    errors=[]; complex_errors=[]
    for lo,hi in windows:
        q=np.unique(np.r_[lo,hi,f[(f>lo)&(f<hi)],g[(g>lo)&(g<hi)]])
        a,b=interp(f,s,q),interp(g,t,q)
        errors.append(float(np.max(np.abs(bw.db(a)-bw.db(b)))))
        complex_errors.append(float(np.max(np.abs(a-b))))
    return errors,complex_errors


def edge_delta(a,b):
    # All crossings in fixed windows around target bands; topology changes fail.
    def collect(intervals,lo,hi): return [x for lr in intervals for x in lr if lo<x<hi]
    vals=[]
    for lo,hi in WINDOWS:
        x,y=collect(a,lo,hi),collect(b,lo,hi)
        if not x or len(x)!=len(y): return None
        vals.extend(abs(p-q)*1000 for p,q in zip(x,y))
    return max(vals)


def mesh_count(p,folder):
    """Query the existing solved mesh using VBA; no re-meshing after solver."""
    file=folder/'mesh_cells.txt'; escaped=str(file.resolve()).replace('"','""')
    macro=f'Sub Main\nDim n As Double\nn = Mesh.GetNumberOfMeshCells()\nOpen "{escaped}" For Output As #1\nPrint #1, n\nClose #1\nEnd Sub'
    (folder/'mesh_query.bas').write_text(macro,encoding='utf-8')
    errors=[]
    for objname,method in [('model3d','execute_vba_code'),('model3d','_execute_vba_code'),('schematic','execute_vba_code')]:
        try:
            fn=getattr(getattr(p,objname),method)
            if file.exists(): file.unlink()
            fn(macro)
            count=float(file.read_text().strip())
            if not np.isfinite(count) or count<=0 or not count.is_integer(): raise ValueError('Non-positive or non-integer mesh count.')
            return {'mesh_cells':int(count),'method':objname+'.'+method,'errors':errors}
        except Exception as e: errors.append(f'{objname}.{method}: {type(e).__name__}: {e}')
    return {'mesh_cells':None,'method':None,'errors':errors}


def worker(folder):
    if sys.stdin.readline().strip()!='START': return 3
    try:
        import cst.interface
        import cst.results
        job=bw.load_json(folder/'case.json'); v,m=job['candidate'],job['mesh']
        a=bw.read_matrix(folder/'pixel_matrix.csv')
        if key(a,v,m)!=job['case_key']: raise RuntimeError('Worker case mismatch.')
        model=folder/'model'; model.mkdir(); path=model/TEMPLATE.name
        shutil.copy2(TEMPLATE,path)
        if TEMPLATE.with_suffix('').is_dir(): shutil.copytree(TEMPLATE.with_suffix(''),path.with_suffix(''))
        try:
            pf=cst.results.ProjectFile(str(path)); tree=pf.get_3d().get_tree_items(); del pf
        except Exception as exc: print('Unsolved template inspection unavailable:',exc,flush=True)
        else:
            if bw.TREE in tree: raise RuntimeError('Template contains existing S11 results.')
        de=cst.interface.DesignEnvironment(); p=None
        try:
            p=de.open_project(str(path)); geo=bw.geometry_vba(DESIGNS[v]); pixels=bw.pixels_vba(a)
            (folder/'geometry_history.txt').write_text('\n\n'.join(geo),encoding='utf-8')
            (folder/'pixels_history.txt').write_text('\n\n'.join(pixels),encoding='utf-8')
            for i,cmd in enumerate(geo): p.model3d.add_to_history(f'D1 geometry {i+1}',cmd)
            for i in range(0,len(pixels),32): p.model3d.add_to_history(f'D1 pixels {i+1}', '\n'.join(pixels[i:i+32]))
            cmd=mesh_vba(m); (folder/'mesh_history.txt').write_text(cmd or 'Original mesh unchanged',encoding='utf-8')
            if cmd: p.model3d.add_to_history('D1 requested mesh '+m,cmd)
            p.save(); started=time.monotonic()
            if p.model3d.run_solver() is False: raise RuntimeError('CST run_solver returned failure.')
            elapsed=time.monotonic()-started; p.save()
            stats=mesh_count(p,folder); stats['solver_seconds']=elapsed
            bw.atomic_json(folder/'mesh_stats.json',stats)
            print('MESH STATS:',json.dumps(stats),flush=True)
            # Record full solver output if the installed API exposes it.
            try:
                info=p.model3d.get_solver_run_info()
                (folder/'solver_run_info.txt').write_text(str(info),encoding='utf-8')
            except Exception as exc: (folder/'solver_run_info_unavailable.txt').write_text(str(exc),encoding='utf-8')
        finally:
            err=sys.exc_info()[0] is not None; cleanup=[]
            for obj in (p,de):
                if obj is not None:
                    try: obj.close()
                    except Exception as e: cleanup.append(str(e))
            if cleanup and not err: raise RuntimeError('CST cleanup: '+str(cleanup))
        f,s=bw.read_s11(path,diagnostic_dir=folder); np.savez(folder/'worker_s11.npz',f=f,s=s)
        return 0
    except Exception as e:
        bw.atomic_json(folder/'worker_error.json',{'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}); traceback.print_exc(); return 1


def run_worker(folder):
    bw.wait_resources(folder,2,8,120)
    proc=None; job=None
    with (folder/'worker.log').open('w',encoding='utf-8') as log:
        try:
            proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'_worker',str(folder.resolve())],stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,text=True,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=='nt' else 0)
            if os.name=='nt': job=bw.attach_windows_job(proc)
            proc.stdin.write('START\n'); proc.stdin.flush(); proc.stdin.close()
            code=proc.wait(timeout=7200)
        finally:
            if job is not None: job.Close()
            if proc is not None:
                if proc.poll() is None: proc.kill()
                proc.wait()
    if code:
        ep=folder/'worker_error.json'
        raise RuntimeError(str(bw.load_json(ep)) if ep.exists() else f'Worker exit {code}; see worker.log')


def target(a,v,m): return OUT/'cases'/f'{v}_{m}_{key(a,v,m)[:16]}'


def run_case(a,refs,v,m):
    dest=target(a,v,m)
    if (dest/'metrics.json').exists():
        r=bw.load_json(dest/'metrics.json')
        if r['case_key']!=key(a,v,m) or r['curve_sha256']!=sha(dest/'s11.csv'): raise RuntimeError('Cache corruption: '+str(dest))
        print('CACHE',v,m,r['fitness'],flush=True); return r
    tmp=dest.with_name(dest.name+'.attempt-'+uuid.uuid4().hex[:8]); tmp.mkdir(parents=True)
    bw.write_matrix(tmp/'pixel_matrix.csv',a)
    job={'candidate':v,'mesh':m,'case_key':key(a,v,m),'design_mm':list(DESIGNS[v]),'pixel_sha256':MATRIX,'requested_mesh':LEVELS[m]}
    bw.atomic_json(tmp/'case.json',job)
    try:
        print('RUN',v,m,DESIGNS[v],LEVELS[m],flush=True); run_worker(tmp)
        with np.load(tmp/'worker_s11.npz',allow_pickle=False) as q: f,s=bw.validate_curve(q['f'],q['s'])
        bw.save_curve(tmp,f,s); stats=bw.load_json(tmp/'mesh_stats.json')
        metrics=dict(bw.metrics(f,s),**job,mesh_cells=stats['mesh_cells'],solver_seconds=stats['solver_seconds'],max_native_band_step_MHz=float(max(np.max(np.diff(f)[(f[:-1]<hi)&(f[1:]>lo)]) for lo,hi in WINDOWS)*1000),intervals_GHz=bands(f,s),curve_sha256=sha(tmp/'s11.csv'),synthetic=False)
        if m=='M0':
            g,t=curve(refs[v]['path']); errors,_=delta(f,s,g,t)
            metrics['reference_curve_error_db']=max(errors)
            if max(errors)>.1: raise RuntimeError('M0 reference reproduction failed: '+str(errors))
        bw.atomic_json(tmp/'metrics.json',metrics); tmp.rename(dest)
    except BaseException as exc:
        bw.atomic_json(tmp/'failure.json',{'message':str(exc),'type':type(exc).__name__,'traceback':traceback.format_exc()})
        print('FAILED; preserved:',tmp,flush=True); raise
    print(f"RESULT {v}/{m}: cells={metrics['mesh_cells']} fitness={metrics['fitness']:.6f} dB",flush=True)
    return metrics


def compare(a,prev,cur):
    f,s=curve(target(a,prev['candidate'],prev['mesh'])/'s11.csv'); g,t=curve(target(a,cur['candidate'],cur['mesh'])/'s11.csv')
    e,z=delta(f,s,g,t); edge=edge_delta(prev['intervals_GHz'],cur['intervals_GHz'])
    worst=max(abs(prev[f'band{i}_worst_db']-cur[f'band{i}_worst_db']) for i in (1,2))
    inc=prev['mesh_cells'] is not None and cur['mesh_cells'] is not None and cur['mesh_cells']>prev['mesh_cells']
    stable=all(prev[f'band{i}_passes']==cur[f'band{i}_passes'] for i in (1,2))
    nominal=inc and worst<=WORST_TOL and max(e)<=CURVE_TOL and edge is not None and edge<=EDGE_TOL_MHZ and stable
    dense=max(prev['max_native_band_step_MHz'],cur['max_native_band_step_MHz'])<=NATIVE_STEP_MHZ
    return dict(candidate=cur['candidate'],transition=prev['mesh']+'->'+cur['mesh'],mesh_cells_increase=inc,worst_delta_db=worst,max_curve_delta_db=max(e),max_complex_delta=max(z),max_crossing_delta_MHz=edge,pass_flags_stable=stable,interpolated_screen_pass=bool(nominal),native_sampling_2MHz_or_better=bool(dense),strict_screen_pass=bool(nominal and dense))


def csvwrite(path,rows):
    if not rows: return
    keys=list(dict.fromkeys(k for r in rows for k in r))
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)
    os.replace(tmp,path)


def summarize(a):
    rows=[]; comps=[]; per={}
    for v in DESIGNS:
        arr=[]
        for m in LEVELS:
            path=target(a,v,m)/'metrics.json'
            if path.exists():
                r=bw.load_json(path); arr.append(r); rows.append(r)
        cc=[compare(a,x,y) for x,y in zip(arr,arr[1:]) if list(LEVELS).index(y['mesh'])==list(LEVELS).index(x['mesh'])+1]
        comps.extend(cc)
        last=cc[-2:]
        per[v]={'levels_completed':len(arr),'last_two_refinements_screen_pass':len(arr)==4 and len(last)==2 and all(x['interpolated_screen_pass'] for x in last),'last_two_strict_screen_pass':len(arr)==4 and len(last)==2 and all(x['strict_screen_pass'] for x in last),'finest_fitness':arr[-1]['fitness'] if arr else None,'finest_both_bands_pass':arr[-1]['both_bands_pass'] if arr else None}
    if rows: csvwrite(OUT/'mesh_summary.csv',rows)
    if comps: csvwrite(OUT/'mesh_comparisons.csv',comps)
    q={'completed':len(rows),'planned':20,'candidates':per,'thresholds':{'worst_delta_dB':WORST_TOL,'max_curve_delta_dB':CURVE_TOL,'crossing_delta_MHz':EDGE_TOL_MHZ,'native_sampling_MHz':NATIVE_STEP_MHZ},'note':'Numerical screening only. Interpolation does not improve native frequency resolution. Inspect CST solver logs, geometry, mesh settings and energy decay; radiation and measured validation are separate.'}
    bw.atomic_json(OUT/'checkpoint.json',{'completed':[{'candidate':r['candidate'],'mesh':r['mesh'],'case_key':r['case_key'],'curve_sha256':r['curve_sha256']} for r in rows]})
    bw.atomic_json(OUT/'phase_d1_summary.json',q); return q


def require_count(r):
    if r['mesh_cells'] is None: raise RuntimeError('Actual mesh count unavailable. Inspect mesh_stats.json and CST mesh properties; do not continue without verifying counts. Saved S11/model retained.')


def selftest():
    a,refs=references(require_all=False)
    assert len(CASES)==20 and len({key(a,v,m) for v,m in CASES})==20
    assert len(refs)>=1
    f,s=curve(refs['V1']['path']); assert abs(bw.metrics(f,s)['fitness']+9.836814547530246)<1e-6
    assert max(delta(f,s,f,s)[0])==0
    b=bands(f,s); assert edge_delta(b,b)==0
    assert abs(b[0][0]-3.2497)<.0002 and abs(b[1][0]-5.4046)<.0002
    print('SELFTEST PASSED: C2 archive identity, candidate keys, reference metrics, interpolation and band crossings. CST NOT run. Local saved reference curves:',len(refs),'/5')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('mode',choices=['selftest','smoke','sweep','status','export']); p.add_argument('--confirm-template',action='store_true'); p.add_argument('--mesh-checked',action='store_true'); args=p.parse_args()
    if args.mode=='selftest': selftest(); return
    a,refs=references(); OUT.mkdir(parents=True,exist_ok=True)
    if args.mode in ('status','export'):
        if (OUT/'RUNNING.lock').exists(): raise RuntimeError('Run active or stale lock; do not read/export changing results.')
        print(json.dumps(summarize(a),indent=2))
        if args.mode=='export':
            archive=ROOT.parent/'PDG836_PhaseD1_Results.zip'
            with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
                for f in OUT.glob('*'):
                    if f.is_file() and f.suffix in ('.json','.csv','.txt','.png'): z.write(f,f.relative_to(OUT))
                for d in (OUT/'cases').glob('*'):
                    for f in d.glob('*'):
                        if f.is_file() and f.suffix in ('.json','.csv','.txt','.log','.bas','.png','.npz'): z.write(f,f.relative_to(OUT))
            print('EXPORT:',archive)
        return
    if not args.confirm_template: p.error('Confirm original unsolved template closed and unchanged.')
    if args.mode=='sweep' and not args.mesh_checked: p.error('Inspect smoke M0/M1 mesh properties, solver accuracy and geometry before --mesh-checked.')
    if bw.template_hash(TEMPLATE)!=TEMPLATE_HASH: raise RuntimeError('Template hash mismatch; do not alter prior template.')
    lock=OUT/'RUNNING.lock'; fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    try:
        with os.fdopen(fd,'w') as f: f.write(str(os.getpid()))
        identity={'version':'D1.0','script_sha256':sha(__file__),'engine_sha256':ENGINE,'template_sha256':TEMPLATE_HASH,'matrix_sha256':MATRIX,'designs':{v:list(d) for v,d in DESIGNS.items()},'mesh_levels':{m:list(x) if x else None for m,x in LEVELS.items()},'references':{v:r['sha256'] for v,r in refs.items()},'solver_timeout_seconds':7200,'min_disk_GiB':8,'min_ram_GiB':2}
        bw.setup_run(OUT,identity)
        if args.mode=='smoke':
            r=run_case(a,refs,'V1','M0'); summarize(a); require_count(r)
            t=run_case(a,refs,'V1','M1'); summarize(a); require_count(t)
            if t['mesh_cells']<=r['mesh_cells']: raise RuntimeError('M1 did not increase mesh count. Inspect native mesh settings before proceeding.')
            bw.atomic_json(OUT/'smoke_pass.json',{'identity':identity,'M0_cells':r['mesh_cells'],'M1_cells':t['mesh_cells']})
            print('SMOKE PASSED (reference reproduced and cell count increased). GUI inspection still required.')
            print('M0 MODEL:',target(a,'V1','M0')/'model'); print('M1 MODEL:',target(a,'V1','M1')/'model')
        else:
            smoke=bw.load_json(OUT/'smoke_pass.json')
            if smoke['identity']!=identity: raise RuntimeError('Smoke identity mismatch.')
            for v in DESIGNS:
                last=None
                for m in LEVELS:
                    r=run_case(a,refs,v,m); summarize(a); require_count(r)
                    if last is not None and r['mesh_cells']<=last['mesh_cells']: raise RuntimeError(f'{v}/{m}: mesh count did not increase. Stop and inspect settings.')
                    last=r
            print('PHASE D1 RUN COMPLETE:',json.dumps(summarize(a),indent=2))
    finally: lock.unlink(missing_ok=True)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='_worker': sys.exit(worker(Path(sys.argv[2])))
    main()
