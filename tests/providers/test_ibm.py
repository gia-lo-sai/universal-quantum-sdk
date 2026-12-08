import importlib.util
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

if (
    importlib.util.find_spec("qiskit") is None
    or importlib.util.find_spec("qiskit_ibm_runtime") is None
):
    raise unittest.SkipTest("IBM Quantum dependencies not installed")

from qiskit.primitives import BitArray

from quantum_sdk.circuits import QuantumCircuit
from quantum_sdk.providers.ibm import IBMBackend


class TestIBMBackend(unittest.TestCase):

    def setUp(self):
        self.service = Mock()
        self.ibm_device = Mock()
        self.service.backend.return_value = self.ibm_device

        self.bit_array = BitArray.from_counts({
            "00": 510,
            "11": 514,
        })

        self.result_data = {"meas": self.bit_array}
        self.job_result = [SimpleNamespace(data=self.result_data)]

        self.job = Mock()
        self.job.result.return_value = self.job_result

        self.sampler = Mock()
        self.sampler.run.return_value = self.job

        self.service_factory = Mock(return_value=self.service)
        self.sampler_factory = Mock(return_value=self.sampler)

        self.backend = IBMBackend(
            backend_name="ibm_fez",
            token="mock-token",
            instance="mock-instance",
            service_factory=self.service_factory,
            sampler_factory=self.sampler_factory,
        )

    def test_backend_name(self):
        self.assertEqual(self.backend.name, "ibm:ibm_fez")

    def test_mock_execution(self):
        circuit = (
            QuantumCircuit(2)
            .h(0)
            .cx(0, 1)
            .measure_all()
            .build()
        )

        with patch(
            "qiskit.transpile",
            side_effect=lambda qc, backend: qc,
        ) as transpile_mock:
            result = self.backend.run(circuit, shots=1024)

        transpile_mock.assert_called_once()
        self.assertIs(
            transpile_mock.call_args.kwargs["backend"],
            self.ibm_device,
        )

        self.service_factory.assert_called_once_with(
            channel="ibm_quantum_platform",
            token="mock-token",
            instance="mock-instance",
        )

        self.service.backend.assert_called_once_with("ibm_fez")
        self.sampler_factory.assert_called_once_with(
            mode=self.ibm_device
        )

        self.assertEqual(self.sampler.run.call_args.kwargs["shots"], 1024)
        self.assertEqual(result.backend, "ibm:ibm_fez")
        self.assertEqual(result.shots, 1024)
        self.assertEqual(dict(result.counts), {
            "00": 510,
            "11": 514,
        })
        self.assertEqual(
            result.metadata["hardware_backend"],
            "ibm_fez",
        )

    def test_invalid_shots_rejected(self):
        circuit = QuantumCircuit(1).measure_all().build()

        with self.assertRaises(ValueError):
            self.backend.run(circuit, shots=0)

        self.service_factory.assert_not_called()

    def test_unmeasured_circuit_rejected(self):
        circuit = QuantumCircuit(1).h(0).build()

        with self.assertRaises(ValueError):
            self.backend.run(circuit)

        self.service_factory.assert_not_called()

    def test_invalid_backend_name_rejected(self):
        with self.assertRaises(ValueError):
            IBMBackend(backend_name="")

    def test_empty_token_rejected(self):
        with self.assertRaises(ValueError):
            IBMBackend(
                backend_name="ibm_fez",
                token=" ",
            )


if __name__ == "__main__":
    unittest.main()
