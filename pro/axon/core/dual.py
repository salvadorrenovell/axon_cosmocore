"""Two background providers with identical distance, drag and growth interfaces."""
import subprocess
from pathlib import Path
import tempfile
import numpy as np
import camb
from axon.core.boltzmann import BoltzmannCode

CLASS=Path(__file__).resolve().parents[2]/'engines'/'class'
CHECK_Z=np.array([.01,.067,.38,.7,1.,1.5,2.33])
TOL={'H':.0005,'DA':.0005,'rd':.001,'R':.001,'lA':.001,'sigma8':.01,'fs8':.02}


def parameters(cfg,values):
    p=dict(Obh2=cfg.Obh2,mnu=cfg.mnu,Neff=cfg.Neff,As=cfg.As,ns=cfg.ns)
    p.update(values)
    if 'lnAs' in p:
        p['As']=np.exp(p.pop('lnAs'))*1.e-10
    if not np.isfinite(list(p.values())).all() or min(p[k] for k in ('H0','Om','Neff','As','ns','Obh2'))<=0 or p['mnu']<0:
        raise ValueError('Invalid cosmology')
    return p


class Classic:
    def __init__(self,p,z,grow,*,helium=None,recombination="HyRec"):
        self.z=np.unique(np.r_[CHECK_Z,z])
        h=p['H0']/100
        omega=p['Om']*h*h-p['Obh2']
        # CLASS ncdm temperature convention for one massive species.
        data=dict(h=h,omega_b=p['Obh2'],Omega_k=p.get('Ok',0),T_cmb=2.7255,
                  N_ur=p['Neff'],A_s=p['As'],n_s=p['ns'],recombination=recombination,reio_parametrization='reio_none')
        if helium is not None:
            data['YHe']=float(helium)
        if p['mnu']>0:
            data.update(N_ncdm=1,m_ncdm=p['mnu'],N_ur=p['Neff']-(.71611/(4/11)**(1/3))**4,T_ncdm=.71611)
            omega-=p['mnu']/93.14
        if data['N_ur']<0 or omega<=0:
            raise ValueError('Invalid CLASS neutrino or cold matter density')
        data.update(omega_cdm=omega)
        if 'w0' in p:
            data.update(Omega_Lambda=0,w0_fld=p['w0'],wa_fld=p.get('wa',0),use_ppf='yes')
        if grow:
            data.update(output='mPk',z_max_pk=.1)
            data['P_k_max_1/Mpc']=5
        with tempfile.TemporaryDirectory() as d:
            ini=Path(d)/'axon.ini'
            data['root']='output/axon_'
            ini.write_text(''.join(f'{k} = {v}\n' for k,v in data.items()),encoding='ascii')
            line=f'{int(grow)} {len(self.z)}\n'+' '.join(map(str,self.z))+'\n'
            proc=subprocess.run([str(CLASS/'axon_class.exe'),str(ini)],cwd=CLASS,
                    input=line,text=True,capture_output=True,timeout=90,errors='replace',
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if proc.returncode or 'AXON_RESULT ' not in proc.stdout:
            raise RuntimeError(f'CLASS {proc.returncode}: '+(proc.stdout+proc.stderr)[-600:])
        result=proc.stdout.split('AXON_RESULT ')[1]
        first,table=result.split('\n',1)
        self.rd,self.zd,self.star,self.rs,self.dm,self.s8,self.fs=map(float,first.split())
        self.bg=np.fromstring(table,sep=' ').reshape(len(self.z),2)

    def get_background(self,z):
        i=np.searchsorted(self.z,z)
        if np.any(i>=len(self.z)) or not np.array_equal(self.z[i],z):
            raise ValueError('Redshift missing in CLASS request')
        return dict(H=self.bg[i,0],DA=self.bg[i,1])

    def get_rs_drag(self):
        return self.rd


def solve(cfg,values,z=(),grow=False,engine=None,geometry_only=False,*,helium=None,recombination="HyRec"):
    p=parameters(cfg,values)
    engine=engine or cfg.physics.theory_engine
    if cfg.model=='Lab':
        for k in tuple(p):
            if k.startswith('w_node'):
                p.pop(k)

    if engine!='camb' and any(k.startswith('pk_') for k in p):
        raise ValueError('Primordial features require CAMB')
    if cfg.model=='Lab' and engine!='camb':
        raise ValueError('El modelo tabulado requiere CAMB.')
    if engine=='class':
        b=Classic(p,z,grow,helium=helium,recombination=recombination)
    elif engine=='camb':
        b=BoltzmannCode(cfg.model)
        b.current_params=p
        b.solver.setup_model(p,cfg.model.lower())
        pars=b.solver.pars
        if cfg.model=='Lab':
            from .lab import apply_table,validate
            apply_table(pars,validate(cfg.lab_nodes),values)
        if geometry_only:
            b.results=camb.get_background(pars,no_thermo=True)
            b.p=p
            return b
        if grow:
            pars.WantCls=False
            pars.set_matter_power(redshifts=[.068,.066,0.],kmax=5,silent=True)
            b.results=camb.get_results(pars)
            hi,lo,b.s8=b.results.get_sigma8()
            b.fs=1.067*(lo-hi)/.002
        else:
            b.results=camb.get_background(pars)
        d=b.results.get_derived_params()
        b.star,b.rs,b.zd=d['zstar'],d['rstar'],d['zdrag']
        b.dm=(1+b.star)*b.results.angular_diameter_distance(b.star)
    else:
        raise ValueError(engine)
    b.p=p
    b.cmb=np.array([np.sqrt(p['Om'])*p['H0']*b.dm/299792.458,np.pi*b.dm/b.rs,p['Obh2']])
    if grow:
        b.S8=b.s8*np.sqrt(p['Om']/.3)
    return b


def compare(cfg,values,grow=False,blocks=()):
    z=np.concatenate([CHECK_Z]+[getattr(x,'z',np.empty(0)) for x in blocks])
    def metrics(b):
        v=b.get_background(CHECK_Z)
        v.update(rd=b.get_rs_drag(),R=b.cmb[0],lA=b.cmb[1])
        if grow:
            v.update(sigma8=b.s8,fs8=b.fs)
        return {k:np.asarray(x).tolist() for k,x in v.items()}
    providers=[]
    tables=[]
    tests=[]
    for engine in ('camb','class'):
        provider=solve(cfg,values,z,grow,engine)
        providers.append(provider)
        tables.append(metrics(provider))
        tests.append({block.kind:float(-2*block.loglike(provider)) for block in blocks})
    a,b=tables
    diff={k:float(np.max(np.abs(np.asarray(a[k])/np.asarray(b[k])-1))) for k in a}
    if not np.isfinite(list(diff.values())).all():
        raise ValueError('Non-finite cross-check')
    delta={k:abs(v-tests[1][k]) for k,v in tests[0].items()}
    if not np.isfinite(list(delta.values())).all():
        raise ValueError('Non-finite likelihood cross-check')
    flags=[k for k in diff if diff[k]>TOL[k]]
    flags.extend('Δχ² '+k for k,v in delta.items() if v>.5)
    extra={}
    if 'cmb' in delta:
        from .cmb_control import diagnose_cmb
        block=next(x for x in blocks if x.kind=='cmb')
        extra['cmb_control']=diagnose_cmb(cfg,values,block,*providers)
    return dict(**extra,z=CHECK_Z.tolist(),camb=a,CLASS=b,relative=diff,thresholds=TOL,
                chi2=dict(camb=tests[0],CLASS=tests[1],delta=delta,threshold=.5),flags=flags)
