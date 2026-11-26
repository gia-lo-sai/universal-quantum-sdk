
import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch, sentinel

from quantum_sdk.cli.main import main


class TestCLI(unittest.TestCase):

    def invoke(self, args):
        output = StringIO()
        errors = StringIO()

        with redirect_stdout(output), redirect_stderr(errors):
            code = main(args)

        return code, output.getvalue(), errors.getvalue()

    def create_bell_file(self, directory):
        target = Path(directory) / "bell.json"
        code, _, _ = self.invoke([
            "circuit", "bell", "-o", str(target)
        ])
        self.assertEqual(code, 0)
        return target

    def test_info(self):
        code, output, _ = self.invoke(["info"])
        self.assertEqual(code, 0)
        self.assertIn("Universal Quantum SDK", output)

    def test_backends(self):
        code, output, _ = self.invoke(["backends"])
        self.assertEqual(code, 0)
        self.assertIn("qiskit-aer", output)
        self.assertIn("ibm-quantum", output)

    def test_bell_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "bell.json"

            code, _, _ = self.invoke([
                "circuit", "bell", "-o", str(target)
            ])

            self.assertEqual(code, 0)

            data = json.loads(
                target.read_text(encoding="utf-8")
            )

            self.assertEqual(data["num_qubits"], 2)
            self.assertEqual(len(data["gates"]), 2)
            self.assertEqual(len(data["measurements"]), 2)

    def test_validate(self):
        with tempfile.TemporaryDirectory() as directory:
            target = self.create_bell_file(directory)

            code, output, _ = self.invoke([
                "validate", str(target)
            ])

            self.assertEqual(code, 0)
            self.assertIn("VALIDATION: OK", output)

    def test_validate_missing_file(self):
        code, _, errors = self.invoke([
            "validate",
            "/tmp/file-not-found-quantum-sdk.json"
        ])

        self.assertEqual(code, 2)
        self.assertIn("ERRORE:", errors)

    def test_run_unknown_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            target = self.create_bell_file(directory)

            code, _, errors = self.invoke([
                "run", str(target),
                "--backend", "unknown"
            ])

            self.assertEqual(code, 2)
            self.assertIn("Backend non supportato", errors)

    def test_run_invalid_shots(self):
        with tempfile.TemporaryDirectory() as directory:
            target = self.create_bell_file(directory)

            code, _, errors = self.invoke([
                "run", str(target),
                "--backend", "qiskit-aer",
                "--shots", "0",
            ])

            self.assertEqual(code, 2)
            self.assertIn("shots", errors)

    def test_run_ibm_with_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            target = self.create_bell_file(directory)

            environment = {
                "IBM_QUANTUM_TOKEN": "mock-token",
                "IBM_QUANTUM_INSTANCE": "mock-instance",
                "IBM_QUANTUM_CHANNEL": "ibm_quantum_platform",
            }

            with patch.dict("os.environ", environment):
                with patch(
                    "quantum_sdk.providers.ibm.IBMBackend"
                ) as backend_class:
                    with patch(
                        "quantum_sdk.cli.main.execution_result_to_json",
                        return_value='{"mock": true}',
                    ) as serializer:

                        backend_class.return_value.run.return_value = (
                            sentinel.result
                        )

                        code, output, errors = self.invoke([
                            "run", str(target),
                            "--backend", "ibm:ibm_fez",
                            "--shots", "128",
                        ])

            self.assertEqual(code, 0)
            self.assertEqual(errors, "")
            self.assertIn('"mock": true', output)

            backend_class.assert_called_once_with(
                backend_name="ibm_fez",
                token="mock-token",
                instance="mock-instance",
                channel="ibm_quantum_platform",
            )

            backend_class.return_value.run.assert_called_once()

            run_args = backend_class.return_value.run.call_args

            self.assertEqual(run_args.kwargs["shots"], 128)
            serializer.assert_called_once_with(sentinel.result)

    def test_run_ibm_missing_token(self):
        with tempfile.TemporaryDirectory() as directory:
            target = self.create_bell_file(directory)

            with patch.dict(
                "os.environ",
                {"IBM_QUANTUM_TOKEN": ""},
            ):
                with patch(
                    "quantum_sdk.providers.ibm.IBMBackend"
                ) as backend_class:

                    code, _, errors = self.invoke([
                        "run", str(target),
                        "--backend", "ibm:ibm_fez",
                    ])

            self.assertEqual(code, 2)
            self.assertIn("Credenziali IBM mancanti", errors)
            backend_class.assert_not_called()

    def test_run_ibm_empty_backend_name(self):
        with tempfile.TemporaryDirectory() as directory:
            target = self.create_bell_file(directory)

            code, _, errors = self.invoke([
                "run", str(target),
                "--backend", "ibm:",
            ])

            self.assertEqual(code, 2)
            self.assertIn("Nome backend IBM mancante", errors)

    def test_run_ibm_default_channel(self):
        with tempfile.TemporaryDirectory() as directory:
            target = self.create_bell_file(directory)

            with patch.dict(
                "os.environ",
                {
                    "IBM_QUANTUM_TOKEN": "mock-token",
                    "IBM_QUANTUM_INSTANCE": "",
                },
            ):
                with patch(
                    "quantum_sdk.providers.ibm.IBMBackend"
                ) as backend_class:
                    with patch(
                        "quantum_sdk.cli.main.execution_result_to_json",
                        return_value="{}",
                    ):

                        backend_class.return_value.run.return_value = (
                            sentinel.result
                        )

                        code, _, errors = self.invoke([
                            "run", str(target),
                            "--backend", "ibm:ibm_fez",
                        ])

            self.assertEqual(code, 0)
            self.assertEqual(errors, "")

            backend_class.assert_called_once_with(
                backend_name="ibm_fez",
                token="mock-token",
                instance="",
                channel="ibm_quantum_platform",
            )


if __name__ == "__main__":
    unittest.main()
