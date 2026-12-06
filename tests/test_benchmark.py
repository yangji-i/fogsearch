import unittest
import numpy as np
from fogsearch.benchmark import make_world, simulate, line_clear, bootstrap


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = make_world(30001, 2)

    def test_wall_visibility(self):
        ob = np.zeros((12, 12), bool)
        ob[:, 5] = True
        self.assertFalse(line_clear(ob, (4, 3), (4, 7)))
        ob[4, 5] = False
        self.assertTrue(line_clear(ob, (4, 3), (4, 7)))

    def test_connected_and_true_oracle(self):
        w = self.world
        self.assertTrue(np.isfinite(w.distance).all())
        lower = w.distance[w.start, w.visible[:, w.target]].min()
        result, _, _ = simulate(w, 'bearing', policy='oracle')
        self.assertEqual(lower, result['rounds'])

    def test_blind_invariant_to_sensor_and_attack(self):
        a, trace_a, _ = simulate(self.world, 'bearing', policy='blind', trace=True)
        b, trace_b, _ = simulate(self.world, 'range', attack='coherent', policy='blind', trace=True)
        self.assertEqual(a['rounds'], b['rounds'])
        self.assertEqual([f['pos'] for f in trace_a], [f['pos'] for f in trace_b])

    def test_paths_and_reproducibility(self):
        a, trace, _ = simulate(self.world, 'bearing', attack='random', trace=True)
        b, _, _ = simulate(self.world, 'bearing', attack='random')
        self.assertEqual(a, b)
        for x, y in zip(trace, trace[1:]):
            self.assertEqual(sum(abs(i-j) for i, j in zip(x['pos'], y['pos'])), 1)
            self.assertFalse(self.world.obstacles[tuple(y['pos'])])

    def test_perfect_checker_uses_fooled_not_attack_schedule(self):
        r, _, _ = simulate(self.world, 'range', attack='random', policy='perfect')
        self.assertEqual(r['flagged'], r['fooled'])
        self.assertEqual(r['honest_flagged'], 0)

    def test_bootstrap_paired_constant(self):
        self.assertEqual(bootstrap([3]*10), [3., 3., 3.])


if __name__ == '__main__':
    unittest.main()
