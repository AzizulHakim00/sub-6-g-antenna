"""Stage-4 PDGS automation. Python 3.11 + numpy + matplotlib + CST 2025.
Use --help. The empty-pixel template MUST be manually verified in CST.
All EM runs use copies of that template, not reconstructed material commands.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, os, shutil, time, uuid
import subprocess, sys, traceback, ctypes
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
ROWS, COLS = 22, 38
D = ROWS * COLS
X0, X1, Y0, Y1, T = -9.4, 9.4, -1.1, 10.0, .035
DX, DY = (X1-X0)/COLS, (Y1-Y0)/ROWS
TARGETS = np.array([3.5, 5.8])
TREE = r'1D Results\S-Parameters\S1,1'
VERSION = '1.0'  # unchanged EM/optimization identity for legacy checkpoints
ENGINE_VERSION = '2.1'

def atomic_json(path, obj):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix(p.suffix+'.tmp')
    temp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding='utf-8')
    os.replace(temp, p)

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def read_matrix(path):
    a = np.loadtxt(path, delimiter=',', dtype=float, ndmin=2)
    if a.shape != (ROWS,COLS) or not np.isin(a, [0,1]).all():
        raise ValueError('Expected headerless 22 x 38 CSV containing only 0 or 1.')
    return a.astype(np.uint8).reshape(-1)

def write_matrix(path, a):
    np.savetxt(path, np.asarray(a).reshape(ROWS,COLS), fmt='%d', delimiter=',')

def pixel_key(a):
    return hashlib.sha256(np.asarray(a,dtype=np.uint8).tobytes()).hexdigest()

def template_hash(path):
    h = hashlib.sha256()
    side = path.with_suffix('')
    files = [path] + (sorted(p for p in side.rglob('*') if p.is_file()) if side.is_dir() else [])
    locks = [p for p in files if p.suffix.lower()=='.lok']
    if locks: raise RuntimeError(f'Template has a CST lock: {locks[0]}. Close only the template project; never remove a live lock.')
    for p in files:
        h.update(str(p.relative_to(path.parent)).encode())
        with p.open('rb') as f:
            for block in iter(lambda: f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()

def pixels_vba(a):
    a = np.asarray(a)
    if a.shape != (D,) or not np.isin(a,[0,1]).all(): raise ValueError('Invalid pixel vector.')
    blocks=[]
    for i in np.flatnonzero(a):
        r,c = divmod(int(i),COLS)
        x0,x1 = X0+c*DX, X0+(c+1)*DX
        y0,y1 = Y1-(r+1)*DY, Y1-r*DY
        blocks.append(f'''With Brick
.Reset
.Name "PX_R{r+1:02d}_C{c+1:02d}"
.Component "Pixels"
.Material "Copper_reconstruction"
.Xrange "{x0:.8f}", "{x1:.8f}"
.Yrange "{y0:.8f}", "{y1:.8f}"
.Zrange "{-T:.8f}", "0"
.Create
End With''')
    return blocks

def read_s11(project, run_id=0, diagnostic_dir=None):
    import cst.results
    pf = cst.results.ProjectFile(str(Path(project).resolve()))
    module = pf.get_3d()
    if TREE not in module.get_tree_items():
        raise RuntimeError(f'S11 tree item missing. Available items: {module.get_tree_items()}')
    item = module.get_result_item(TREE, run_id)
    f = np.asarray(item.get_xdata(), dtype=float)
    raw = np.asarray(item.get_ydata())
    if not np.iscomplexobj(raw):
        raise RuntimeError('Expected complex linear S11 from CST; refusing to treat real-only data as dB.')
    # Save raw samples before the quality gate, including rejected curves.
    try:
        return validate_curve(f, raw)
    except NonPassiveError as exc:
        if diagnostic_dir is not None:
            np.savez(Path(diagnostic_dir)/'raw_s11.npz', f=f, s=raw)
            save_curve(diagnostic_dir, f, raw)
            atomic_json(Path(diagnostic_dir)/'passivity_diagnostic.json', {
                'status':'invalid_not_scored','max_s11_db':exc.max_db,
                'frequency_GHz':exc.frequency,'threshold_db':0.2})
        raise

class NonPassiveError(ValueError):
    def __init__(self, f, s):
        k=int(np.argmax(np.abs(s)))
        self.max_db=float(db(s[k])); self.frequency=float(f[k])
        super().__init__(f'S11 exceeds +0.2 dB; inspect solver convergence/passivity. Peak {self.max_db:.6f} dB at {self.frequency:.6f} GHz.')

def validate_curve(f,s):
    f,s = np.asarray(f,float), np.asarray(s,complex)
    if f.ndim!=1 or s.shape!=f.shape or len(f)<3 or not np.isfinite(f).all() or not np.isfinite(s).all():
        raise ValueError('Invalid or missing S11 samples.')
    order=np.argsort(f); f,s=f[order],s[order]
    if np.any(np.diff(f)<=0): raise ValueError('Duplicate frequency points.')
    if f[0]>3.01 or f[-1]<11.99: raise ValueError(f'Expected 3–12 GHz sweep, got {f[0]}–{f[-1]}. Check frequency units and sweep.')
    for t in TARGETS:
        k=np.searchsorted(f,t)
        if k<1 or k>=len(f) or f[k]-f[k-1]>.05: raise ValueError(f'Frequency sampling too coarse near {t} GHz.')
    if np.max(np.abs(s))>10**(.2/20): raise NonPassiveError(f,s)
    return f,s

def db(s): return 20*np.log10(np.maximum(np.abs(s),1e-15))

def metrics(f,s):
    f,s=validate_curve(f,s)
    # Interpolate complex S11, not already logarithmic magnitudes.
    at=np.interp(TARGETS,f,s.real)+1j*np.interp(TARGETS,f,s.imag)
    a,b=map(float,db(at))
    return {'s11_3p5_db':a,'s11_5p8_db':b,'fitness':max(a,b),'both_below_minus10':bool(max(a,b)<=-10)}

def save_curve(folder,f,s):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    np.savetxt(folder/'s11.csv',np.column_stack((f,s.real,s.imag,db(s))),delimiter=',',header='frequency_GHz,S11_real,S11_imag,S11_dB',comments='')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8,4.5)); ax.plot(f,db(s),label='S11')
    ax.axhline(-10,ls='--',color='gray');
    for t in TARGETS: ax.axvline(t,ls=':',color='gray')
    ax.set(xlabel='Frequency (GHz)',ylabel='S11 (dB)',xlim=(3,12)); ax.grid(alpha=.25); fig.tight_layout()
    fig.savefig(folder/'s11.png',dpi=160); plt.close(fig)

def synthetic(a):
    # Test-only mathematical curve, NOT an antenna model or EM simulation.
    f=np.linspace(3,12,1001); x=np.asarray(a,float)
    d1=3+18*x[:D//2].mean(); d2=3+18*x[D//2:].mean()
    magdb=-.2-d1*np.exp(-((f-3.5)/.11)**2)-d2*np.exp(-((f-5.8)/.13)**2)
    return f,10**(magdb/20)*np.exp(1j*.1*f)

class DirectCSTBackend:
    def __init__(self, template): self.template=Path(template).resolve()
    def solve(self,a,folder):
        import cst.interface
        # Make an independent copy of the unsolved, empty-pixel template and sidecar.
        model_dir=folder/'model'; model_dir.mkdir()
        path=model_dir/self.template.name
        shutil.copy2(self.template,path)
        side=self.template.with_suffix('')
        if side.is_dir(): shutil.copytree(side,path.with_suffix(''))
        # Refuse pre-existing S11 when the Results API can inspect the unsolved copy.
        # Some CST versions cannot open a project with no results: that is expected.
        import cst.results
        try:
            pf=cst.results.ProjectFile(str(path)); tree=pf.get_3d().get_tree_items(); del pf
        except Exception as exc:
            print('Unsolved-template result inspection unavailable:',exc,flush=True)
        else:
            if TREE in tree: raise RuntimeError('Template contains S11 results. Delete results in the TEMPLATE copy before running.')
        de=cst.interface.DesignEnvironment(); p=None
        try:
            p=de.open_project(str(path))
            blocks=pixels_vba(a)
            (folder/'pixels_history.txt').write_text('\n\n'.join(blocks),encoding='utf-8')
            # Small batches limit VBA history size. Only present cells are created.
            for j in range(0,len(blocks),32):
                p.model3d.add_to_history(f'PDG pixels {j+1}-{min(j+32,len(blocks))}', '\n'.join(blocks[j:j+32]))
            p.save()
            print(f'Running CST: {int(np.sum(a))} copper pixels; {path}',flush=True)
            status=p.model3d.run_solver()
            if status is False: raise RuntimeError('CST run_solver returned failure.')
            p.save()
        finally:
            original_error = sys.exc_info()[0] is not None
            cleanup_errors=[]
            for obj in (p,de):
                if obj is not None:
                    try: obj.close()
                    except Exception as exc: cleanup_errors.append(str(exc))
            if cleanup_errors:
                print('CST cleanup errors:',cleanup_errors,flush=True)
                if not original_error: raise RuntimeError('CST session cleanup failed: '+ '; '.join(cleanup_errors))
        return read_s11(path, diagnostic_dir=folder)


class CandidateError(RuntimeError):
    def __init__(self,message,retryable=False):
        super().__init__(message); self.retryable=retryable

def is_nonpassive_error(exc):
    return isinstance(exc, NonPassiveError) or (isinstance(exc, CandidateError) and str(exc).startswith("NonPassiveError: S11 exceeds +0.2 dB;"))

def retryable_error(message):
    t=message.lower()
    # Only bounded retries for solver/session failures, not invalid input or stale results.
    return any(x in t for x in ('qqacis','not enough memory','pre-conditioner',
        'adaptive port meshing failed','port mode broadband calculation failed',
        'error in calculating solver matrix','designenvironmentstartuperror',
        'failed to start the de','process with pid:', 'terminated on unknown error',
        'cst session cleanup failed','cst worker timed out','cst worker exited unexpectedly',
        'run_solver returned failure'))

def available_ram_gb():
    if os.name=='nt':
        class MemoryStatus(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),
                *[(n,ctypes.c_ulonglong) for n in ('total_phys','avail_phys','total_page','avail_page','total_virtual','avail_virtual','avail_extended')]]
        m=MemoryStatus(); m.length=ctypes.sizeof(m)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            raise OSError('GlobalMemoryStatusEx failed')
        return m.avail_phys/2**30
    if sys.platform.startswith('linux'):
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'): return int(line.split()[1])/2**20
    return None

def wait_resources(folder,min_ram,min_disk,wait_seconds):
    deadline=time.monotonic()+wait_seconds
    while True:
        ram=available_ram_gb(); disk=shutil.disk_usage(folder).free/2**30
        system_disk=shutil.disk_usage(Path(os.environ.get('SystemDrive','C:')+'\\') if os.name=='nt' else folder).free/2**30
        print(f'Resources: RAM {ram:.2f} GiB available; output disk {disk:.2f} GiB; system disk {system_disk:.2f} GiB' if ram is not None else f'Resources: RAM unknown; disk {disk:.2f} GiB',flush=True)
        if (ram is None or ram>=min_ram) and min(disk,system_disk)>=min_disk: return
        if time.monotonic()>=deadline:
            raise CandidateError('Resource guard: insufficient available RAM or disk space. Free resources and resume the same command. No candidate scored.')
        time.sleep(min(10,max(0,deadline-time.monotonic())))

def attach_windows_job(proc):
    # The child waits for permission on stdin. Assign it before CST is started.
    import win32api, win32job
    job=win32job.CreateJobObject(None,'')
    try:
        info=win32job.QueryInformationJobObject(job,win32job.JobObjectExtendedLimitInformation)
        info['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job,win32job.JobObjectExtendedLimitInformation,info)
        handle=win32api.OpenProcess(0x0100|0x0001,False,proc.pid)  # SET_QUOTA | TERMINATE
        try: win32job.AssignProcessToJobObject(job,handle)
        finally: handle.Close()
        return job
    except BaseException:
        job.Close(); raise

def worker_main(template,folder):
    # Internal command. Do not launch CST before the parent has installed its job guard.
    if sys.stdin.readline().strip()!='START': return 3
    try:
        a=read_matrix(folder/'pixel_matrix.csv')
        f,s=DirectCSTBackend(template).solve(a,folder)
        np.savez(folder/'worker_s11.npz',f=f,s=s)
        return 0
    except Exception as exc:
        atomic_json(folder/'worker_error.json',{'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()})
        traceback.print_exc(); return 1

class CSTBackend:
    def __init__(self,template,timeout=1200,min_ram=2.,min_disk=5.,resource_wait=120):
        self.template=Path(template).resolve(); self.timeout=timeout
        self.min_ram=min_ram; self.min_disk=min_disk; self.resource_wait=resource_wait
    def solve(self,a,folder):
        wait_resources(folder,self.min_ram,self.min_disk,self.resource_wait)
        cmd=[sys.executable,str(Path(__file__).resolve()),'_worker',str(self.template),str(folder.resolve())]
        print(f'Running isolated CST worker: {int(a.sum())} copper pixels; {folder}',flush=True)
        job=None; proc=None
        with (folder/'worker.log').open('w',encoding='utf-8') as log:
            try:
                proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,
                    text=True,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=='nt' else 0)
                if os.name=='nt':
                    try: job=attach_windows_job(proc)
                    except Exception as exc:
                        raise CandidateError('Could not create isolated Windows job for CST worker (pywin32 required). No CST simulation started: '+str(exc)) from exc
                proc.stdin.write('START\n'); proc.stdin.flush(); proc.stdin.close()
                try: code=proc.wait(timeout=self.timeout)
                except subprocess.TimeoutExpired as exc:
                    raise CandidateError(f'CST worker timed out after {self.timeout} seconds',True) from exc
            finally:
                # On Windows this terminates only processes belonging to this worker's job.
                # It does not enumerate/kill unrelated CST sessions or license services.
                if job is not None: job.Close()
                if proc is not None:
                    if proc.poll() is None: proc.kill()
                    proc.wait()
        if code!=0:
            ep=folder/'worker_error.json'
            if ep.exists():
                e=load_json(ep); msg=e['type']+': '+e['message']
            else: msg=f'CST worker exited unexpectedly (exit {code}); see worker.log'
            raise CandidateError(msg,retryable_error(msg))
        with np.load(folder/'worker_s11.npz',allow_pickle=False) as z:
            return validate_curve(z['f'],z['s'])

class Evaluator:
    def __init__(self, out, backend, keep_all=False, retries=2, retry_delay=20, reject_nonpassive=False):
        self.out=Path(out); self.backend=backend; self.keep_all=keep_all
        self.retries=retries; self.retry_delay=retry_delay; self.reject_nonpassive=reject_nonpassive
        (self.out/'evaluations').mkdir(parents=True,exist_ok=True)
    def record_best(self,target,m):
        best_file=self.out/'best.json'; best=load_json(best_file) if best_file.exists() else None
        if best is None or m['fitness']<best['fitness'] or m['key']==best['key']:
            for name in ['pixel_matrix.csv','s11.csv','s11.png']:
                shutil.copy2(target/name,self.out/('best_'+name))
            atomic_json(best_file,m)
    def evaluate(self,a):
        key=pixel_key(a); target=self.out/'evaluations'/key
        if (target/'metrics.json').exists():
            m=load_json(target/'metrics.json'); self.record_best(target,m)
            print('Cache hit',key[:12],m['fitness'],flush=True); return m
        rejected=target.with_name(key+'.rejected.json')
        if rejected.exists():
            if not self.reject_nonpassive:
                raise RuntimeError('Previously rejected nonpassive matrix encountered; use --reject-nonpassive to continue the same policy.')
            print('Rejected-cache hit',key[:12],'; no fitness assigned',flush=True)
            return None
        # Each retry has a new independent project and never reuses partial results.
        nonpassive_count=0
        for retry in range(self.retries+1):
            attempt=self.out/'evaluations'/f'{key}.attempt-{uuid.uuid4().hex[:8]}'
            attempt.mkdir(); write_matrix(attempt/'pixel_matrix.csv',a)
            start=time.time()
            try:
                f,s=self.backend.solve(a,attempt) if self.backend else synthetic(a)
                m=metrics(f,s); m.update(key=key,metal_cells=int(a.sum()),seconds=round(time.time()-start,2),synthetic=self.backend is None)
                save_curve(attempt,f,s)
                atomic_json(attempt/'metrics.json',m)
                attempt.rename(target)
            except BaseException as exc:
                info={'key':key,'attempt':str(attempt),'attempt_number':retry+1,'type':type(exc).__name__,
                      'message':str(exc),'seconds':round(time.time()-start,2),'timestamp':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                      'retryable':isinstance(exc,CandidateError) and exc.retryable}
                atomic_json(attempt/'failure.json',info)
                with (self.out/'failures.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(info)+'\n')
                print(f'Candidate stopped: {exc}. Inspect {attempt}. No artificial fitness assigned.',flush=True)
                if self.reject_nonpassive and is_nonpassive_error(exc):
                    nonpassive_count+=1
                    if nonpassive_count>=2:
                        # Require two passivity failures with fresh projects in this invocation.
                        # No fake S11, no score, no personal/global best update.
                        atomic_json(rejected,dict(key=key,status='rejected_numerically_invalid',
                            reason=str(exc),last_attempt=str(attempt),metal_cells=int(a.sum()),
                            passivity_failures=nonpassive_count,fitness=None))
                        print('Rejected nonpassive candidate after two fresh failures; continuing without a fitness value.',flush=True)
                        return None
                    if retry<self.retries:
                        print('Retrying nonpassive curve once in a fresh project.',flush=True)
                        time.sleep(self.retry_delay); continue
                    # No skip after a single passivity failure or if retry budget is exhausted.
                    raise
                if info['retryable'] and retry<self.retries:
                    print(f'Retry {retry+1}/{self.retries} in {self.retry_delay} seconds; same matrix, fresh project.',flush=True)
                    time.sleep(self.retry_delay); continue
                raise
            self.record_best(target,m)
            best=load_json(self.out/'best.json')
            if best['key']!=key and not self.keep_all and (target/'model').is_dir():
                try: shutil.rmtree(target/'model')
                except OSError as exc: print('Could not remove non-best model (data preserved):',exc,flush=True)
            print(f"S11: {m['s11_3p5_db']:.3f}, {m['s11_5p8_db']:.3f} dB | fitness {m['fitness']:.3f}",flush=True)
            return m

def init_swarm(baseline,n,rng):
    x=rng.integers(0,2,size=(n,D),dtype=np.uint8); x[0]=baseline
    for j in range(1,min(n,4)):
        x[j]=baseline ^ (rng.random(D)<(.03+.04*j)).astype(np.uint8)
    return x,np.zeros((n,D)),x.copy(),np.full(n,np.inf)

def advance(x,v,p,pf,iteration,iters,rng):
    g=p[int(np.argmin(pf))].astype(float)
    w=.9-.5*iteration/max(iters-1,1)
    xf=x.astype(float)
    # A particle without a valid personal best has no cognitive attractor.
    cognitive=(p.astype(float)-xf)*np.isfinite(pf)[:,None]
    v=np.clip(w*v+2*rng.random(x.shape)*cognitive+2*rng.random(x.shape)*(g-xf),-6,6)
    x=x ^ (rng.random(x.shape)<np.abs(np.tanh(v))).astype(np.uint8)
    # The best particle may remain stationary: standard V-shaped bit-flip behavior.
    return x,v

def run_swarm(ev,baseline,n,iters,seed):
    cp=ev.out/'checkpoint.json'; rng=np.random.default_rng(seed)
    if cp.exists():
        q=load_json(cp); x=np.array(q['x'],np.uint8); v=np.array(q['v'],float); p=np.array(q['p'],np.uint8)
        pf=np.array([np.inf if z is None else z for z in q['pf']],float); start=q['next_iteration']; first=q.get('next_particle',0); rng.bit_generator.state=q['rng']; log=q['log']
    else: x,v,p,pf=init_swarm(baseline,n,rng); start=0; first=0; log=[]
    if x.shape!=(n,D) or p.shape!=(n,D) or v.shape!=(n,D) or pf.shape!=(n,) or not 0<=start<=iters or not 0<=first<=n:
        raise RuntimeError('Invalid checkpoint dimensions or cursor; preserve files and inspect.')
    def checkpoint(i,j):
        atomic_json(cp,dict(x=x.tolist(),v=v.tolist(),p=p.tolist(),pf=[float(z) if np.isfinite(z) else None for z in pf],next_iteration=i,next_particle=j,rng=rng.bit_generator.state,log=log))
    for i in range(start,iters):
        for j in range(first if i==start else 0,n):
            print(f'Iteration {i+1}/{iters}, particle {j+1}/{n}',flush=True)
            m=ev.evaluate(x[j])
            if m is not None:
                val=m['fitness']
                if val<pf[j]: p[j]=x[j].copy(); pf[j]=val
            checkpoint(i,j+1)
        if not np.isfinite(pf).any():
            raise RuntimeError('No valid personal/global best exists; diagnose solver before continuing.')
        log.append({'iteration':i+1,'global_best_db':float(np.min(pf))})
        if i+1<iters: x,v=advance(x,v,p,pf,i,iters,rng)
        checkpoint(i+1,0)
        with (ev.out/'convergence.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=['iteration','global_best_db']); writer.writeheader(); writer.writerows(log)
    with (ev.out/'convergence.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['iteration','global_best_db']); writer.writeheader(); writer.writerows(log)
    return load_json(ev.out/'best.json')

def setup_run(out,config):
    out.mkdir(parents=True,exist_ok=True); m=out/'run_config.json'
    if m.exists() and load_json(m)!=config: raise RuntimeError('Run configuration changed. Use a NEW --out folder; old cache cannot be reused.')
    atomic_json(m,config)

def selftest(out):
    if out.exists(): raise RuntimeError('Choose a new selftest folder.')
    rng=np.random.default_rng(42); a=rng.integers(0,2,size=D,dtype=np.uint8)
    assert len(pixels_vba(np.ones(D,dtype=np.uint8)))==836
    assert len(pixels_vba(np.zeros(D,dtype=np.uint8)))==0
    blocks=pixels_vba(np.ones(D,dtype=np.uint8)); assert 'PX_R01_C01' in blocks[0] and 'PX_R22_C38' in blocks[-1]
    assert '"-9.40000000"' in blocks[0] and '"10.00000000"' in blocks[0]
    assert '"9.40000000"' in blocks[-1] and '"-1.10000000"' in blocks[-1]
    ev=Evaluator(out,None); best=run_swarm(ev,a,3,2,42); again=run_swarm(ev,a,3,2,42); assert best==again
    assert np.array_equal(read_matrix(out/'best_pixel_matrix.csv'),read_matrix(out/'evaluations'/best['key']/'pixel_matrix.csv'))
    print('SELFTEST PASSED: synthetic only; CST NOT run.',flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__); sub=ap.add_subparsers(dest='cmd',required=True)
    x=sub.add_parser('extract'); x.add_argument('--project',type=Path,required=True); x.add_argument('--out',type=Path,default=ROOT/'baseline_export'); x.add_argument('--run-id',type=int,default=0)
    x=sub.add_parser('selftest'); x.add_argument('--out',type=Path,default=ROOT/'selftest_results')
    for mode in ['smoke','pilot','full']:
        x=sub.add_parser(mode); x.add_argument('--template',type=Path,default=ROOT/'PDG836_Template.cst'); x.add_argument('--matrix',type=Path,default=ROOT/'baseline_matrix.csv'); x.add_argument('--out',type=Path,default=ROOT/'runs'/mode); x.add_argument('--seed',type=int,default=42); x.add_argument('--keep-projects',action='store_true'); x.add_argument('--confirm-template',action='store_true',help='Confirm no Pixels, no results, correct geometry/materials/solver/50 ohm settings.');
        if mode=='full': x.add_argument('--pilot-out',type=Path,default=ROOT/'runs'/'pilot'); x.add_argument('--mesh-validated',action='store_true')
        if mode!='smoke': x.add_argument('--reject-nonpassive',action='store_true',help='After two fresh nonpassive failures, reject the matrix without fitness and continue. Other failures still stop.')
        x.add_argument('--retries',type=int,default=2); x.add_argument('--retry-delay',type=float,default=20); x.add_argument('--timeout',type=int,default=1200,help='Per-candidate worker timeout in seconds'); x.add_argument('--min-ram-gb',type=float,default=2); x.add_argument('--min-disk-gb',type=float,default=5); x.add_argument('--resource-wait',type=int,default=120)
    a=ap.parse_args()
    if a.cmd=='selftest': selftest(a.out.resolve()); return
    if a.cmd=='extract':
        f,s=read_s11(a.project,a.run_id); save_curve(a.out,f,s); m=metrics(f,s); atomic_json(a.out/'metrics.json',m); print(json.dumps(m,indent=2)); return
    if a.retries<0 or a.retry_delay<0 or a.timeout<=0 or a.min_ram_gb<0 or a.min_disk_gb<0 or a.resource_wait<0: ap.error('Invalid retry/resource settings.')
    if not a.confirm_template: ap.error('First verify the empty template in CST, then use --confirm-template.')
    template=a.template.resolve(); baseline=read_matrix(a.matrix); out=a.out.resolve()
    if not template.is_file(): ap.error(f'Template not found: {template}')
    ident=dict(version=VERSION,template_sha256=template_hash(template),baseline_key=pixel_key(baseline),seed=a.seed,mode=a.cmd,objective='minimize worst exact target S11 dB',targets=TARGETS.tolist(),keep_projects=a.keep_projects)
    n,iters={'smoke':(1,1),'pilot':(3,2),'full':(13,100)}[a.cmd]
    ident.update(particles=n,iterations=iters)
    if a.cmd=='full':
        if not a.mesh_validated: ap.error('Full run requires --mesh-validated after checking convergence on representative layouts.')
        pilot=a.pilot_out.resolve(); q=load_json(pilot/'run_config.json'); ck=load_json(pilot/'checkpoint.json')
        if q.get('mode')!='pilot' or any(q.get(k)!=ident[k] for k in ('version','template_sha256','baseline_key','objective','targets')) or ck.get('next_iteration')!=q.get('iterations'):
            ap.error('Complete a pilot with the same template and baseline matrix first.')
    setup_run(out,ident)
    reject=getattr(a,'reject_nonpassive',False)
    if not reject and (out/'evaluations').is_dir() and any((out/'evaluations').glob('*.rejected.json')):
        ap.error('This run already contains rejected matrices. Resume with --reject-nonpassive.')
    # Lock protects the same run directory against accidental parallel invocations.
    lock=out/'RUNNING.lock'
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError: raise RuntimeError(f'{lock} exists. If no optimizer is running, remove the stale lock manually.')
    with os.fdopen(fd,'w') as f: f.write(str(os.getpid()))
    try:
        print(f'PDG836 reliability engine {ENGINE_VERSION}; max attempts per candidate: {a.retries+1}',flush=True)
        if reject:
            print('Nonpassive policy: two fresh failures required; rejected matrices get no fitness.',flush=True)
            with (out/'policy_history.jsonl').open('a',encoding='utf-8') as f:
                f.write(json.dumps({'engine':ENGINE_VERSION,'policy':'reject repeated nonpassive matrices, no fitness','timestamp':time.strftime('%Y-%m-%dT%H:%M:%S%z')})+'\n')
        ev=Evaluator(out,CSTBackend(template,a.timeout,a.min_ram_gb,a.min_disk_gb,a.resource_wait),a.keep_projects or a.cmd=='smoke',a.retries,a.retry_delay,reject)
        best=ev.evaluate(baseline) if a.cmd=='smoke' else run_swarm(ev,baseline,n,iters,a.seed)
        print('BEST:',json.dumps(best,indent=2)); print('Best CST project directory:',out/'evaluations'/best['key']/'model')
    finally: lock.unlink(missing_ok=True)

if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='_worker': sys.exit(worker_main(Path(sys.argv[2]),Path(sys.argv[3])))
    main()
