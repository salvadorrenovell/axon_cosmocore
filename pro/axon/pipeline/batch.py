"""Portable experiment definitions. No serialized executable objects."""
from dataclasses import asdict
from pathlib import Path
import tempfile,json,csv,hashlib,threading
from axon.config import AxonConfig,SamplerConfig,PhysicsConfig
from axon.core.lab import validate
from .runner import AxonRunner


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def job(c,hashes=None):
    AxonRunner(c)
    obj=asdict(c)
    obj.pop('output_dir')
    files={}
    for k in ('snia','bao'):
        key=k+'_path'
        if k not in c.datasets:
            obj[key]=None
        if obj[key]:
            obj[key]=str(Path(obj[key]).resolve())
            files[key]=hashes[key] if hashes is not None else fingerprint(obj[key])
    return dict(config=obj,files=files)


def decode(item,output):
    data=item['config'].copy()
    data['physics']=PhysicsConfig(**data['physics'])
    data['sampler']=SamplerConfig(**data['sampler'])
    data['output_dir']=str(output)
    if data['model']=='Lab':
        data['lab_nodes']=validate(data['lab_nodes'])
    for k in ('snia_path','bao_path'):
        if data.get(k):
            path=Path(data[k])
            if not path.is_absolute() or path.suffix.lower()!='.csv' or path.drive.startswith(chr(92)):
                raise ValueError('CSV local con ruta absoluta requerido')
            if fingerprint(path)!=item['files'][k]:
                raise ValueError('CSV modificado desde la planificación: '+path.name)
    c=AxonConfig(**data)
    AxonRunner(c)
    return c


def save_plan(path,jobs):
    Path(path).write_text(json.dumps(dict(schema=1,jobs=jobs),indent=2,ensure_ascii=False),encoding='utf8')


def load_plan(path,output):
    obj=json.loads(Path(path).read_text('utf8'))
    if obj.get('schema')!=1 or not 1<=len(obj['jobs'])<=200:
        raise ValueError('Plan incompatible o vacío')
    for item in obj['jobs']:
        decode(item,output)
    return obj['jobs']


class Batch:
    def __init__(self,jobs,output):
        if not jobs:
            raise ValueError('Cola vacía')
        self.jobs=jobs
        self.output=Path(output)
        self.stop=threading.Event()
        self.current=None
        self.rows=[]
        self.path=None

    def cancel(self):
        self.stop.set()
        if self.current is not None:
            self.current.stop.set()

    def flush(self):
        tmp=self.path/'status.tmp'
        tmp.write_text(json.dumps(self.rows,indent=2,ensure_ascii=False),encoding='utf8')
        tmp.replace(self.path/'status.json')
        pending=[j for j,r in zip(self.jobs,self.rows) if r['state']!='complete']
        retry=self.path/'retry.json'
        if pending:
            save_plan(tmp,pending)
            tmp.replace(retry)
        else:
            retry.unlink(missing_ok=True)
        with (self.path/'summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['id','model','seed','engine','state','parameter','p16','p50','p84','warnings'])
            for row in self.rows:
                cfg=self.jobs[row['id']-1]['config']
                for name,vals in (row.get('intervals') or {'':['','','']}).items():
                    writer.writerow([row['id'],cfg['model'],cfg['random_seed'],cfg['physics']['theory_engine'],
                                     row['state'],name,*vals,len(row.get('warnings',[]))])

    def run(self,signal):
        self.output.mkdir(parents=True,exist_ok=True)
        self.path=Path(tempfile.mkdtemp(prefix='batch-',dir=self.output))
        save_plan(self.path/'plan.json',self.jobs)
        self.rows=[dict(id=i+1,state='pending') for i in range(len(self.jobs))]
        self.flush()
        for i,item in enumerate(self.jobs):
            if self.stop.is_set():
                break
            row=self.rows[i]
            row['state']='running'
            self.flush()
            signal(i,'running',0,'')
            try:
                c=decode(item,self.path)
                self.current=AxonRunner(c)
                if self.stop.is_set():
                    raise InterruptedError('Cancelado')
                self.current.run(lambda p,m,i=i:signal(i,'running',p,m))
                m=self.current.summary
                intervals=dict(zip(m['parameters'],map(list,zip(*m['quantiles_16_50_84']))))
                if 'growth_quantiles' in m:
                    intervals.update(zip(['sigma8','S8','fs8'],map(list,zip(*m['growth_quantiles']))))
                row.update(state='complete',warnings=m['warnings'],intervals=intervals,
                           time=m['elapsed_s'],assessment=m['assessment'])
            except Exception as e:
                row.update(state='cancelled' if self.stop.is_set() else 'failed',error=str(e))
            finally:
                if self.current and self.current.path:
                    row['directory']=self.current.path.name
                self.current=None
            self.flush()
            signal(i,row['state'],100,row.get('error',''))
        from axon.stats.replication import audit
        self.reliability=audit(self.path,self.rows)

