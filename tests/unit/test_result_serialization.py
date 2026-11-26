import json
import unittest

from quantum_sdk.results import ExecutionResult
from quantum_sdk.serialization.results import (
    execution_result_from_dict,
    execution_result_from_json,
    execution_result_to_dict,
    execution_result_to_json,
)


class TestExecutionResultSerialization(unittest.TestCase):

    def make_result(self):
        return ExecutionResult(
            backend="qiskit-aer",
            shots=1024,
            counts={"00": 510, "11": 514},
            metadata={"provider": "qiskit-aer"},
        )

    def test_round_trip_dict(self):
        original = self.make_result()
        restored = execution_result_from_dict(
            execution_result_to_dict(original)
        )
        self.assertEqual(original, restored)

    def test_round_trip_json(self):
        original = self.make_result()
        restored = execution_result_from_json(
            execution_result_to_json(original)
        )
        self.assertEqual(original, restored)

    def test_probabilities_preserved(self):
        restored = execution_result_from_json(
            execution_result_to_json(self.make_result())
        )
        self.assertAlmostEqual(restored.probabilities["00"], 510 / 1024)
        self.assertAlmostEqual(restored.probabilities["11"], 514 / 1024)

    def test_mapping_is_serialized(self):
        data = execution_result_to_dict(self.make_result())
        self.assertIsInstance(data["counts"], dict)
        self.assertIsInstance(data["metadata"], dict)

    def test_schema_version(self):
        data = execution_result_to_dict(self.make_result())
        self.assertEqual(data["schema_version"], "1.0")

    def test_unsupported_version(self):
        data = execution_result_to_dict(self.make_result())
        data["schema_version"] = "99.0"
        with self.assertRaises(ValueError):
            execution_result_from_dict(data)

    def test_missing_field(self):
        data = execution_result_to_dict(self.make_result())
        del data["counts"]
        with self.assertRaises(ValueError):
            execution_result_from_dict(data)

    def test_extra_field(self):
        data = execution_result_to_dict(self.make_result())
        data["unexpected"] = True
        with self.assertRaises(ValueError):
            execution_result_from_dict(data)

    def test_invalid_counts(self):
        data = execution_result_to_dict(self.make_result())
        data["counts"] = {"00": -1}
        with self.assertRaises(ValueError):
            execution_result_from_dict(data)

    def test_counts_exceed_shots(self):
        data = execution_result_to_dict(self.make_result())
        data["counts"] = {"00": 1025}
        with self.assertRaises(ValueError):
            execution_result_from_dict(data)

    def test_invalid_backend(self):
        data = execution_result_to_dict(self.make_result())
        data["backend"] = ""
        with self.assertRaises(ValueError):
            execution_result_from_dict(data)

    def test_invalid_json(self):
        with self.assertRaises(json.JSONDecodeError):
            execution_result_from_json("{invalid json")

    def test_non_finite_json_constant(self):
        payload = '{"value": NaN}'
        with self.assertRaises(ValueError):
            execution_result_from_json(payload)

    def test_non_serializable_metadata(self):
        result = ExecutionResult(
            backend="test",
            shots=10,
            counts={"0": 10},
            metadata={"invalid": object()},
        )
        with self.assertRaises(TypeError):
            execution_result_to_json(result)

    def test_wrong_input_types(self):
        with self.assertRaises(TypeError):
            execution_result_to_dict("not a result")
        with self.assertRaises(TypeError):
            execution_result_from_json(123)


if __name__ == "__main__":
    unittest.main()
