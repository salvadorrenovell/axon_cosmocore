"""Independent confirmatory seeds. Retain all runs, including individual batch flags."""
import json, tempfile, time, sys
from pathlib import Path
import coverage24 as cov
from reliability24 import np, sha
from scipy.stats import binomtest, chi2

SEEDS=range(240500,240510)
MARGINS=[.05,.025]
def main():
    out=Path(sys.argv[1])
    if out.exists():raise FileExistsError(out)
    start=time.monotonic()
    runs=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,seed in enumerate(SEEDS):
            cov.SEED=seed
            f=Path(tmp)/str(i)
            sys.argv[1]=str(f)
            cov.main()
            runs.append(json.loads(f.read_text('utf8')))
    data=np.vstack([r['fits'] for r in runs])
    pulls=(data[:,:2]-cov.TRUTH)/data[:,2:4]
    statistics=np.column_stack([pulls**2,data[:,4]])
    if not np.isfinite(statistics).all() or len(data)!=2000:raise ValueError('bad batch')
    rows=[]
    for p,margin in zip(cov.MASS,MARGINS):
        for j,label in enumerate(['H0','Om','joint']):
            threshold=chi2.ppf(p,2 if j==2 else 1)
            n=int((statistics[:,j]<=threshold).sum())
            # Replacing C with C/4 leaves the least-squares minimum in place.
            bad=int((statistics[:,j]*4<=threshold).sum())
            low,high=binomtest(n,len(data)).proportion_ci(confidence_level=1-.05/6,method='exact')
            rows.append(dict(parameter=label,nominal=p,allowed_margin=margin,count=n,
                lower=low,upper=high,negative_count=bad,
                passed=bool(low>=p-margin and high<=p+margin and bad/len(data)<p-margin)))
    passed=all(r['passed'] for r in rows) and max(abs(pulls.mean(0)))<=.1 and all(r['max_residual_error']<1e-5 for r in runs)
    report=dict(script_sha256=sha(__file__),N=len(data),interval_method='Clopper-Pearson, Bonferroni 6, family 95%',
        mean_pull=pulls.mean(0).tolist(),sd_pull=pulls.std(0,ddof=1).tolist(),mean_limit=.1,
        rows=rows,passed=bool(passed),seconds=time.monotonic()-start,batches=runs)
    out.write_text(json.dumps(report,indent=1,allow_nan=False),encoding='utf8')
    return int(not passed)
if __name__=='__main__':sys.exit(main())
