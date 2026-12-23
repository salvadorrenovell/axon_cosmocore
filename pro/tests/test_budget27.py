# SPDX-License-Identifier: GPL-3.0-only
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import emcee
import numpy as np
from PyQt6.QtWidgets import QApplication
from axon.gui import resources
from axon.gui.session_budget import Pace, TEXT
from axon.pipeline.runner import retained_samples


class Budget(unittest.TestCase):
    def test_pace(self):
        p = Pace(200, 300)
        self.assertIsNone(p.update(210, 300, 1500))
        self.assertIsNone(p.update(220, 300, 1520))
        self.assertIsNone(p.update(220, 300, 1530))
        self.assertIsNone(p.update(230, 400, 1540))
        self.assertEqual(p.update(230, 300, 1540), 140)
        self.assertEqual(p.update(240, 300, 1940), 120)
        self.assertEqual(p.update(300, 300, 2060), 0)

    def test_forecast(self):
        for row in TEXT.values():
            self.assertEqual(len(row.split("|")), 7)
        with patch.object(resources.Path, "read_text", side_effect=AssertionError):
            f = resources.estimate("Lite", 8, 5, 2, 1, Path.cwd(), "unknown")
            self.assertIn("960 B", f.text)
            self.assertIsNone(f.seconds)
        for value in [-1, 11]:
            with self.assertRaises(ValueError):
                resources.estimate(
                    "Precision", 4, 10, 1, 1, Path.cwd(), "unknown", remaining=value
                )
        f = resources.estimate(
            "Precision", 4, 10, 1, 1, Path.cwd(), "unknown", remaining=0
        )
        self.assertEqual((f.calls, f.seconds), (0, 0))

    def test_hdf_exact(self):
        with tempfile.TemporaryDirectory() as d:
            h = emcee.backends.HDFBackend(str(Path(d) / "benchmark.h5"))
            h.reset(8, 2)
            sampler = emcee.EnsembleSampler(8, 2, lambda x: -0.5 * x @ x, backend=h)
            sampler.random_state = np.random.RandomState(17).get_state()
            sampler.run_mcmc(np.random.default_rng(42).normal(size=(8, 2)), 19)
            for thin in [1, 2, 3, 7, 15]:
                cfg = SimpleNamespace(n_burn=4, n_thin=thin)
                with patch.object(
                    sampler, "get_chain", wraps=sampler.get_chain
                ) as read:
                    chain, flat = retained_samples(sampler, cfg)
                    read.assert_called_once_with(discard=4)
                np.testing.assert_array_equal(
                    flat, h.get_chain(discard=4, thin=thin, flat=True)
                )
                np.testing.assert_array_equal(
                    emcee.autocorr.integrated_time(chain, tol=0),
                    sampler.get_autocorr_time(discard=4, tol=0),
                )
                if thin == 1:
                    self.assertTrue(np.shares_memory(flat, chain))


class DesktopBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from axon.gui.studio import Studio

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        home = patch.object(Path, "home", return_value=self.folder)
        home.start()
        self.addCleanup(home.stop)
        self.window = Studio()
        self.addCleanup(self.window.close)
        self.window.precision_button.click()
        self.p = self.window.precision_panel
        self.addCleanup(self.clear)

    def clear(self):
        self.p.budget.finish()
        self.p.active = None

    def test_deadline(self):
        p = self.p
        self.assertEqual(p.budget.minutes.value(), 15)
        with patch("axon.gui.session_budget.monotonic", return_value=10) as clock:
            p.active = self.folder
            p.budget.begin(80, 100)
            clock.return_value = 909.9
            p.budget.tick()
            self.assertFalse((self.folder / "pause").exists())
            clock.return_value = 910
            p.budget.tick()
            self.assertTrue((self.folder / "pause").exists())
            self.assertFalse(p.budget.timer.isActive())
            self.assertTrue(p.budget.automatic)
            self.assertFalse(p.pause.isEnabled())

    def test_no_limit_or_stale_timer(self):
        p = self.p
        p.active = self.folder
        p.budget.minutes.setValue(0)
        p.budget.begin(0, 100)
        p.budget.started -= 100000
        p.budget.tick()
        self.assertFalse((self.folder / "pause").exists())
        p.budget.finish()
        p.budget.minutes.setValue(1)
        p.budget.begin(2, 100)
        p.budget.finish()
        p.budget.started -= 200
        p.budget.tick()
        self.assertFalse((self.folder / "pause").exists())

    def test_changed_resume(self):
        p = self.p
        p.selected = self.folder
        old = {"fingerprint": "old", "identity": {"job": {"steps": 100}}}
        p.result = (old, 10, None, None, None)
        for meta, end in [(dict(old, fingerprint="new"), 10), (old, 20)]:
            with (
                patch(
                    "axon.gui.precision_jobs.inspect_run",
                    return_value=(meta, end, None, None, None),
                ),
                patch("axon.gui.precision_jobs.launch_spec") as launch,
            ):
                p.begin(True)
                launch.assert_not_called()
                self.assertTrue(p.message.text())
