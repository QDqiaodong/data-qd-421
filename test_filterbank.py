from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import TestCase
from demo import client, running


class Streaming(TestCase):
    def test_history_is_local_and_survives_longer_kernel(self):
        with running() as address, client(address) as first, client(address) as second:
            self.assertEqual(first(op='feed', samples=[4, 5])['samples'], [4, 5])
            second(op='tune', expected=0, taps=[1, 0, -1], divisor=1)
            self.assertEqual(first(op='feed', samples=[9, 3]), {'generation': 1, 'samples': [5, -2]})
            self.assertEqual(second(op='feed', samples=[9])['samples'], [9])

    def test_rejected_input_preserves_state(self):
        with running() as address, client(address) as send:
            send(op='tune', expected=0, taps=[1, -1], divisor=1)
            send(op='feed', samples=[12])
            self.assertIn('error', send(op='feed', samples=[8, True]))
            self.assertIn('error', send(op='tune', expected=1, taps=[1], divisor=0))
            self.assertIn('error', send(op='tune', expected=0, taps=[1], divisor=1))
            self.assertEqual(send(op='feed', samples=[15]), {'generation': 1, 'samples': [3]})

    def test_floor_and_saturation(self):
        with running() as address, client(address) as send:
            send(op='tune', expected=0, taps=[3], divisor=2)
            self.assertEqual(send(op='feed', samples=[-1, 32767, -32768])['samples'], [-2, 32767, -32768])

    def test_concurrent_tuners(self):
        gate = Barrier(2, timeout=3)
        with running() as address, ThreadPoolExecutor(2) as workers:
            def tune(weight):
                with client(address) as send:
                    gate.wait()
                    return send(op='tune', expected=0, taps=[weight], divisor=1)
            results = list(workers.map(tune, [3, 4]))
            self.assertCountEqual(results, [{'generation': 1}, {'error': 'stale generation'}])
            with client(address) as send:
                self.assertEqual(send(op='feed', samples=[1])['samples'], [3 + results.index({'generation': 1})])
