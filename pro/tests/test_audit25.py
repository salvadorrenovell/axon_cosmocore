"""Regression tests for the 2.7 desktop, runner and compatibility APIs."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from axon.config import AxonConfig, SamplerConfig
from axon.gui.catalog import load_entry
from axon.gui.posterior_data import read_posterior
from axon.gui.precision_jobs import inspect_run, design
from axon.pipeline.runner import AxonRunner
from axon.samplers import DynestySampler, EmceeSampler


class Audit25(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'run.json'

    def test_alias(self):
        self.assertEqual(AxonConfig(sampler_type='nested').sampler_type, 'dynesty')

    def test_old_nested_output(self):
        values = np.arange(20).reshape(-1, 2)
        f = self.root/'samples.csv'
        np.savetxt(f, values, delimiter=',', header='H0,Om', comments='')
        m = dict(status='complete', inputs={}, parameters=['H0','Om'],
                 quantiles_16_50_84=np.percentile(values,[16,50,84],axis=0).tolist(),
                 config=dict(model='LCDM',datasets=['bao'],physics=dict(theory_engine='camb'),
                             sampler_type='nested',sampler=dict(n_burn=2)),
                 artifacts={'samples.csv':hashlib.sha256(f.read_bytes()).hexdigest()})
        self.path.write_text(json.dumps(m))
        np.testing.assert_array_equal(read_posterior(self.root).points, values)

    def test_invalid_controls(self):
        for opts in [dict(n_steps=1.5,n_burn=0),dict(n_threads=True),dict(n_burn=-1),
                     dict(n_thin=0),dict(dlogz_target=float('nan')),dict(n_live=50.1),
                     dict(n_threads=0),dict(dlogz_target=float('inf'))]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                AxonRunner(AxonConfig(sampler=SamplerConfig(**opts)))

    def test_unsupported_parallel(self):
        with self.assertRaises(ValueError):
            AxonRunner(AxonConfig(sampler=SamplerConfig(use_mpi=True)))
        with self.assertRaises(ValueError):
            AxonRunner(AxonConfig(sampler_type='dynesty',sampler=SamplerConfig(n_threads=2)))

    def test_seed(self):
        for seed in [-1,2**32,False,3.5]:
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                AxonRunner(AxonConfig(random_seed=seed))

    def test_reordered_precision(self):
        job = design('LCDM',True,dict(walkers=16,steps=5000,burn=1000,block=4,seed=24))
        names = list(job['bounds'])
        ident = dict(parameters=names,job=job,model='LCDM',checks=[],data={})
        fingerprint = hashlib.sha256(json.dumps(ident,sort_keys=True).encode()).hexdigest()
        job['bounds'] = dict(reversed(list(job['bounds'].items())))
        self.path.write_text(json.dumps(dict(status='interrupted',identity=ident,fingerprint=fingerprint)))
        for func, arg in [(load_entry,self.path),(inspect_run,self.root)]:
            with self.subTest(func=func.__name__),self.assertRaisesRegex(ValueError,'orden|Orden'):
                func(arg)

    def test_foreign_labels(self):
        for cls in [EmceeSampler,DynestySampler]:
            for label in ['../bad',r'a\b','C:bad','']:
                with self.subTest(label=label,cls=cls.__name__),self.assertRaises(ValueError):
                    cls(sum,['H0'],SamplerConfig(),str(self.root),label)

    def test_legacy_cache(self):
        # A harmless serialized integer, never an executable object.
        f = self.root/'old_dynesty_results.pkl'
        f.write_bytes(b'I7\n.')
        obj = DynestySampler(sum,['H0'],SamplerConfig(),str(self.root),'old')
        with self.assertRaises(FileExistsError):
            obj.run(False)
        self.assertEqual(f.read_bytes(),b'I7\n.')

    def test_errors_propagate(self):
        def broken(x):
            raise RuntimeError('fixture failure')
        obj = DynestySampler(broken,['H0'],SamplerConfig(),str(self.root))
        with self.assertRaisesRegex(RuntimeError,'fixture failure'):
            obj._logl_wrapper([67.])

    def test_metadata_commit(self):
        from axon.pipeline.runner import save_manifest
        self.path.write_bytes(b'original')
        with patch.object(Path,'replace',side_effect=OSError('busy')):
            with self.assertRaises(OSError):
                save_manifest(self.path,dict(status='running'))
        self.assertEqual(self.path.read_bytes(),b'original')
        self.assertEqual(list(self.root.iterdir()),[self.path])

    def test_large_summary_integrity(self):
        from axon.pipeline.runner import save_manifest
        m = dict(status='complete',inputs={},parameters=['H0','Om'],
            config=dict(model='LCDM',datasets=['bao'],sampler_type='emcee',physics=dict(theory_engine='camb')),
            quantiles_16_50_84=[[60,.2],[67,.3],[70,.4]])
        save_manifest(self.path,m)
        self.assertEqual(load_entry(self.path).intervals['H0'][1],67)
        altered=json.loads(self.path.read_bytes())
        altered['quantiles_16_50_84'][1][0]=69
        self.path.write_text(json.dumps(altered))
        with self.assertRaises(ValueError):
            load_entry(self.path)

    def test_batch_checks_hashes(self):
        from axon.stats.replication import audit
        from axon.pipeline.batch import Batch, job
        cfg=AxonConfig(datasets=['snia'],cross_check=False,
            sampler=SamplerConfig(n_walkers=8,n_steps=3,n_burn=1))
        batch=Batch([job(cfg)],self.root)
        batch.run(lambda *a:None)
        self.assertEqual(batch.rows[0]['state'],'complete')
        sample=batch.path/batch.rows[0]['directory']/'samples.csv'
        sample.write_bytes(sample.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'huella|Huella'):
            audit(batch.path,batch.rows)

    def test_emcee_no_spurious_ess(self):
        with np.errstate(all='ignore'):
            obj=EmceeSampler(sum,['H0'],SamplerConfig(n_walkers=6,n_steps=2,n_burn=1),str(self.root))
            result=obj.run(False)
        self.assertIsNone(result['diagnostics']['ess'])

    def test_emcee_no_reuse(self):
        cfg=SamplerConfig(n_walkers=6,n_steps=3,n_burn=1)
        obj=EmceeSampler(sum,['H0'],cfg,str(self.root))
        obj.run(False)
        with self.assertRaises(FileExistsError):
            EmceeSampler(sum,['H0'],cfg,str(self.root)).run(False)

    def test_npz(self):
        from types import SimpleNamespace
        obj=DynestySampler(sum,['H0'],SamplerConfig(),str(self.root))
        data=SimpleNamespace(logz=np.array([0.]),logzerr=np.array([.1]),
            logwt=np.log([.4,.6]),samples=np.array([[65.],[69.]]),ncall=np.array([1,1]))
        with patch.object(obj,'_run_sampler',return_value=data):
            obj.run(False)
        with np.load(obj._results_path,allow_pickle=False) as archive:
            np.testing.assert_array_equal(archive['samples_raw'],data.samples)
            self.assertEqual(archive['parameters'].tolist(),['H0'])
        with self.assertRaises(FileExistsError):
            obj.run(False)

    def test_explicit_resume(self):
        opts=dict(n_walkers=6,n_burn=1)
        def run(steps,fn,resume):
            cfg=SamplerConfig(n_steps=steps,**opts)
            sampler=EmceeSampler(fn,['H0'],cfg,str(self.root))
            return sampler.run(False,resume=resume)
        first=run(4,sum,False)
        with self.assertRaises(ValueError):
            run(7,lambda x:sum(x)+1,True)
        final=run(7,sum,True)
        np.testing.assert_array_equal(first['chain'],final['chain'][:,:3,:])
        self.assertEqual(final['chain'].shape,(6,6,1))

    def test_finite_records_only(self):
        from axon.run_integrity import save_manifest
        with self.assertRaises(ValueError):
            save_manifest(self.path,dict(value=float('nan')))
        self.assertFalse(self.path.exists())

    def test_scientific_export(self):
        from axon.io.export import generate_latex_table
        f = self.root/'report.tex'
        result = dict(samples=np.array([[2e-9,1.],[2.2e-9,2.]]),param_names=['As','Omega_extra'])
        generate_latex_table(result,str(f))
        raw=f.read_text('utf8')
        self.assertIn('2.1e-09',raw)
        self.assertIn(r'Omega\_extra',raw)

    def test_reject_bad_exports(self):
        from axon.io.export import generate_latex_table,generate_pdf_report
        f=self.root/'report'
        for fn in [generate_latex_table,generate_pdf_report]:
            for params,x in [(['H0'],[[np.nan]]),(['H0'],[[1.,2.]]),(['a','a'],[[0.,1.]])]:
                with self.subTest(fn=fn.__name__,params=params):
                    f.write_bytes(b'original')
                    with self.assertRaises(ValueError):
                        fn(dict(param_names=params,samples=np.array(x)),str(f))
                    self.assertEqual(f.read_bytes(),b'original')

    def test_export_write_failure(self):
        from axon.io.export import generate_pdf_report
        f=self.root/'result.pdf'
        f.write_bytes(b'original')
        with patch('axon.io.export.PdfPages.savefig',side_effect=OSError('full')):
            with self.assertRaises(OSError):
                generate_pdf_report(dict(param_names=['H0'],samples=np.array([[65.],[70.]])),str(f))
        self.assertEqual(f.read_bytes(),b'original')
