"""Opt-in postprocessing. Read the stored draws and verify their provenance first."""
import json,hashlib,tempfile
from pathlib import Path
import numpy as np
from .batch import decode
from .fit import maximize
from .runner import AxonRunner
from axon.core.dual import solve


def tension(values,ref):
    if ref.get('independent') is not True or not str(ref.get('source','')).strip():
        raise ValueError('Se requiere referencia independiente identificada')
    mu,sd=float(ref['mean']),float(ref['sd'])
    if not np.isfinite([mu,sd]).all() or sd<=0:
        raise ValueError('Incertidumbre de referencia no válida')
    avg=float(np.mean(values))
    sigma=float(np.std(values,ddof=1))
    if not np.isfinite([avg,sigma]).all() or sigma<=0:
        raise ValueError('Muestras insuficientes para la tensión')
    return dict(reference=ref,mean=avg,sd=sigma,signed_sigma=(avg-mu)/np.hypot(sigma,sd))


def verify(r,m):
    r.load_data()
    c=json.loads(json.dumps(m['config']))
    from dataclasses import asdict
    active=json.loads(json.dumps(asdict(r.cfg)))
    if c['sampler_type']=='nested':
        c['sampler_type']='dynesty'
    for k in ('output_dir','snia_path','bao_path'):
        c.pop(k,None)
        active.pop(k,None)
    if c!=active or m['parameters']!=r.names or not np.array_equal(m['bounds'],r.bounds):
        raise ValueError('La configuración no corresponde a las muestras')
    import io
    for b in r.likelihoods:
        sink=io.BytesIO()
        np.save(sink,b.cov)
        for label,value in [('.csv',b.frame.to_csv(index=False).encode()),('.cov.npy',sink.getvalue())]:
            if hashlib.sha256(value).hexdigest()!=m['inputs'][b.kind]['sha256'][b.kind+label]:
                raise ValueError('Los datos o la covarianza cambiaron')


def compare(records):
    groups={}
    for d in records:
        groups.setdefault(d['identity'],[]).append(d)
    for rows in groups.values():
        for d in rows:
            if len(rows)>1 and not d['unstable']:
                valid=[v for v in rows if not v['unstable']]
                if len(valid)>1:
                    for k in ('AIC','BIC'):
                        d['delta_'+k]=d['fit'][k]-min(v['fit'][k] for v in valid)
            eligible=[v for v in rows if v.get('lnZ') is not None and not v['warnings']]
            if d.get('lnZ') is not None and not d['warnings'] and len(eligible)>1:
                ref=eligible[0]
                d['relative']=dict(reference=ref['id'],delta=d['lnZ']-ref['lnZ'],
                    uncertainty=0. if d is ref else float(np.hypot(d['lnZerr'],ref['lnZerr'])),
                    same_seed=(d['seed']==ref['seed']))


