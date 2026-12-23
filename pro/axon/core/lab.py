"""Tabulated dark energy. Rows are (scale factor, reference w, lower, upper, free)."""
import math
import numpy as np

DEFAULT=((.1,-1.,-1.6,-.4,False),(.4,-1.,-1.6,-.4,True),(.7,-1.,-1.6,-.4,True),(1.,-1.,-1.6,-.4,True))

def validate(rows):
    if not 3<=len(rows)<=8:
        raise ValueError('Se requieren de 3 a 8 nodos.')
    last=0.
    for a,w,lo,hi,free in rows:
        if not all(math.isfinite(x) for x in (a,w,lo,hi)) or type(free) is not bool:
            raise ValueError('Nodo inválido')
        if a<.01 or a-last<.009999 or a>1:
            raise ValueError('Ordena a de 0,01 a 1 con separación ≥ 0,01.')
        if not -2.5<=lo<hi<=-.05 or not lo<=w<=hi:
            raise ValueError('Cada w debe estar dentro de sus límites entre −2,5 y −0,05.')
        last=a
    if last!=1.:
        raise ValueError('El último nodo debe estar en a = 1.')
    return tuple(tuple(r) for r in rows)


def free_bounds(rows):
    return {f'w_node{i+1}':(lo,hi) for i,(_,_,lo,hi,free) in enumerate(validate(rows)) if free}


def curve(rows,p):
    from scipy.interpolate import PchipInterpolator
    a=np.array([r[0] for r in rows])
    w=np.array([p.get(f'w_node{i+1}',r[1]) if r[4] else r[1] for i,r in enumerate(rows)])
    x=np.unique(np.r_[np.geomspace(1.e-6,1.,300),np.linspace(a[0],1.,300),a])
    y=PchipInterpolator(a,w)(np.maximum(x,a[0]))
    return x,y


def apply_table(pars,rows,p):
    x,y=curve(rows,p)
    pars.set_dark_energy_w_a(x,y,dark_energy_model='ppf')
