import unittest

from quantum_sdk.algorithms.shor import ShorFactorizer, ShorResult
from quantum_sdk.backends import Backend
from quantum_sdk.circuits import CircuitSpec
from quantum_sdk.results import ExecutionResult


class FakeBackend(Backend):
    @property
    def name(self):
        return "fake-shor"

    def run(self, circuit: CircuitSpec, shots: int = 1024):
        if not isinstance(circuit, CircuitSpec):
            raise TypeError("CircuitSpec richiesto")

        # Esiti compatibili con le fasi 1/4 e 3/4.
        return ExecutionResult(
            backend=self.name,
            shots=shots,
            counts={"0100": shots // 2, "1100": shots - shots // 2},
            metadata={"test": True},
        )


class TestShorFactorizer(unittest.TestCase):
    def setUp(self):
        self.factorizer = ShorFactorizer(FakeBackend())

    def test_build_circuit(self):
        circuit = ShorFactorizer.build_circuit()

        self.assertIsInstance(circuit, CircuitSpec)
        self.assertEqual(circuit.num_qubits, 6)
        self.assertEqual(len(circuit.measurements), 4)

    def test_candidate_period(self):
        candidates = ShorFactorizer._candidate_periods(
            {"0100": 100, "1100": 100}
        )
        self.assertIn(4, candidates)

    def test_derive_factors(self):
        self.assertEqual(
            ShorFactorizer._derive_factors(4),
            (3, 5),
        )

    def test_factor(self):
        result = self.factorizer.factor(shots=1000)

        self.assertIsInstance(result, ShorResult)
        self.assertEqual(result.number, 15)
        self.assertEqual(result.period, 4)
        self.assertEqual(result.factors, (3, 5))
        self.assertTrue(result.success)
        self.assertEqual(result.backend, "fake-shor")

    def test_reject_unsupported_number(self):
        with self.assertRaises(ValueError):
            self.factorizer.factor(number=21)

    def test_reject_invalid_shots(self):
        with self.assertRaises(ValueError):
            self.factorizer.factor(shots=0)


if __name__ == "__main__":
    unittest.main()
