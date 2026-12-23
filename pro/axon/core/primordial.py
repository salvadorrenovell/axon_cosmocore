"""One localized fractional feature in the scalar curvature spectrum."""
import numpy as np
from camb import initialpower

# Engineering envelope, not an observational prior. k is in inverse Mpc.
LIMITS={'pk_amp':(-.8,.8),'pk_k':(.001,.15),'pk_width':(.05,.6)}


def validate(p,bounds=None):
    keys={k for k in p if k.startswith('pk_')}
    if not keys:
        return False
    if keys!=set(LIMITS):
        raise ValueError('Specify pk_amp, pk_k and pk_width together')
    for k,(lo,hi) in LIMITS.items():
        v=p[k]
        if isinstance(v,(bool,np.bool_)) or not isinstance(v,(int,float,np.floating)) or not lo<=v<=hi:
            raise ValueError(f'{k} outside [{lo}, {hi}]')
        if bounds and k in bounds:
            a,b=bounds[k]
            if not lo<=a<b<=hi:
                raise ValueError(f'Unsupported bounds for {k}')
    if bounds and p['pk_amp']==0 and 'pk_amp' not in bounds and {'pk_width','pk_k'}&set(bounds):
        raise ValueError('Fixed zero amplitude makes location and width unidentifiable')
    return True


def configure(pars,p,*,samples=8193):
    feature=validate(p)
    ns=float(p.get('ns',.965))
    amplitude=float(p.get('As',2.1e-9))
    if not np.isfinite([ns,amplitude]).all() or amplitude<=0:
        raise ValueError('Invalid primordial spectrum')
    # A previous call on this solver may have installed a spline.
    if not isinstance(pars.InitPower,initialpower.InitialPowerLaw):
        pars.InitPower=initialpower.InitialPowerLaw()
    pars.InitPower.set_params(ns=ns,As=amplitude)
    if not feature or p['pk_amp']==0:
        return
    if samples<8193:
        raise ValueError('Insufficient primordial sampling')
    k=np.geomspace(1.e-9,1.e3,samples)
    base=amplitude*(k/pars.InitPower.pivot_scalar)**(ns-1.)
    u=np.log(k/p['pk_k'])/p['pk_width']
    power=base*(1+p['pk_amp']*np.exp(-.5*u*u))
    if not np.isfinite(power).all() or power.min()<=0:
        raise ValueError('Invalid primordial table')
    pars.set_initial_power_table(k,power,effective_ns_for_nonlinear=ns)