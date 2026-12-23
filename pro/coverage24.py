"""Frequentist coverage of local geometry fits, not MCMC credible intervals."""
from reliability24 import np, pd, Block, solve, AxonConfig, sha, Path, json, sys, time
from scipy.optimize import least_squares
from scipy.stats import chi2, binom

N=200
SEED=240429
BIAS=.25
MASS=[.682689492137,.95]
# 99.9% central binomial screening windows, fixed before generating mocks.
WINDOWS=[list(map(int,binom.interval(.999,N,p))) for p in MASS]
Z=np.array([.03,.15,.38,.7,1.,1.5,2.33])
TRUTH=np.array([67.4,.315])
CFG=AxonConfig(datasets=['bao'],cross_check=False)

def engine(x,kind,fast):
    return solve(CFG,dict(zip(['H0','Om'],x)),Z,engine=kind,geometry_only=fast)

class DistanceOnly:
    # Block also asks for rd for absolute distances. DV_Mpc must ignore its value.
    def __init__(self,x,rd=147.):
        self.b=engine(x,'camb',True)
        self.rd=rd
    def get_background(self,z):
        return self.b.get_background(z)
    def get_rs_drag(self):
        return self.rd

def main():
    start=time.monotonic()
    out=Path(sys.argv[1])
    if out.exists():raise FileExistsError(out)
    g=engine(TRUTH,'class',False).get_background(Z)
    y=np.cbrt(Z*((1+Z)*g['DA'])**2*299792.458/g['H'])
    s=.01*y
    cov=np.outer(s,s)*(.3**np.abs(np.subtract.outer(np.arange(len(Z)),np.arange(len(Z)))))
    noise=np.random.default_rng(SEED).standard_normal((N,len(y)))@np.linalg.cholesky(cov).T
    pulls=[]
    lr=[]
    fit_records=[]
    max_error=0.
    for i,eps in enumerate(noise):
        f=pd.DataFrame(dict(z=Z,value=y+eps,sigma=s,observable='DV_Mpc'))
        b=Block('bao',f,cov)
        def res(x):return b.residuals(DistanceOnly(x))
        opt=least_squares(res,[70.,.30],bounds=([50.,.1],[90.,.5]),diff_step=1e-4,max_nfev=15)
        if not opt.success or np.any(opt.active_mask):raise ValueError(f'Fit {i} failed or hit boundary')
        if i%20==0:
            full=b.residuals(engine(opt.x,'camb',False))
            altered=b.residuals(DistanceOnly(opt.x,1000.))
            max_error=max(max_error,float(np.max(abs(full-opt.fun))),float(np.max(abs(altered-opt.fun))))
        sd=np.sqrt(np.diag(np.linalg.inv(opt.jac.T@opt.jac)))
        pulls.append((opt.x-TRUTH)/sd)
        lr.append(float(np.sum(res(TRUTH)**2)-2*opt.cost))
        fit_records.append([*opt.x,*sd,lr[-1]])
    x=np.asarray(pulls)
    counts=[]
    for p in MASS:
        k=np.sum(x**2<=chi2.ppf(p,1),axis=0).tolist()
        counts.append(k+[int(np.sum(np.array(lr)<=chi2.ppf(p,2)))])
    ok=all(a<=k<=b for (a,b),row in zip(WINDOWS,counts) for k in row)
    passed=bool(ok and max_error<1e-5 and max(abs(x.mean(0)))<=BIAS and min(lr)>-1e-8)
    report=dict(passed=passed,script_sha256=sha(__file__),dependency_sha256=sha(Path(__file__).with_name('reliability24.py')),
        seed=SEED,N=N,truth=TRUTH.tolist(),z=Z.tolist(),noiseless_DV_Mpc=y.tolist(),
        coverage=MASS,windows=WINDOWS,counts_H0_Om_joint=counts,max_mean_pull=BIAS,
        mean_pull=x.mean(0).tolist(),sd_pull=x.std(0,ddof=1).tolist(),
        full_solver_checks=10,max_residual_error=max_error,seconds=time.monotonic()-start,
        columns=['H0','Om','sd_H0','sd_Om','delta_chi2'],fits=fit_records)
    out.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
    print({k:v for k,v in report.items() if k!='fits'})
    return int(not passed)
if __name__=='__main__':sys.exit(main())
