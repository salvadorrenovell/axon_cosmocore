"""Controlled CLASS thermodynamics comparisons. Never used as a sampling likelihood."""
import numpy as np
from .dual import solve


def diagnose_cmb(cfg,values,block,cam,native):
    helium=float(cam.solver.pars.YHe)
    def row(b):
        residual=b.cmb-block.y
        chi=float(residual@block.W@residual)
        shift=b.cmb-cam.cmb
        norm=float(shift@block.W@shift)
        # Exact additive split of the signed chi-square difference including correlations.
        terms=shift*(block.W@(residual+cam.cmb-block.y))
        numbers=np.r_[b.star,b.rs,b.dm,b.cmb,chi,norm,terms]
        if not np.isfinite(numbers).all():
            raise ValueError('Non-finite CMB diagnostic')
        return dict(z_star=float(b.star),rs_star_Mpc=float(b.rs),DM_star_Mpc=float(b.dm),
                    prediction=b.cmb.tolist(),chi2=chi,shift_norm=float(np.sqrt(max(0.,norm))),
                    signed_terms=terms.tolist())
    base=row(cam)
    cases={'native':row(native)}
    for label,y,rec in [('shared_helium',helium,'HyRec'),('recfast',None,'recfast'),
                        ('shared_helium_recfast',helium,'recfast')]:
        cases[label]=row(solve(cfg,values,engine='class',helium=y,recombination=rec))
    for case in cases.values():
        case['signed_delta_chi2']=case['chi2']-base['chi2']
    return dict(order=['R','lA','Obh2'],YHe_CAMB=helium,camb=base,CLASS=cases,
                mean=np.asarray(block.y).tolist(),covariance=block.cov.tolist())


def describe(control):
    rows=control['CLASS']
    yield f"CMB | YHe CAMB {control['YHe_CAMB']:.7f} | distancia en covarianza {rows['native']['shift_norm']:.4g}"
    yield 'Delta chi2 (CLASS menos CAMB) | controles sin efecto en el ajuste'
    for k,label in [('native','HyRec original'),('shared_helium','HyRec + helio comun'),
                    ('recfast','RECFAST'),('shared_helium_recfast','RECFAST + helio comun')]:
        yield f"{label}    {rows[k]['signed_delta_chi2']:+.5g}"
