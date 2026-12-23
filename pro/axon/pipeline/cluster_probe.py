"""Compare ordered CAMB geometry evaluations across a real worker pool."""
import argparse,json,os,socket
import numpy as np
from .parallel import execution


def geometry(h0):
    from axon.core.dual import solve
    from axon.config import AxonConfig
    from axon.data.probes import select
    cfg=AxonConfig(sn_sample='binned')
    blocks=[select(cfg,key) for key in ('bao','snia')]
    z=np.concatenate([b.z for b in blocks])
    b=solve(cfg,dict(H0=h0,Om=.315,Obh2=.0224),z,engine='camb')
    return (socket.gethostname(),os.getpid()),[h0,b.get_rs_drag(),*[-2*obs.loglike(b) for obs in blocks]]


def main():
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--mpi',action='store_true')
    group.add_argument('--workers',type=int)
    args=parser.parse_args()
    with execution(args,None) as pool:
        if pool is None:
            return
        grid=np.linspace(65.,70.,max(12,3*pool.info['workers'])).tolist()
        pairs=list(pool.executor.map(geometry,grid))
        serial=np.asarray([geometry(h)[1] for h in grid])
        parallel=np.asarray([p[1] for p in pairs])
        if not np.isfinite(parallel).all():
            raise ValueError('Non-finite probe')
        np.testing.assert_allclose(parallel,serial,rtol=1.e-10,atol=1.e-9)
        active=sorted({p[0] for p in pairs})
        print(json.dumps(dict(mode=pool.info['mode'],requested=pool.info['workers'],
            active=active,points=len(grid),max_abs_error=float(abs(parallel-serial).max()),
            scope='CAMB, DESI and binned Pantheon only')))
        if len(active)!=pool.info['workers']:
            raise RuntimeError('Not all workers observed. Check deployment and repeat.')


if __name__=='__main__':
    main()