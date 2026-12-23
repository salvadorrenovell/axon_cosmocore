"""Consult, resume or pause the low-load local Planck queue on Windows."""
import argparse,msvcrt,json
from pathlib import Path
import h5py
from planck20 import SEEDS

def active(root):
    with (root/'queue.lock').open('a+b') as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            return True
        return False

def status(root):
    steps={}
    for seed in SEEDS:
        ends=[]
        for path in (root/str(seed)).glob('part-*/precision-*/chain.h5'):
            # Read a local snapshot without blocking the writer's atomic rename.
            from io import BytesIO
            with h5py.File(BytesIO(path.read_bytes()),'r') as h:
                ends.append(int(h.attrs['committed']))
        steps[seed]=max(ends,default=0)
    return dict(queue_active=active(root),steps=steps,planned_per_replica=5000,
                retained_per_replica={k:max(0,n-1000) for k,n in steps.items()})

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['status','pause','resume'],default='status',nargs='?')
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]/'work'/'planck20')
    args=parser.parse_args()
    root=args.root.resolve(strict=True)
    flag=root/'pause-all'
    if args.action=='pause':
        flag.touch()
        for seed in SEEDS:
            for d in (root/str(seed)).glob('part-*'):
                if (d/'log.txt').exists() and not (d/'result.json').exists():
                    (d/'pause').touch()
    if args.action=='resume':
        if active(root):
            raise SystemExit('AXON queue already active')
        from queue20 import main as run
        flag.unlink(missing_ok=True)
        run(root)
    print(json.dumps(status(root),indent=2))

if __name__=='__main__':
    main()