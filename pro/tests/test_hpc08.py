import unittest
from axon.pipeline.mpi_benchmark import validate


class Allocation(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(host=h,node=n,runtime='v1',error=None)
                     for n,h in enumerate(('control','a','b'))]

    def test_two_workers(self):
        validate(self.rows,2)

    def test_coordinator_not_counted(self):
        with self.assertRaises(ValueError):
            validate(self.rows[:2],2)

    def test_alias(self):
        self.rows[2]['node']=1
        with self.assertRaises(ValueError):
            validate(self.rows,2)

    def test_duplicate_hostname(self):
        self.rows[2]['host']='a'
        with self.assertRaises(ValueError):
            validate(self.rows,2)

    def test_mixed_environment(self):
        self.rows[0]['runtime']='v0'
        with self.assertRaises(ValueError):
            validate(self.rows,2)
