"""Likelihood optimisation and fixed delayed-acceptance surrogate."""
import numpy as np
from scipy.optimize import minimize


def reference(r):
    nodes={f'w_node{i+1}':v[1] for i,v in enumerate(r.cfg.lab_nodes)}
    return np.array([nodes[k] if k in nodes else getattr(r.cfg,k) for k in r.names],float)


def maximize(r,start=None):
    lo,hi=r.bounds.T
    def encode(point):
        u=(point-lo)/(hi-lo)
        if 'wa' in r.names:
            u[2]=(16-(2-point[2])**2)/12
            u[3]=(point[3]+2)/(2-point[2])
        return u
    def loss(u):
        x=r.transform(u)
        val=r.evaluate(x)
        r.derived.clear()
        return -val if np.isfinite(val) else 1.e20
    candidates=[]
    for point in (reference(r),start if start is not None else r.transform(np.full(len(lo),.45))):
        x=encode(np.array(point))
        init=loss(x)
        if init>=1.e20:
            continue
        if 'wa' in r.names:
            result=minimize(loss,x,method='Nelder-Mead',bounds=[(0,1)]*len(x),
                            options=dict(xatol=2.e-6,fatol=1.e-7,maxiter=1100))
        else:
            result=minimize(loss,x,method='L-BFGS-B',bounds=[(0,1)]*len(x),
                            options=dict(eps=1.e-6,ftol=1.e-10,maxiter=160,maxls=40))
        if result.success and result.fun<=init+1.e-7:
            candidates.append(result)
    if not candidates:
        raise ValueError('No se pudo optimizar la verosimilitud')
    b=min(candidates,key=lambda v:v.fun)
    x=r.transform(b.x)
    k=len(x)+int('snia' in r.cfg.datasets)
    n=sum(len(v.y) for v in r.likelihoods)
    return dict(point=x.tolist(),chi2=float(2*b.fun),k=k,n=n,AIC=float(2*b.fun+2*k),
                BIC=float(2*b.fun+k*np.log(n)),starts=len(candidates),
                spread=float(2*(max(v.fun for v in candidates)-b.fun)),
                boundary=bool(np.min(np.minimum(b.x,1-b.x))<.001))


def pilot(r):
    fit=maximize(r)
    x=np.array(fit['point'])
    h=np.diff(r.bounds,axis=1).ravel()*.001
    axes=np.diag(h)
    def f(z):
        return r.evaluate(z)
    base=f(x)
    precision=np.zeros((len(x),len(x)))
    for i,a in enumerate(axes):
        precision[i,i]=(2*base-f(x+a)-f(x-a))/h[i]**2
        for j,b in enumerate(axes[:i]):
            precision[i,j]=precision[j,i]=(f(x+a-b)+f(x-a+b)-f(x+a+b)-f(x-a-b))/(4*h[i]*h[j])
    if not np.isfinite(precision).all():
        raise ValueError('Curvatura no finita. Usa el modo directo.')
    ev,u=np.linalg.eigh(precision)
    return dict(fit=fit,precision=((u*np.maximum(0,ev))@u.T).tolist(),checked=0,proposed=0)


def cheap(info,x):
    delta=x-info['fit']['point']
    return float(max(-20.,-.5*delta@np.asarray(info['precision'])@delta))
