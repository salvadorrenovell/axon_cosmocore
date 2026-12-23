"""Versioned scientific regression for the AXON 2.7 benchmark."""
import csv
import hashlib
import json
import platform
from pathlib import Path

import camb
import numpy as np
import scipy
from scipy.special import softmax
from scipy.stats import multivariate_normal, truncnorm

from axon.config import AxonConfig
from axon.core.dual import compare
from axon.stats.bayes import cpl_volume, information_table, log_evidence
from axon.stats.paired import engine_weights
from .joint import blocks_for, digest, verify_component
from .precision import load_clik, point

EXTRA = {'LCDM': (), 'wCDM': ('w0',), 'oLCDM': ('Ok',), 'CPL': ('w0','wa')}
BASE = ('H0','Om','Obh2','ns','As','tau','A_planck')
PLANCK = ('lite','commander','simall','full')
KEYS = set(EXTRA) | set(PLANCK) | {'pairs','selection','full_ref','full_samples'}


def read(path):
    def unique(items):
        if len(dict(items)) != len(items):
            raise ValueError('Duplicate JSON keys')
        return dict(items)
    return json.loads(path.read_text('utf-8-sig'), object_pairs_hook=unique)


def inputs(config):
    spec = read(config)
    if (set(spec) != {'schema','datasets','data_hashes','inputs','backend'}
            or spec['schema'] != 1 or spec['backend'] not in ('clipy','clik')
            or spec['datasets'] != {'snia':'plus','bao':'desi'}
            or set(spec['inputs']) != KEYS):
        raise ValueError('Invalid AXON science v1 benchmark')
    files = {}
    for key, entry in spec['inputs'].items():
        path = (config.parent / entry['path']).resolve(strict=True)
        if set(entry) != {'path','digest'} or digest(path) != entry['digest']:
            raise ValueError(f'Input mismatch: {key}')
        files[key] = path
    return spec, files


def check(actual, reference, tol=1e-6):
    x, y = np.asarray(actual), np.asarray(reference)
    if x.shape != y.shape or not np.isfinite([x,y]).all() or np.max(abs(x-y)) > tol:
        raise ValueError(f'Regression mismatch: {actual} vs {reference}')
    return float(np.max(abs(x-y)))


