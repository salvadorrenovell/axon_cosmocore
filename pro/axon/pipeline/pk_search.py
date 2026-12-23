"""Weighted template search for ideal, full-sky unlensed TT simulations only."""
import numpy as np


def residualize(ell,library,tilt):
    ell=np.asarray(ell,float)
    library=np.asarray(library,float)
    tilt=np.asarray(tilt,float)
    if (ell.ndim!=1 or len(ell)<3 or not np.isfinite(ell).all() or np.any(ell<2)
            or np.any(np.diff(ell)<=0) or tilt.shape!=ell.shape or not np.isfinite(tilt).all()
            or library.ndim!=2 or library.shape[1]!=ell.size or not np.isfinite(library).all()):
        raise ValueError('Invalid TT templates or tilt')
    root=np.sqrt((2*ell+1)/2)
    directions=np.column_stack([root,root*tilt])
    if np.linalg.matrix_rank(directions)!=2:
        raise ValueError('Tilt and normalization are degenerate')
    q,_=np.linalg.qr(directions)
    # Once templates are orthogonal to the two nuisance directions, projecting
    # the observations again cannot change their weighted inner products.
    projected=library-((library*root)@q@q.T)/root
    if np.any(np.linalg.norm(projected*root,axis=1)<=1e-10*np.linalg.norm(library*root,axis=1)):
        raise ValueError('Template indistinguishable from smooth spectrum')
    return projected