"""An ordered process map keeps CAMB state isolated and the chain in the parent."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context


def initialize(cfg,blocks):
    global worker
    from .runner import AxonRunner
    worker=AxonRunner(cfg,blocks)
    worker.load_data()


def score(x):
    v=worker.evaluate(x)
    return v,worker.derived.pop(tuple(x),None)


class OrderedPool:
    def __init__(self,runner):
        self.runner=runner
        self.n=runner.cfg.sampler.n_threads
        self.pool=ProcessPoolExecutor(max_workers=self.n,mp_context=get_context('spawn'),
            initializer=initialize,initargs=(runner.cfg,{b.kind:b for b in runner.likelihoods}))

    def map(self,unused,points):
        xs=list(points)
        values=[]
        for i in range(0,len(xs),self.n):
            if self.runner.stop.is_set():
                raise InterruptedError('Cancelled')
            group=xs[i:i+self.n]
            for x,(v,derived) in zip(group,self.pool.map(score,group)):
                if derived is not None:
                    self.runner.derived[tuple(x)]=derived
                values.append(v)
        return values

    def close(self):
        self.pool.shutdown(wait=True,cancel_futures=True)
