"""Four independent Precision ensembles. Defaults to one checkpoint per invocation."""
import os,sys,time,json,subprocess,argparse,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','CLIPY_NOJAX'):
    os.environ[key]='1'
from axon.gui.precision_jobs import design,components,inspect_run,ROOT
SEEDS=(201731,482063,715109,904321)

def job(seed):
    return design('LCDM',True,dict(walkers=16,steps=5000,burn=1000,block=4,seed=seed))

def execute(args,seed):
    cfg=job(seed)
    dest=args.out/str(seed)
    dest.mkdir(exist_ok=True,parents=True)
    spec=dest/'design.json'
    if spec.exists():
        if json.loads(spec.read_bytes())!=cfg:
            raise ValueError('Different design')
    else:
        spec.write_text(json.dumps(cfg,indent=2))
    checkpoints=[]
    for path in dest.glob('part-*/precision-*/chain.h5'):
        meta,end,*_=inspect_run(path.parent)
        if meta['identity']['job']!=cfg:
            raise ValueError('Foreign checkpoint')
        checkpoints.append((end,path))
    start,src=max(checkpoints,default=(0,None))
    if start==cfg['steps']:
        return dict(seed=seed,end=start,path=str(src))
    part=Path(tempfile.mkdtemp(prefix=f'part-{start:05d}-',dir=dest))
    checks,paths=components(args.data)
    cmd=[sys.executable,'-u',str(ROOT/'axon_cli.py'),'--precision','full','--model','LCDM',
         '--planck-backend','clipy','--checks',str(checks),'--joint',str(spec),'--out',str(part)]
    for p in paths: cmd+=['--clik-file',str(p)]
    if src: cmd+=['--resume',str(src)]
    if args.workers: cmd+=['--workers',str(args.workers)]
    stop=part/'pause'
    if not args.continuous: stop.touch()
    cmd+=['--stop-file',str(stop)]
    begin=time.monotonic()
    with (part/'log.txt').open('w') as log:
        proc=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    paths=list(part.glob('precision-*/chain.h5'))
    if len(paths)!=1:
        raise RuntimeError(f'No checkpoint: {part}')
    path=paths[0]
    meta,end,*_=inspect_run(path.parent)
    if not (end>start and (meta['status']=='complete' and proc.returncode==0 or
            meta['status']=='interrupted' and stop.exists())):
        raise RuntimeError(f'Unexpected exit: {part}')
    result=dict(seed=seed,start=start,end=end,seconds=time.monotonic()-begin,path=str(path))
    (part/'result.json').write_text(json.dumps(result,indent=2))
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--data',type=Path,default=ROOT/'.local-data')
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--parallel',type=int,default=4,choices=range(1,5))
    parser.add_argument('--continuous',action='store_true')
    a=parser.parse_args()
    a.out=a.out.resolve()
    a.data=a.data.resolve()
    components(a.data)
    with ThreadPoolExecutor(a.parallel) as pool:
        results=list(pool.map(lambda seed:execute(a,seed),SEEDS))
    print(json.dumps(results,indent=2))
    if all(r['end']==5000 for r in results):
        from axon.stats.run_review import review
        result=review([Path(r['path']).parent for r in results])
        (a.out/'diagnostics.json').write_text(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':
    main()
