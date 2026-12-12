import unittest
from backup_check import review

class Health(unittest.TestCase):
    def test_state(self):
        data=dict(outcome='success',phase='complete',last_success_at=10000,remote={'version_id':'demo'})
        self.assertEqual(review(data,1,13600),[])
        for change in [dict(last_success_at=9999),dict(last_success_at=18000),dict(last_success_at=True),dict(outcome='failed'),dict(phase='preflight'),dict(remote={'version_id':'null'}),dict(remote=None)]:
            self.assertTrue(review(dict(data,**change),1,13600))
        for n in [0,-1,float('nan')]:
            with self.assertRaises(ValueError):review(data,n,13600)

