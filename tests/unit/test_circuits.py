import math
import unittest
from dataclasses import FrozenInstanceError

from quantum_sdk import (
    CircuitSpec,
    Gate,
    Measurement,
    QuantumCircuit,
)


class TestGates(unittest.TestCase):
    def test_all_supported_gates(self):
        gates = [
            Gate("I", (0,)), Gate("X", (0,)),
            Gate("Y", (0,)), Gate("Z", (0,)),
            Gate("H", (0,)), Gate("S", (0,)),
            Gate("T", (0,)), Gate("RX", (0,), (1.0,)),
            Gate("RY", (0,), (1.0,)), Gate("RZ", (0,), (1.0,)),
            Gate("CX", (0, 1)), Gate("CZ", (0, 1)),
            Gate("SWAP", (0, 1)), Gate("CCX", (0, 1, 2)),
        ]
        self.assertEqual(len(gates), 14)

    def test_gate_name_normalization(self):
        self.assertEqual(Gate("h", (0,)).name, "H")

    def test_unknown_gate_rejected(self):
        with self.assertRaises(ValueError):
            Gate("INVALID", (0,))

    def test_wrong_arity_rejected(self):
        with self.assertRaises(ValueError):
            Gate("CX", (0,))

    def test_duplicate_qubits_rejected(self):
        with self.assertRaises(ValueError):
            Gate("CX", (0, 0))

    def test_negative_qubit_rejected(self):
        with self.assertRaises(ValueError):
            Gate("H", (-1,))

    def test_rotation_requires_parameter(self):
        with self.assertRaises(ValueError):
            Gate("RX", (0,))

    def test_non_finite_parameter_rejected(self):
        with self.assertRaises(ValueError):
            Gate("RY", (0,), (math.inf,))

    def test_fixed_gate_rejects_parameter(self):
        with self.assertRaises(ValueError):
            Gate("H", (0,), (1.0,))


class TestCircuit(unittest.TestCase):
    def test_bell_circuit(self):
        spec = (
            QuantumCircuit(2)
            .h(0)
            .cx(0, 1)
            .measure_all()
            .build()
        )
        self.assertEqual(spec.num_qubits, 2)
        self.assertEqual([g.name for g in spec.gates], ["H", "CX"])
        self.assertEqual(len(spec.measurements), 2)
        self.assertEqual(spec.num_clbits, 2)

    def test_invalid_qubit_count(self):
        for count in (0, 33, -1, True):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    QuantumCircuit(count)

    def test_gate_outside_circuit(self):
        with self.assertRaises(ValueError):
            CircuitSpec(2, (Gate("H", (2,)),))

    def test_duplicate_measurement_rejected(self):
        with self.assertRaises(ValueError):
            CircuitSpec(
                2,
                measurements=(Measurement(0, 0), Measurement(0, 1)),
            )

    def test_duplicate_classical_bit_rejected(self):
        with self.assertRaises(ValueError):
            CircuitSpec(
                2,
                measurements=(Measurement(0, 0), Measurement(1, 0)),
            )

    def test_immutable_specification(self):
        spec = QuantumCircuit(1).h(0).build()
        with self.assertRaises(FrozenInstanceError):
            spec.num_qubits = 2


if __name__ == "__main__":
    unittest.main()
