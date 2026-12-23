"""One coordinator, independent worker-local likelihoods, ordered results."""
import json
import multiprocessing
import os
import signal
import socket
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path


def load_inputs(spec):
    from .precision import load_clik
    from .joint import checked
    paths,check_path,design,model,backend=spec
    checks=Path(check_path)
    likelihoods=load_clik(paths,backend)
    controls=checked(paths,likelihoods,json.loads(checks.read_text('utf8')),checks.parent)
    job=json.loads(Path(design).read_text('utf8'))
    return job,model,likelihoods,controls


@lru_cache(maxsize=1)
def _target(spec,fingerprint):
    from .joint import prepare
    evaluate,_,actual,_=prepare(*load_inputs(spec))
    if actual!=fingerprint:
        raise ValueError('Worker configuration or data mismatch')
    return evaluate


def evaluate(task):
    spec,fingerprint,x=task
    return (socket.gethostname(),os.getpid()),_target(spec,fingerprint)(x)


class OrderedPool:
    """emcee supplies a local closure. Workers rebuild it from verified inputs."""
    def __init__(self,executor,spec,mode,count):
        self.executor=executor
        self.spec=spec
        self.info=dict(mode=mode,workers=count,active=[],evaluations=0)
        self.fingerprint=None

    def bind(self,fingerprint):
        self.fingerprint=fingerprint

    def map(self,fun,positions):
        if not self.fingerprint:
            raise RuntimeError('Unbound pool')
        tasks=[(self.spec,self.fingerprint,x) for x in positions]
        result=[]
        for worker,value in self.executor.map(evaluate,tasks):
            if worker not in self.info['active']:
                self.info['active'].append(worker)
            self.info['evaluations']+=1
            result.append(value)
        if len(result)!=len(tasks):
            raise RuntimeError('Missing evaluation')
        return result


@contextmanager
def execution(args,spec):
    if args.mpi:
        try:
            from mpi4py import MPI
            from mpi4py.futures import MPICommExecutor
        except (ImportError,RuntimeError,OSError) as exc:
            raise RuntimeError('Faltan mpi4py o el entorno MPI') from exc
        comm=MPI.COMM_WORLD
        if comm.Get_size()<2:
            raise ValueError('MPI requiere al menos dos procesos')
        if MPI.Query_thread()<MPI.THREAD_SERIALIZED:
            raise RuntimeError('MPI sin soporte de hilos suficiente')
        with MPICommExecutor(comm,root=0) as executor:
            yield None if executor is None else OrderedPool(executor,spec,'mpi',comm.Get_size()-1)
    else:
        with ProcessPoolExecutor(max_workers=args.workers,
                                 mp_context=multiprocessing.get_context('spawn')) as executor:
            yield OrderedPool(executor,spec,'local',args.workers)


def launch(args):
    from .joint import run
    spec=(tuple(str(Path(p).expanduser().resolve()) for p in (args.clik_file or [])),
          str(args.checks.resolve()),str(args.joint.resolve()),args.model,args.planck_backend)
    requested=False
    def request(*_):
        nonlocal requested
        requested=True
    previous={}
    for sig in (signal.SIGTERM,getattr(signal,'SIGUSR1',None)):
        if sig is not None:
            previous[sig]=signal.signal(sig,request)
    def stop(_):
        return requested or (args.stop_file is not None and args.stop_file.exists())
    def start(pool):
        return run(*load_inputs(spec),args.out,args.resume,stop,pool=pool)
    try:
        if not args.mpi and not args.workers:
            return start(None)
        with execution(args,spec) as pool:
            if pool is not None:
                return start(pool)
    finally:
        for sig,handler in previous.items():
            signal.signal(sig,handler)