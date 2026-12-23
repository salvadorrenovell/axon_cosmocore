import os
import subprocess
import sys
import unittest


class Quality21(unittest.TestCase):
    def test_lazy_desktop_exports(self):
        subprocess.run([sys.executable, "-c", """
import sys
import axon.gui.launcher as launcher
assert 'axon.gui.studio' not in sys.modules
from axon.gui.launcher import ProfessionalMainWindow, PipBoyWindow
from axon.gui import studio
assert ProfessionalMainWindow is studio.ProfessionalMainWindow
assert PipBoyWindow is studio.PipBoyWindow
assert not hasattr(launcher, 'unknown_window')
"""], check=True, timeout=90)

    @unittest.skipUnless(os.name == "nt", "Windows queue control")
    def test_monitor(self):
        from watch21 import classify
        steps = dict.fromkeys(range(4), 5000)
        self.assertEqual(classify(False, 'finished', steps, 0), 'verify')
        self.assertEqual(classify(True, 'finished', steps, 0), 'running')
        for partial in ({}, {1:5000}, {**steps, 2:4999}):
            self.assertEqual(classify(False, 'finished', partial, 0), 'stopped')
        for active, state, age, expected in [
            (True,'running',899,'running'), (True,'running',900,'stalled'),
            (False,'running',10,'stopped'), (False,'paused',30,'paused'),
            (True,'checking',900,'checking'), (True,'error',0,'error')]:
            self.assertEqual(classify(active,state,steps,age),expected)
