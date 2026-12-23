"""Local workload estimates. Profiles change concurrency only."""
from dataclasses import dataclass
from .workload_text import msg
import ctypes
import os
import math
import shutil
import json
from pathlib import Path
from PyQt6.QtWidgets import QMessageBox

MIB = 1024**2
ROOT = Path(__file__).resolve().parents[2]


def hardware():
    cpu = (getattr(os,'process_cpu_count',os.cpu_count)() or 1)
    available = None
    if os.name=='nt':
        class Status(ctypes.Structure):
            _fields_ = [('size',ctypes.c_uint32),('load',ctypes.c_uint32),
                        ('total',ctypes.c_uint64),('available',ctypes.c_uint64),
                        ('other',ctypes.c_uint64*5)]
        state = Status()
        state.size = ctypes.sizeof(state)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
            available = state.available//MIB
    elif hasattr(os,'sysconf'):
        try:
            available = os.sysconf('SC_AVPHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')//MIB
        except (ValueError,OSError):
            pass
    return cpu,available


def recommended(cpu,available,limit=4):
    if available is None:
        return 1
    return max(1,min(limit,cpu//2,(available-1024)//768))


def duration(seconds):
    if seconds<60:
        return f'{seconds:.1f} s'
    if seconds<3600:
        return f'{seconds/60:.1f} min'
    return f'{seconds/3600:.1f} h'


@dataclass
class Forecast:
    text: str
    warnings: list
    minimum: int
    calls: int
    key: str
    seconds: float | None


def timing(key):
    if key=='unknown':
        return None
    try:
        table = json.loads((ROOT/'.local-data/timing.json').read_text('utf8'))
        return float(table[key])
    except (OSError,ValueError,TypeError,KeyError):
        return None


def estimate(mode,walkers,steps,dimensions,workers,output,key,rate=None,block=1,remaining=None):
    if remaining is not None and not 0 <= remaining <= steps:
        raise ValueError('Invalid remaining step count')
    cpu,available = hardware()
    pending = steps if remaining is None else remaining
    calls = walkers*(pending+1) if pending else 0
    payload = walkers*steps*(dimensions+1)*8
    if mode=='Precision':
        payload += ((steps+block-1)//block)*624*4
    minimum = payload*(2 if mode=='Precision' else 1)
    target = Path(output)
    while not target.exists() and target!=target.parent:
        target = target.parent
    try:
        free = shutil.disk_usage(target).free
    except OSError:
        free = None
    issues = []
    rate = timing(key) if rate is None else rate
    seconds = calls*rate if rate and math.isfinite(rate) and rate>0 else None
    if not pending:
        seconds = 0.
    if workers>cpu:
        issues.append(msg('limit'))
    if available is not None and (payload*3/MIB+workers*512)>available:
        issues.append(msg('low'))
    if free is not None and minimum*3>free:
        issues.append(msg('disk'))
    if calls>=1000000 or (seconds and seconds>=7200) or (mode=='Precision' and calls>=2000):
        issues.append(msg('long'))
    if mode=='Precision' and steps>block and payload*((steps+block-1)//block-1)/2>10*1024**3:
        issues.append(msg('backup'))
    clock = '≈ '+duration(seconds)+' '+msg('ref') if seconds is not None else msg('time')
    size = f'{math.floor(minimum*10/MIB)/10:.1f} MiB' if minimum>=MIB else (f'{minimum//1024} KiB' if minimum>=1024 else f'{minimum} B')
    return Forecast(f'{calls:,} {msg("calls")}  ·  {clock}\n{msg("base")} ≥ {size}  ·  {workers} {msg("process")}',
                    issues,minimum,calls,key,seconds)


def lite_plan(cfg,d):
    if cfg.sampler_type!='emcee':
        return None
    s = cfg.sampler
    standard = (cfg.model=='LCDM' and set(cfg.datasets)=={'snia','bao'} and
                cfg.sn_sample=='binned' and not cfg.snia_path and not cfg.bao_path and
                cfg.physics.theory_engine=='camb' and not cfg.cross_check and s.n_threads==1)
    return estimate('Lite',s.n_walkers,s.n_steps,d,s.n_threads,cfg.output_dir,
                    'lite_lcdm' if standard else 'unknown')


def precision_plan(job,model,workers,output,completed=0):
    standard = (model=='LCDM' and list(job['bounds'])==['H0'] and not workers
                and job['datasets']=={'snia':'plus','bao':'desi'})
    return estimate('Precision',job['walkers'],job['steps'],len(job['bounds']),workers or 1,output,
                    'precision_lcdm' if standard else 'unknown',block=job['block'],remaining=job['steps']-completed)


def confirm(parent,plan):
    if not plan or not plan.warnings:
        return True
    b = QMessageBox.StandardButton
    return QMessageBox.question(parent,msg('review'),
        plan.text+'\n\n'+'\n'.join(plan.warnings)+'\n\n'+msg('confirm'),b.Yes|b.No,b.No)==b.Yes