def study(folder,refs=None,notify=print,stop=None):
    root=Path(folder).resolve()
    refs=refs or {}
    if set(refs)-{'H0','S8'}:
        raise ValueError('Solo se admiten H0 y S8')
    jobs=json.loads((root/'plan.json').read_text('utf8'))['jobs']
    rows=json.loads((root/'status.json').read_text('utf8'))
    out=Path(tempfile.mkdtemp(prefix='study-',dir=root))
    report=[]
    for row in rows:
        if row['state']!='complete':
            continue
        i=row['id']
        notify(f"Fila {i} · optimización directa y H(z)")
        src=(root/row['directory']).resolve()
        if src.parent!=root or not 1<=i<=len(jobs):
            raise ValueError('Directorio de ejecución inválido')
        m=json.loads((src/'run.json').read_text('utf8'))
        from axon.run_integrity import verify_manifest
        verify_manifest(m)
        if m['status']!='complete':
            raise ValueError('Ejecución incompleta')
        required=['samples.csv','chain.h5' if m['config']['sampler_type']=='emcee' else 'nested.npz']
        if 'growth' in m['config']['datasets']:
            required.append('growth.csv')
        for filename in required:
            with (src/filename).open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=m.get('artifacts',{}).get(filename):
                    raise ValueError('Archivo alterado o sin huella de origen. Repite el lote con 2.7 · '+filename)
        c=decode(jobs[i-1],out)
        r=AxonRunner(c)
        if stop is not None:
            r.stop=stop
        verify(r,m)
        samples=np.loadtxt(src/'samples.csv',delimiter=',',skiprows=1,ndmin=2)
        if not np.isfinite(samples).all() or not np.allclose(np.percentile(samples,[16,50,84],axis=0),
                    m['quantiles_16_50_84'],rtol=1.e-10,atol=1.e-12):
            raise ValueError('Muestras incompatibles con run.json')
        fit=maximize(r,np.median(samples,axis=0))
        identity=json.dumps([m['version'],m['inputs'],m['convention'],c.physics.theory_engine,m['camb'],m['class_version']],sort_keys=True)
        d=dict(id=i,model=c.model,engine=c.physics.theory_engine,seed=c.random_seed,fit=fit,
               warnings=list(m['warnings']),identity=hashlib.sha256(identity.encode()).hexdigest(),
               unstable=fit['starts']<2 or fit['spread']>.05 or fit['boundary'],tensions={})
        if d['unstable']:
            d['warnings'].append('Óptimo en borde o sin acuerdo entre arranques')
        if c.sampler_type=='dynesty':
            d.update(lnZ=m['lnZ'],lnZerr=m['lnZerr'])
        if 'H0' in refs:
            d['tensions']['H0']=tension(samples[:,0],refs['H0'])
        if 'S8' in refs and r.grow:
            g=np.loadtxt(src/'growth.csv',delimiter=',',skiprows=1,ndmin=2)
            if len(g)!=len(samples) or not np.allclose(g[:,1],g[:,0]*np.sqrt(samples[:,1]/.3)):
                raise ValueError('S8 desalineado')
            d['tensions']['S8']=tension(g[:,1],refs['S8'])
        z=np.linspace(0,2.5,51)
        ids=np.random.default_rng(2027).choice(len(samples),min(128,len(samples)),replace=False)
        hz=[]
        for j in ids:
            if r.stop.is_set():
                raise InterruptedError('Interrumpido')
            b=solve(c,dict(zip(r.names,samples[j])),z,geometry_only=True)
            hz.append(b.get_background(z)['H'])
        if not np.isfinite(hz).all():
            raise ValueError('H(z) no finito')
        d['draws']=len(hz)
        np.savetxt(out/f'H_{i}.csv',np.column_stack([z,np.percentile(hz,[16,50,84],axis=0).T]),
                   delimiter=',',header='z,H16,H50,H84',comments='')
        report.append(d)
    if not report:
        raise ValueError('Sin ejecuciones completas')
    compare(report)
    (out/'science.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
    pdf(out,report)
    return out


def pdf(out,report):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_pdf import PdfPages
    import textwrap
    with PdfPages(out/'AXON_Study.pdf') as doc:
        for d in report:
            f=Figure(figsize=(8.27,11.69))
            f.text(.08,.94,'AXON     /     COSMOCORE                                    INVESTIGACIÓN     2.7',color='#087b75',weight='bold')
            f.text(.08,.88,f"#{d['id']}    {d['model']}    /    {d['engine'].upper()}",fontsize=21,weight='bold')
            f.text(.08,.84,f"Entradas {d['identity'][:14]}    ·    Semilla {d['seed']}    ·    {d['draws']} muestras para H(z)")
            ax=f.add_axes([.15,.54,.75,.24])
            z,lo,y,hi=np.loadtxt(out/f"H_{d['id']}.csv",delimiter=',',skiprows=1).T
            ax.fill_between(z,lo,hi,color='#a3dedb',label='P16 a P84')
            ax.plot(z,y,color='#086b6a',label='Mediana')
            ax.set(xlabel='z',ylabel='H(z)   [km/s/Mpc]')
            ax.grid(alpha=.2)
            ax.legend(frameon=False)
            v=d['fit']
            lines=[f"Máxima verosimilitud local    χ² {v['chi2']:.4f}    k {v['k']}    N {v['n']}",
                   f"AIC {v['AIC']:.4f}    BIC {v['BIC']:.4f}    Diferencia entre arranques {v['spread']:.5g}"]
            if 'delta_AIC' in d:
                lines.append(f"Respecto al mínimo compatible    ΔAIC {d['delta_AIC']:.4f}    ΔBIC {d['delta_BIC']:.4f}")
            if 'relative' in d:
                a=d['relative']
                lines.append(f"Δln Z* frente a #{a['reference']}    {a['delta']:.4g}    Error orientativo {a['uncertainty']:.3g}")
            else:
                lines.append('Sin contraste de evidencia relativa habilitado para esta fila.')
            for k,t in d['tensions'].items():
                lines.append(f"{k}    diferencia gaussiana {t['signed_sigma']:+.3g} σ    {t['reference']['source']}")
            if not d['tensions']:
                lines.append('Sin referencia independiente aplicable para estimar tensiones.')
            lines+=['','Interpretación','Intervalos puntuales. Revisa convergencia, límites y supuestos antes de comparar.']
            lines+=d['warnings'] or ['Sin avisos individuales. Consulta también el informe de réplicas.']
            wrapped=[piece for line in lines for piece in textwrap.wrap(line,83) or ['']]
            f.text(.08,.46,'\n'.join(wrapped[:19]),va='top',fontsize=10,linespacing=1.48)
            doc.savefig(f)
            for i in range(19,len(wrapped),38):
                extra=Figure(figsize=(8.27,11.69))
                extra.text(.08,.94,f"AXON   /   #{d['id']}    ·    Avisos",weight='bold')
                extra.text(.08,.88,'\n'.join(wrapped[i:i+38]),va='top',fontsize=10,linespacing=1.5)
                doc.savefig(extra)
