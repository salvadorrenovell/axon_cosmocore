"""MPI acceptance and fixed-work scaling with a dedicated coordinator."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import time
import uuid

import numpy as np
from .cluster_probe import geometry


def validate(records, minimum):
    workers = records[1:]
    if not workers or minimum < 1:
        raise ValueError('Missing workers or invalid node count')
    if len({r['node'] for r in workers}) < minimum:
        raise ValueError('Insufficient shared-memory domains among workers')
    if len({r['host'] for r in workers}) < minimum:
        raise ValueError('Insufficient distinct worker hosts')
    if len({r['runtime'] for r in records}) != 1:
        raise ValueError('Inconsistent software environment')
    if any(r['error'] for r in records):
        raise ValueError(str([r['error'] for r in records if r['error']]))


def collective(comm, function):
    try:
        value, error = function(), None
    except Exception as exc:
        value, error = None, f'{comm.rank}: {exc!r}'
    errors = [e for e in comm.allgather(error) if e]
    if errors:
        raise RuntimeError(str(errors))
    return value


def topology(comm, out, minimum):
    from mpi4py import MPI
    local = comm.Split_type(MPI.COMM_TYPE_SHARED,key=comm.rank)
    node = local.bcast(comm.rank if local.rank==0 else None,root=0)
    local.Free()
    token = comm.bcast(uuid.uuid4().hex if not comm.rank else None,root=0)
    def create():
        if not comm.rank:
            out.mkdir(parents=True)
            (out/'token').write_text(token)
    collective(comm,create)
    def register():
        import camb
        if (out/'token').read_text()!=token:
            raise ValueError('Output directory not shared')
        (out/f'rank-{comm.rank}').write_text(token)
        base = Path(__file__).resolve().parents[1]
        h = hashlib.sha256()
        for path in sorted(base.rglob('*.py')):
            h.update(path.relative_to(base).as_posix().encode())
            h.update(hashlib.sha256(path.read_bytes()).digest())
        return dict(rank=comm.rank,node=node,host=socket.gethostname(),pid=os.getpid(),
                    runtime=str((sys.version,camb.__version__,np.__version__,MPI.Get_library_version().strip(),h.hexdigest())),
                    error=None)
    records = comm.allgather(collective(comm,register))
    validate(records,minimum)
    def verify():
        if any((out/f'rank-{r}').read_text()!=token for r in range(comm.size)):
            raise ValueError('Cannot read every rank marker')
    collective(comm,verify)
    return records


def main():
    from mpi4py import MPI
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--min-nodes',type=int,default=1)
    parser.add_argument('--points',type=int,default=12)
    parser.add_argument('--repeats',type=int,default=3)
    args = parser.parse_args()
    comm = MPI.COMM_WORLD
    count = comm.size-1
    if count<1 or args.points<max(2,count) or args.repeats<1:
        parser.error('Invalid ranks, points or repeats')
    records = topology(comm,args.out,args.min_nodes)
    grid = np.linspace(65.,70.,args.points).tolist()
    collective(comm,lambda: geometry(grid[0]))
    sizes = list(dict.fromkeys([0,1,*[2**i for i in range(1,count.bit_length())],count]))
    times = {n:[] for n in sizes}
    errors = {n:0. for n in sizes}
    reference = None
    for repeat in range(args.repeats):
        for n in (sizes if repeat%2==0 else sizes[::-1]):
            comm.Barrier()
            start = time.perf_counter()
            def compute(n=n):
                if n==0:
                    indices = range(len(grid)) if comm.rank==0 else ()
                else:
                    indices = range(comm.rank-1,len(grid),n) if 1<=comm.rank<=n else ()
                return [(i,geometry(grid[i])[1]) for i in indices]
            parts = comm.gather(collective(comm,compute),root=0)
            def check(n=n,parts=parts,start=start,repeat=repeat):
                nonlocal reference
                if comm.rank:
                    return
                rows = sorted(pair for part in parts for pair in part)
                if [r[0] for r in rows]!=list(range(len(grid))):
                    raise ValueError('Missing or duplicated work')
                result = np.asarray([r[1] for r in rows])
                times[n].append(time.perf_counter()-start)
                if not np.isfinite(result).all():
                    raise ValueError('Nonfinite results')
                if reference is None:
                    reference = result
                np.testing.assert_allclose(result,reference,rtol=1e-10,atol=1e-9)
                errors[n] = max(errors[n],float(abs(result-reference).max()))
                print(n,repeat,times[n][-1],flush=True)
            collective(comm,check)
    if not comm.rank:
        baseline = np.median(times[0])
        runs = [dict(workers=n,seconds=times[n],median_s=np.median(times[n]),
                     speedup=baseline/np.median(times[n]),max_error=errors[n]) for n in sizes]
        report = dict(ranks=records,worker_hosts=len({r['host'] for r in records[1:]}),
                      points=len(grid),runs=runs,scope='warm CAMB geometry, DESI and binned Pantheon')
        (args.out/'benchmark.json').write_text(json.dumps(report,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
