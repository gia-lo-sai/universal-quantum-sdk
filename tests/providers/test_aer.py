import importlib.util
import unittest

if (
    importlib.util.find_spec("qiskit") is None
    or importlib.util.find_spec("qiskit_aer") is None
):
    raise unittest.SkipTest("Qiskit Aer non installato")

from quantum_sdk.circuits import QuantumCircuit
from quantum_sdk.providers.aer import AerBackend


class TestAerBackend(unittest.TestCase):

    def setUp(self):
        self.backend = AerBackend()

    def test_backend_name(self):
        self.assertEqual(self.backend.name, "qiskit-aer")

    def test_bell_circuit(self):
        circuit = (
            QuantumCircuit(2)
            .h(0)
            .cx(0, 1)
            .measure_all()
            .build()
        )
        result = self.backend.run(circuit, shots=2048)

        self.assertEqual(result.backend, "qiskit-aer")
        self.assertEqual(result.shots, 2048)
        self.assertEqual(sum(result.counts.values()), 2048)
        self.assertTrue(set(result.counts).issubset({"00", "11"}))
        self.assertGreater(result.counts.get("00", 0), 0)
        self.assertGreater(result.counts.get("11", 0), 0)

    def test_deterministic_x_gate(self):
        circuit = (
            QuantumCircuit(1)
            .x(0)
            .measure_all()
            .build()
        )
        result = self.backend.run(circuit, shots=256)
        self.assertEqual(dict(result.counts), {"1": 256})

    def test_rejects_invalid_shots(self):
        circuit = QuantumCircuit(1).measure_all().build()
        with self.assertRaises(ValueError):
            self.backend.run(circuit, shots=0)

    def test_rejects_unmeasured_circuit(self):
        circuit = QuantumCircuit(1).h(0).build()
        with self.assertRaises(ValueError):
            self.backend.run(circuit, shots=100)


if __name__ == "__main__":
    unittest.main()
