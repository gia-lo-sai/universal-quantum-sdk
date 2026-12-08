"""Coordinamento dell'algoritmo Shor dimostrativo su IBM Quantum."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from quantum_sdk.algorithms.shor.factorizer import ShorFactorizer, ShorResult
from quantum_sdk.providers.ibm.parallel import IBMParallelExecutor


@dataclass(frozen=True, slots=True)
class ShorIBMResult:
    """Risultati Shor indipendenti per ciascun backend IBM."""

    results: Mapping[str, ShorResult]
    errors: Mapping[str, str]

    def __post_init__(self):
        results = dict(self.results)
        errors = dict(self.errors)

        if set(results) & set(errors):
            raise ValueError("Un backend non può avere risultato ed errore")

        if not all(isinstance(value, ShorResult) for value in results.values()):
            raise TypeError("results deve contenere ShorResult")

        if not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in errors.items()
        ):
            raise TypeError("errors deve associare backend a messaggi")

        object.__setattr__(self, "results", MappingProxyType(results))
        object.__setattr__(self, "errors", MappingProxyType(errors))

    @property
    def success(self) -> bool:
        return bool(self.results) and not self.errors

    @property
    def completed(self) -> tuple[str, ...]:
        return tuple(sorted(self.results))

    @property
    def failed(self) -> tuple[str, ...]:
        return tuple(sorted(self.errors))


class ShorIBMExecutor:
    """Esegue Shor N=15 su più backend IBM in parallelo."""

    def __init__(
        self,
        backend_names: list[str] | tuple[str, ...],
        token: str | None = None,
        instance: str | None = None,
        channel: str = "ibm_quantum_platform",
        max_workers: int = 3,
        timeout: float | None = None,
        backend_factory=None,
    ) -> None:
        self.executor = IBMParallelExecutor(
            backend_names=backend_names,
            token=token,
            instance=instance,
            channel=channel,
            max_workers=max_workers,
            timeout=timeout,
            backend_factory=backend_factory,
        )

    def factor(
        self,
        number: int = ShorFactorizer.NUMBER,
        shots: int = ShorFactorizer.SHOTS_DEFAULT,
    ) -> ShorIBMResult:
        """Esegue il circuito e ricostruisce i fattori per ogni backend."""

        if isinstance(number, bool) or not isinstance(number, int):
            raise TypeError("number deve essere un intero")

        if number != ShorFactorizer.NUMBER:
            raise ValueError("Questa versione supporta esclusivamente N=15")

        if isinstance(shots, bool) or not isinstance(shots, int) or shots < 1:
            raise ValueError("shots deve essere un intero positivo")

        circuit = ShorFactorizer.build_circuit()
        parallel = self.executor.run(circuit, shots=shots)

        results = {}
        errors = dict(parallel.errors)

        for backend_name, execution in parallel.results.items():
            counts = dict(execution.counts)

            if not counts:
                errors[backend_name] = "RuntimeError: conteggi vuoti"
                continue

            expected_backend = f"ibm:{backend_name}"
            if execution.backend != expected_backend:
                errors[backend_name] = (
                    "ValueError: backend result mismatch "
                    f"(expected {expected_backend!r}, "
                    f"received {execution.backend!r})"
                )
                continue

            analysis = ShorFactorizer.analyze_counts(counts)

            if analysis is None:
                errors[backend_name] = (
                    "RuntimeError: impossibile ricavare periodo e fattori "
                    "dai conteggi"
                )
                continue

            period, factors = analysis
            results[backend_name] = ShorResult(
                number=number,
                base=ShorFactorizer.BASE,
                period=period,
                factors=factors,
                counts=counts,
                backend=execution.backend,
            )

        return ShorIBMResult(results=results, errors=errors)
