import unittest
import numpy as np
from axon.stats.paired import engine_weights, paired_intervals


class PairedTests(unittest.TestCase):
    def test_exact_odds(self):
        old = np.zeros((2,2))
        w, v, _ = engine_weights(np.log([1,3]), old, [[np.log(3),0],[0,0]])
        np.testing.assert_allclose(w,[.25,.75])
        np.testing.assert_allclose(v,[.5,.5])

    def test_common_offset(self):
        x = np.arange(24.).reshape(12,2)
        w,v,_ = engine_weights(np.arange(12.),x,x+1000.)
        np.testing.assert_allclose(w,v)
        for q in paired_intervals(x,w,v,np.arange(12)%3,100,49):
            np.testing.assert_allclose(q,0,atol=1.e-12)

    def test_reject(self):
        for x in [[[0.]],[[np.inf],[1.]],[[np.nan],[0.]]]:
            with self.assertRaises(ValueError):
                engine_weights([1,2],[[0],[0]],x)
        with self.assertRaises(ValueError):
            paired_intervals([[0],[1]],[1,1],[1,1],[1,2],2,10)

    def test_shift(self):
        x=np.linspace(-2,2,100).reshape(-1,1)
        w,v,_=engine_weights(np.zeros(100),x,2*x)
        ci,_=paired_intervals(x,w,v,np.arange(100)%4,500,4)
        self.assertGreater(ci[0,0],.5)