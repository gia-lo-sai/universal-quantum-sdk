"""Test dell'integrazione Shor con l'esecutore IBM parallelo."""

import pytest

from quantum_sdk.algorithms.shor import ShorIBMExecutor, ShorIBMResult
from quantum_sdk.results import ExecutionResult


class FakeIBMBackend:
    def __init__(
        self,
        backend_name,
        token=None,
        instance=None,
        channel="ibm_quantum_platform",
    ):
        self.backend_name = backend_name

    def run(self, circuit, shots=1024):
        if self.backend_name == "ibm_failed":
            raise RuntimeError("Simulated backend failure")

        return ExecutionResult(
            backend=f"ibm:{self.backend_name}",
            shots=shots,
            counts={"0100": shots // 2, "1100": shots - shots // 2},
            metadata={"provider": "mock"},
        )


def test_shor_ibm_executes_on_multiple_mock_backends():
    executor = ShorIBMExecutor(
        backend_names=["ibm_fez", "ibm_kingston", "ibm_marrakesh"],
        backend_factory=FakeIBMBackend,
        max_workers=3,
    )

    result = executor.factor(shots=1024)

    assert isinstance(result, ShorIBMResult)
    assert result.success
    assert len(result.results) == 3
    assert not result.errors

    for backend_result in result.results.values():
        assert backend_result.number == 15
        assert backend_result.period == 4
        assert backend_result.factors == (3, 5)
        assert backend_result.success


def test_shor_ibm_preserves_partial_backend_failures():
    executor = ShorIBMExecutor(
        backend_names=["ibm_fez", "ibm_failed"],
        backend_factory=FakeIBMBackend,
        max_workers=2,
    )

    result = executor.factor(shots=1024)

    assert "ibm_fez" in result.results
    assert result.results["ibm_fez"].factors == (3, 5)
    assert "ibm_failed" in result.errors
    assert not result.success


def test_shor_ibm_rejects_unsupported_number():
    executor = ShorIBMExecutor(
        backend_names=["ibm_fez"],
        backend_factory=FakeIBMBackend,
    )

    with pytest.raises(ValueError, match="N=15"):
        executor.factor(number=21)


def test_shor_ibm_rejects_invalid_shots():
    executor = ShorIBMExecutor(
        backend_names=["ibm_fez"],
        backend_factory=FakeIBMBackend,
    )

    with pytest.raises(ValueError, match="shots"):
        executor.factor(shots=0)


def test_shor_ibm_rejects_mismatched_backend_identity():
    class MismatchedBackend(FakeIBMBackend):
        def run(self, circuit, shots=1024):
            result = super().run(circuit, shots)
            return ExecutionResult(
                backend="ibm:unexpected_backend",
                shots=result.shots,
                counts=dict(result.counts),
                metadata=dict(result.metadata),
            )

    executor = ShorIBMExecutor(
        backend_names=["ibm_fez"],
        backend_factory=MismatchedBackend,
    )

    result = executor.factor(shots=1024)

    assert not result.results
    assert "ibm_fez" in result.errors
    assert "backend result mismatch" in result.errors["ibm_fez"]
