import unittest

from quantum_sdk.backends import Backend, BackendManager
from quantum_sdk.circuits import QuantumCircuit
from quantum_sdk.results import ExecutionResult


class MockBackend(Backend):
    @property
    def name(self):
        return "mock"

    def run(self, circuit, shots=1024):
        return ExecutionResult("mock", shots, {"00": shots})


class TestBackendManager(unittest.TestCase):
    def setUp(self):
        self.manager = BackendManager()
        self.backend = MockBackend()

    def test_register_and_get(self):
        self.manager.register(self.backend)
        self.assertIs(self.manager.get("mock"), self.backend)

    def test_duplicate_registration_rejected(self):
        self.manager.register(self.backend)
        with self.assertRaises(ValueError):
            self.manager.register(self.backend)

    def test_invalid_backend_rejected(self):
        with self.assertRaises(TypeError):
            self.manager.register(object())

    def test_missing_backend_rejected(self):
        with self.assertRaises(KeyError):
            self.manager.get("missing")

    def test_unregister(self):
        self.manager.register(self.backend)
        removed = self.manager.unregister("mock")
        self.assertIs(removed, self.backend)
        self.assertEqual(len(self.manager), 0)

    def test_list_backends(self):
        self.manager.register(self.backend)
        self.assertEqual(self.manager.list_backends(), ("mock",))

    def test_mock_execution(self):
        self.manager.register(self.backend)
        circuit = QuantumCircuit(2).h(0).cx(0, 1).measure_all().build()
        result = self.manager.get("mock").run(circuit, shots=100)
        self.assertEqual(result.counts["00"], 100)
        self.assertEqual(result.backend, "mock")


if __name__ == "__main__":
    unittest.main()
