"""Read-only CST adaptive evidence export; never starts CST or changes a project."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import zipfile
from datetime import datetime
import numpy as np


def export(module, out, bw):
    paths = list(module.get_tree_items())
    selected = [p for p in paths if any(k in p.lower() for k in ('adaptive mesh', 'mesh pass', 's-parameters\\s1,1', 'reference impedance', '\\energy', 'port information'))]
    manifest = {'tree_items': paths, 'entries': [], 'errors': [],
                'note': 'Run IDs are not assumed to be mesh-pass numbers. Solver completion and actual mesh settings require native evidence.'}
    for i, path in enumerate(selected):
        try:
            ids = list(module.get_run_ids(path))
        except Exception as exc:
            manifest['errors'].append({'path':path, 'error':str(exc), 'note':'Trying current run only'})
            ids = [0]
        for rid in ids:
            row = {'path':path, 'run_id':int(rid)}
            manifest['entries'].append(row)
            try:
                item = module.get_result_item(path, int(rid))
                y = np.atleast_1d(np.asarray(item.get_ydata(), dtype=complex))
                try:
                    x = np.atleast_1d(np.asarray(item.get_xdata(), dtype=float))
                except Exception:
                    if y.size != 1: raise
                    x = np.array([0.]); row['x_note'] = 'Scalar result; x=0 is a placeholder.'
                if x.ndim != 1 or y.ndim != 1 or x.shape != y.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
                    raise ValueError('Unexpected result shape or nonfinite sample')
                name = f'item_{i:03d}_run_{int(rid)}.csv'
                np.savetxt(out/name, np.column_stack((x,y.real,y.imag)), delimiter=',', header='x,y_real,y_imag', comments='')
                row.update(file=name, samples=len(x), sha256=hashlib.sha256((out/name).read_bytes()).hexdigest())
                for meth in ('get_title','get_xlabel','get_ylabel'):
                    try: row[meth] = str(getattr(item,meth)())
                    except Exception: pass
                if 's1,1' in path.lower() and np.iscomplexobj(np.asarray(item.get_ydata())):
                    try:
                        f,s = bw.validate_curve(x,y)
                        sub = out/f's11_{i:03d}_run_{int(rid)}'
                        bw.save_curve(sub,f,s)
                        row['metrics'] = bw.metrics(f,s)
                        row['curve_folder'] = sub.name
                    except Exception as exc:
                        row['metric_error'] = str(exc)
                print(f'EXPORTED {path} | run {rid} | {len(x)} samples', flush=True)
            except Exception as exc:
                row['error'] = str(exc)
                print(f'UNAVAILABLE {path} | run {rid}: {exc}', flush=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,required=True)
    args=parser.parse_args()
    import bandwidth_optimizer as bw
    import cst.results
    p=args.project.resolve(strict=True)
    if p.suffix.lower()!='.cst': raise ValueError('Select a saved .cst project')
    out=Path(__file__).resolve().parent/'runs'/('d1b_audit_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    out.mkdir(parents=True)
    pf=cst.results.ProjectFile(str(p))
    manifest=export(pf.get_3d(),out,bw)
    manifest['source_project']=str(p)
    manifest['project_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    del pf
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    archive=out.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in out.rglob('*'):
            if f.is_file(): z.write(f,f.relative_to(out))
    n=sum('file' in r for r in manifest['entries'])
    print(f'EXPORTED {n} result items. ZIP: {archive}',flush=True)
    print('No solver run. Check manifest for unavailable entries. Mesh pass identity and termination must be verified in CST.')
    if not n: raise SystemExit(2)

if __name__=='__main__': main()
