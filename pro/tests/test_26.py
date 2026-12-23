import tempfile,unittest,time,json
from pathlib import Path
from unittest.mock import patch
import numpy as np
from axon.config import AxonConfig,SamplerConfig
from axon.pipeline.campaign import Campaign,passes
from axon.pipeline.batch import Batch,job


def tiny(d):
    return AxonConfig(output_dir=d,datasets=['snia'],cross_check=False,
                      sampler=SamplerConfig(n_steps=40,n_burn=10))


class CampaignTests(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            c=tiny(d)
            first=Campaign(c,block=10)
            def stop(p,msg):
                if msg.startswith('Bloque') and first.meta['steps']==20:
                    first.stop.set()
            with self.assertRaises(InterruptedError):
                first.run(stop)
            cp=first.path/'checkpoint.npz'
            original=cp.read_bytes()
            resumed=Campaign(c,resume=cp)
            result=resumed.run()
            self.assertEqual(cp.read_bytes(),original)
            ref=Campaign(c,block=10)
            self.assertEqual(ref.run(),result)
            np.testing.assert_array_equal(ref.data['chain'],resumed.data['chain'])
            self.assertEqual(result['state'],'limit')
            with self.assertRaises(ValueError):
                Campaign(c,resume=ref.path/'checkpoint.npz').run()
            with patch('axon.pipeline.campaign.key',return_value='altered'):
                with self.assertRaises(ValueError):
                    Campaign(c,resume=cp).run()

    def test_checks(self):
        self.assertFalse(passes(dict(x=dict(rhat=None,bulk=900,tail=900))))
        self.assertFalse(passes(dict(x=dict(rhat=1.,bulk=900,tail=399))))
        self.assertTrue(passes(dict(x=dict(rhat=1.,bulk=900,tail=400))))
        with self.assertRaises(ValueError):
            Campaign(tiny('.'),True).estimate()
        self.assertEqual(Campaign(tiny('.')).estimate()['proposals'],240)

    def test_models(self):
        with tempfile.TemporaryDirectory() as d:
            jobs=[job(AxonConfig(model=m,datasets=[k],cross_check=False,
                 sampler=SamplerConfig(n_steps=5,n_burn=1,n_walkers=12)))
                 for m,k in [('LCDM','snia'),('wCDM','snia'),('LCDM','bao')]]
            b=Batch(jobs,d)
            b.run(lambda *a:None)
            tables=b.reliability['models']
            self.assertEqual(len(tables),1)
            rows=tables[0]
            self.assertEqual({r['k'] for r in rows},{3,4})
            self.assertEqual({r['id'] for r in rows},{1,2})
            self.assertEqual(rows[0]['delta'],0.)
            for r in rows:
                self.assertAlmostEqual(r['AIC_sample'],r['chi2_sample']+2*r['k'])

    def test_gui(self):
        from axon.gui.launcher import QApplication,ProfessionalMainWindow
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d,patch.object(Path,'home',return_value=Path(d)):
            w=ProfessionalMainWindow()
            w.tabs.setCurrentIndex(6)
            w.check['bao'].setChecked(False)
            w.cross.setChecked(False)
            page=w.campaign
            page.steps.setValue(100)
            page.burn.setValue(20)
            page.block.setValue(25)
            for estimate in [True,False]:
                page.launch(estimate)
                deadline=time.monotonic()+60
                while not page.steps.isEnabled() and time.monotonic()<deadline:
                    app.processEvents()
                    time.sleep(.02)
                self.assertTrue(page.steps.isEnabled())
                self.assertFalse(page.task.error,page.log.toPlainText())
            self.assertTrue((page.folder/'campaign.json').is_file())
            self.assertIn('Límite',page.log.toPlainText())
            w.close()
            app.processEvents()
