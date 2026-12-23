import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import h5py
from axon.pipeline.joint import staging


class AtomicSnapshot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'chain.h5'
        with staging(self.path) as f:
            f.attrs['committed'] = 1
            f['1/x'] = [1.,2.]
        self.original = self.path.read_bytes()

    def preserved(self):
        self.assertEqual(self.original,self.path.read_bytes())
        self.assertFalse(self.path.with_suffix('.pending').exists())

    def test_partial(self):
        with self.assertRaises(RuntimeError):
            with staging(self.path) as f:
                f['2/x'] = [3.,4.]
                f.flush()
                self.assertEqual(self.original,self.path.read_bytes())
                raise RuntimeError('partial')
        self.preserved()

    def test_sync_error(self):
        with patch('axon.pipeline.joint.os.fsync',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                with staging(self.path) as f:
                    f.attrs['committed'] = 2
        self.preserved()

    def test_replace_error(self):
        with patch('axon.pipeline.joint.os.replace',side_effect=PermissionError()):
            with self.assertRaises(PermissionError):
                with staging(self.path) as f:
                    f.attrs['committed'] = 2
        self.preserved()

    def test_publish(self):
        with staging(self.path) as f:
            f['2/x'] = [3.,4.]
            f.attrs['committed'] = 2
        with h5py.File(self.path,'r') as f:
            self.assertEqual(f.attrs['committed'],2)
            self.assertEqual(f['1/x'][0],1.)
            self.assertEqual(f['2/x'][0],3.)
