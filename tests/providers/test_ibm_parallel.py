import threading
import time
import unittest

from quantum_sdk.circuits import QuantumCircuit
from quantum_sdk.providers.ibm import (
    IBMParallelExecutor,
    IBMParallelResult,
)
from quantum_sdk.results import ExecutionResult


class FakeBackend:
    active = 0
    maximum_active = 0
    lock = threading.Lock()

    def __init__(self, backend_name, **kwargs):
        self.backend_name = backend_name

    def run(self, circuit, shots=1024):
        with self.lock:
            type(self).active += 1
            type(self).maximum_active = max(
                type(self).maximum_active,
                type(self).active,
            )

        try:
            time.sleep(0.15)

            if self.backend_name == "ibm_marrakesh":
                raise RuntimeError("Simulated backend failure")

            return ExecutionResult(
                backend=f"ibm:{self.backend_name}",
                shots=shots,
                counts={"00": shots},
            )
        finally:
            with self.lock:
                type(self).active -= 1


class TestIBMParallelExecutor(unittest.TestCase):

    def setUp(self):
        FakeBackend.active = 0
        FakeBackend.maximum_active = 0

        self.names = [
            "ibm_kingston",
            "ibm_marrakesh",
            "ibm_fez",
        ]

        self.circuit = (
            QuantumCircuit(2)
            .h(0)
            .cx(0, 1)
            .measure_all()
            .build()
        )

    def test_parallel_execution(self):
        executor = IBMParallelExecutor(
            backend_names=self.names,
            max_workers=3,
            backend_factory=FakeBackend,
        )

        result = executor.run(self.circuit, shots=1024)

        self.assertIsInstance(result, IBMParallelResult)
        self.assertEqual(len(result.results), 2)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("ibm_marrakesh", result.failed)
        self.assertFalse(result.success)

        self.assertGreaterEqual(FakeBackend.maximum_active, 2)

        for execution in result.results.values():
            self.assertEqual(execution.shots, 1024)

    def test_all_success(self):
        class SuccessfulBackend:
            def __init__(self, backend_name, **kwargs):
                self.name = backend_name

            def run(self, circuit, shots=1024):
                return ExecutionResult(
                    backend=f"ibm:{self.name}",
                    shots=shots,
                    counts={"00": shots},
                )

        executor = IBMParallelExecutor(
            backend_names=self.names,
            backend_factory=SuccessfulBackend,
        )

        result = executor.run(self.circuit)

        self.assertTrue(result.success)
        self.assertEqual(len(result.results), 3)
        self.assertEqual(len(result.errors), 0)

    def test_empty_backends_rejected(self):
        with self.assertRaises(ValueError):
            IBMParallelExecutor([])

    def test_duplicate_backends_rejected(self):
        with self.assertRaises(ValueError):
            IBMParallelExecutor(["ibm_fez", "ibm_fez"])

    def test_invalid_workers_rejected(self):
        with self.assertRaises(ValueError):
            IBMParallelExecutor(self.names, max_workers=0)

    def test_invalid_shots_rejected(self):
        executor = IBMParallelExecutor(
            self.names,
            backend_factory=FakeBackend,
        )

        with self.assertRaises(ValueError):
            executor.run(self.circuit, shots=0)

    def test_invalid_circuit_rejected(self):
        executor = IBMParallelExecutor(
            self.names,
            backend_factory=FakeBackend,
        )

        with self.assertRaises(TypeError):
            executor.run("invalid")

    def test_timeout_validation(self):
        with self.assertRaises(ValueError):
            IBMParallelExecutor(self.names, timeout=0)


    def test_timeout_cancels_queued_task_and_reports_running_task(self):
        started = threading.Event()
        release = threading.Event()
        finished = threading.Event()

        class BlockingBackend:
            def __init__(self, backend_name, **kwargs):
                self.name = backend_name

            def run(self, circuit, shots=1024):
                if self.name == "running":
                    started.set()
                    try:
                        if not release.wait(timeout=5):
                            raise RuntimeError("Test release timed out")
                        return ExecutionResult(
                            backend=f"ibm:{self.name}",
                            shots=shots,
                            counts={"00": shots},
                        )
                    finally:
                        finished.set()

                return ExecutionResult(
                    backend=f"ibm:{self.name}",
                    shots=shots,
                    counts={"00": shots},
                )

        executor = IBMParallelExecutor(
            backend_names=["running", "queued"],
            max_workers=1,
            timeout=0.1,
            backend_factory=BlockingBackend,
        )

        try:
            result = executor.run(self.circuit)

            self.assertTrue(started.is_set())
            self.assertEqual(
                result.errors["queued"],
                "TimeoutError: execution timed out before backend "
                "started (queued)",
            )
            self.assertEqual(
                result.errors["running"],
                "TimeoutError: execution timed out after backend "
                "started; running job may continue in background",
            )
            self.assertNotIn("queued", result.results)
            self.assertNotIn("running", result.results)
        finally:
            release.set()

        self.assertTrue(finished.wait(timeout=2))

    def test_timed_out_task_can_finish_in_background(self):
        started = threading.Event()
        release = threading.Event()
        finished = threading.Event()

        class BlockingBackend:
            def __init__(self, backend_name, **kwargs):
                self.name = backend_name

            def run(self, circuit, shots=1024):
                started.set()
                try:
                    if not release.wait(timeout=5):
                        raise RuntimeError("Test release timed out")
                    return ExecutionResult(
                        backend=f"ibm:{self.name}",
                        shots=shots,
                        counts={"00": shots},
                    )
                finally:
                    finished.set()

        executor = IBMParallelExecutor(
            backend_names=["running"],
            max_workers=1,
            timeout=0.1,
            backend_factory=BlockingBackend,
        )

        try:
            result = executor.run(self.circuit)

            self.assertTrue(started.is_set())
            self.assertIn("running", result.errors)
            self.assertIn(
                "after backend started",
                result.errors["running"],
            )
            self.assertNotIn("running", result.results)
        finally:
            release.set()

        self.assertTrue(finished.wait(timeout=2))


if __name__ == "__main__":
    unittest.main()