def paired(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    report = {}
    for m in EXTRA:
        subset = [r for r in rows if r['model']==m]
        def col(key,subset=subset):
            return np.array([float(r[key]) for r in subset])
        def matrix(prefix):
            return np.column_stack([col(prefix+'_'+k) for k in ('plik','commander','simall','sn','bao')])
        w, v, delta = engine_weights(np.log(col('weight_full')), matrix('camb'), matrix('class'))
        err = check([w,v], [col('weight_camb'),col('weight_class')], 1e-11)
        check(-2*delta.sum(1), col('delta_chi2'), 1e-9)
        report[m] = dict(n=len(w), max_weight_error=err, max_abs_delta_chi2=max(abs(2*delta.sum(1))))
    if sum(r['n'] for r in report.values()) != len(rows):
        raise ValueError('Unknown pair model')
    return report


def evidence(files, ref):
    results = {s:{} for s in ref['scenarios']}
    for m, extra in EXTRA.items():
        with np.load(files[m],allow_pickle=False) as data:
            z, mu, cov, terms = [data[k] for k in ('z','mu','c','terms')]
            if m == 'LCDM':
                scale = np.array([.50,.00035,.00016,.005,.009,.008,.0025])
                h, matter, b, n, u, t, a = ([67.95,.0963,.02245,.966,2.935,.055,1.] + scale*z).T
                jac = np.log(1e-10*np.exp(u+2*t)*a**2)-3*np.log(h/100)
            else:
                x, jac = data['x'], data['jac']
                a = x[:,6]
        check(terms[:,5], -.5*((a-1)/.0025)**2, 1e-10)
        logj = jac + np.log([.50,.00035,.00016,.005,.009,.008,.0025]).sum()
        logj += sum(np.log(dict(Ok=.002,w0=.04,wa=.2)[k]) for k in extra)
        common = truncnorm.logpdf(a,-8,8,loc=1,scale=.0025)-np.log([40,.4,.006,.2,1.5e-9,.11]).sum()
        ratio = logj + common - multivariate_normal.logpdf(z,mean=mu,cov=cov)
        y = terms[:,:5].sum(1)
        for scenario, prior in ref['scenarios'].items():
            mask = np.ones(len(y),bool)
            volume = 1.
            for j,k in enumerate(extra,7):
                lo, hi = prior[k]
                mask &= (x[:,j]>=lo) & (x[:,j]<=hi)
                volume *= hi-lo
            if m == 'CPL':
                mask &= x[:,7]+x[:,8]<0
                volume = cpl_volume(prior['w0'],prior['wa'])
            r = np.where(mask,ratio-np.log(volume),-np.inf)
            value = log_evidence(y,log_prior_over_proposal=r)
            check(value,ref['estimates'][scenario][m]['logZ_relative_scale'],1e-9)
            results[scenario][m] = dict(logZ=value,n=len(y),inside=int(mask.sum()))
    for scenario, entries in results.items():
        for m, prob in zip(entries,softmax([v['logZ'] for v in entries.values()])):
            check(prob,ref['estimates'][scenario][m]['prob_equal'],1e-9)
            entries[m]['prob_equal'] = prob
    return results


def terms(result):
    return [*result['loglike_by_file'],result['geometry']['snia'],result['geometry']['bao']]


def full_test(files, likes, blocks):
    from .plik_full import Plik
    from axon.core.boltzmann import BoltzmannCode
    ref = read(files['full_ref'])
    with files['full_samples'].open() as stream:
        row = next(csv.DictReader(stream))
    params = dict({k:float(row[k]) for k in BASE[:-1]},mnu=.06,Neff=3.046)
    nuisance = ref['fixed'] | {k:float(row[k]) for k in ['A_planck',*ref['free']]}
    result = point([likes[3],*likes[1:3]],'LCDM',params,nuisance,blocks=blocks)
    error = check(terms(result),ref['point_replay'][0]['expected'])
    p = Plik(likes[3],ref['priors'])
    solver = BoltzmannCode('LCDM').solver
    solver.setup_model(params,'lcdm')
    solver.pars.set_for_lmax(2508,lens_potential_accuracy=1)
    cl = camb.get_results(solver.pars).get_lensed_scalar_cls(lmax=2508,CMB_unit='muK',raw_cl=True)
    normal = np.random.default_rng(ref['seed']).standard_normal((ref['draws'],len(p.free)))
    samples, _, _, integral = p.integrate(cl[:,[0,1,3]].T,nuisance['A_planck'],normal)
    check(len(samples),int(row['valid_inner']))
    check(integral,float(row['full_log_integral_relative']))
    return dict(point=result,max_error=error,seed=ref['seed'],draws=len(normal),
                valid=len(samples),log_integral_relative=integral)


def run(config, out):
    from astropy.io import fits
    if out.exists():
        raise FileExistsError(out)
    spec, files = inputs(config)
    blocks = blocks_for(spec['datasets'])
    hashes = {b.kind:hashlib.sha256(b.frame.to_csv(index=False).encode()+b.cov.tobytes()).hexdigest() for b in blocks}
    if hashes != spec['data_hashes']:
        raise ValueError('Geometry data mismatch')
    ref = read(files['selection'])
    replay = dict(paired=paired(files['pairs']),evidence=evidence(files,ref))
    likes = load_clik([files[k] for k in PLANCK],spec['backend'])
    controls = {}
    for k, like in zip(PLANCK,likes,strict=True):
        folder = files[k]/'clik'
        vector = fits.getdata(folder/'check_param').astype(float).ravel()
        expected = float(next(r.split()[2] for r in (folder/'_mdb').read_text().splitlines() if r.startswith('check_value ')))
        controls[k] = verify_component(like,vector,expected)
    direct, scores = {}, {}
    for m, extra in EXTRA.items():
        optimum = max(ref['optimization'][m+'_cal'],key=lambda t:t['loglike'])
        params = dict(zip(BASE+extra,optimum['x'],strict=True),mnu=.06,Neff=3.046)
        a = params.pop('A_planck')
        result = point(likes[:3],m,params,{'A_planck':a},blocks=blocks)
        values = terms(result)+[-.5*((a-1)/.0025)**2]
        error = check(values,optimum['terms'])
        scores[m] = sum(values)
        dual = compare(AxonConfig(model=m),params,grow=True)
        if dual['flags']:
            raise ValueError(f"{m} failed dual checks {dual['flags']}")
        direct[m] = dict(point=result,max_error=error,dual=dual)
    table = information_table(scores,{m:8+len(v) for m,v in EXTRA.items()},2272)
    for m,row in table.items():
        for key,value in row.items():
            check(value,ref['fits']['calibrated'][m][key],1e-5)
    root = Path(__file__).resolve().parents[2]
    report = dict(schema=1,benchmark_passed=True,config=spec,controls=controls,
                  lite=direct,full_LCDM=full_test(files,likes,blocks),replay=replay,
                  calibrated=table,versions=dict(python=platform.python_version(),camb=camb.__version__,
                  numpy=np.__version__,scipy=scipy.__version__,backend=type(likes[0]).__module__),
                  code={p.relative_to(root).as_posix():digest(p) for p in
                        [root/'axon_cli.py',root/'engines/class/axon_class.exe',*(root/'axon').rglob('*.py')]})
    payload = json.dumps(report,indent=2,sort_keys=True,allow_nan=False)
    out.mkdir(parents=True)
    (out/'science.json').write_bytes(payload.encode())
    print(out/'science.json')
