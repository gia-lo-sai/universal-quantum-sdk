import json
import unittest

from quantum_sdk.circuits import QuantumCircuit
from quantum_sdk.serialization.circuits import (
    circuit_from_dict,
    circuit_from_json,
    circuit_to_dict,
    circuit_to_json,
)


class TestCircuitSerialization(unittest.TestCase):

    def make_bell_circuit(self):
        circuit = QuantumCircuit(2)
        circuit.h(0)
        circuit.cx(0, 1)
        circuit.measure_all()
        return circuit.build()

    def test_round_trip_dict(self):
        original = self.make_bell_circuit()
        restored = circuit_from_dict(circuit_to_dict(original))
        self.assertEqual(original, restored)

    def test_round_trip_json(self):
        original = self.make_bell_circuit()
        payload = circuit_to_json(original)
        restored = circuit_from_json(payload)
        self.assertEqual(original, restored)

    def test_parameterized_gate_round_trip(self):
        circuit = QuantumCircuit(1)
        circuit.rx(1.5707963267948966, 0)
        original = circuit.build()
        restored = circuit_from_json(circuit_to_json(original))
        self.assertEqual(original, restored)

    def test_empty_circuit_round_trip(self):
        original = QuantumCircuit(2).build()
        restored = circuit_from_json(circuit_to_json(original))
        self.assertEqual(original, restored)

    def test_schema_version(self):
        data = circuit_to_dict(self.make_bell_circuit())
        self.assertEqual(data["schema_version"], "1.0")

    def test_unsupported_version(self):
        data = circuit_to_dict(self.make_bell_circuit())
        data["schema_version"] = "99.0"
        with self.assertRaises(ValueError):
            circuit_from_dict(data)

    def test_missing_field(self):
        data = circuit_to_dict(self.make_bell_circuit())
        del data["gates"]
        with self.assertRaises(ValueError):
            circuit_from_dict(data)

    def test_extra_field(self):
        data = circuit_to_dict(self.make_bell_circuit())
        data["unexpected"] = True
        with self.assertRaises(ValueError):
            circuit_from_dict(data)

    def test_invalid_gate(self):
        data = circuit_to_dict(self.make_bell_circuit())
        data["gates"][0]["name"] = "UNKNOWN"
        with self.assertRaises(ValueError):
            circuit_from_dict(data)

    def test_invalid_measurement(self):
        data = circuit_to_dict(self.make_bell_circuit())
        data["measurements"][0]["qubit"] = -1
        with self.assertRaises(ValueError):
            circuit_from_dict(data)

    def test_invalid_json(self):
        with self.assertRaises(json.JSONDecodeError):
            circuit_from_json("{invalid json")

    def test_non_finite_json_constant(self):
        with self.assertRaises(ValueError):
            circuit_from_json('{"value": NaN}')

    def test_wrong_input_types(self):
        with self.assertRaises(TypeError):
            circuit_to_dict("not a circuit")
        with self.assertRaises(TypeError):
            circuit_from_json(123)


if __name__ == "__main__":
    unittest.main()
