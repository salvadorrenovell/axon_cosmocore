import json
from pathlib import Path
import tempfile
import unittest

from axon.pipeline.science import check, inputs, read, run, KEYS
from axon.pipeline.joint import digest


class Science07(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'config.json'
        self.data = self.root/'fixture'
        self.data.write_bytes(b'original')
        self.spec = dict(schema=1, backend='clipy', datasets=dict(snia='plus',bao='desi'),
                         data_hashes={}, inputs={k:dict(path='fixture',digest=digest(self.data)) for k in KEYS})
        self.path.write_text(json.dumps(self.spec))

    def test_hash_and_resolution(self):
        self.assertEqual(inputs(self.path)[1]['pairs'],self.data.resolve())
        self.data.write_bytes(b'mutation')
        with self.assertRaisesRegex(ValueError,'Input mismatch'):
            inputs(self.path)

    def test_missing(self):
        self.data.unlink()
        with self.assertRaises(FileNotFoundError):
            inputs(self.path)

    def test_unknown_option(self):
        self.path.write_text(json.dumps(dict(self.spec,skip=True)))
        with self.assertRaises(ValueError):
            inputs(self.path)

    def test_duplicate(self):
        self.path.write_text('{"schema":1,"schema":2}')
        with self.assertRaises(ValueError):
            read(self.path)

    def test_tolerance(self):
        for v in (float('nan'),float('inf'),.001,[0]):
            with self.assertRaises(ValueError):
                check(v,0.)
        self.assertLess(check(.0000001,0.),1e-6)

    def test_existing_destination(self):
        with self.assertRaises(FileExistsError):
            run(self.path,self.root)
        self.assertEqual(read(self.path), self.spec)
