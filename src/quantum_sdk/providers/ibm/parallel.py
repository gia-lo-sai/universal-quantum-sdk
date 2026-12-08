from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, wait
from math import isfinite

from quantum_sdk.circuits import CircuitSpec
from quantum_sdk.providers.ibm.backend import IBMBackend
from quantum_sdk.providers.ibm.parallel_result import IBMParallelResult


class IBMParallelExecutor:
    """Esegue lo stesso circuito su più backend IBM in parallelo."""

    def __init__(
        self,
        backend_names: list[str] | tuple[str, ...],
        token: str | None = None,
        instance: str | None = None,
        channel: str = "ibm_quantum_platform",
        max_workers: int = 3,
        timeout: float | None = None,
        backend_factory: Callable | None = None,
    ):
        names = tuple(backend_names)

        if not names:
            raise ValueError("At least one backend is required")

        if any(not isinstance(n, str) or not n.strip() for n in names):
            raise ValueError("Backend names must be non-empty strings")

        if len(set(names)) != len(names):
            raise ValueError("Duplicate backend names are not allowed")

        if isinstance(max_workers, bool) or not isinstance(max_workers, int):
            raise TypeError("max_workers must be an integer")

        if max_workers < 1:
            raise ValueError("max_workers must be positive")

        if timeout is not None:
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
                raise TypeError("timeout must be a number or None")
            if not isfinite(timeout) or timeout <= 0:
                raise ValueError("timeout must be finite and positive")

        if backend_factory is not None and not callable(backend_factory):
            raise TypeError("backend_factory must be callable")

        self.backend_names = names
        self.token = token
        self.instance = instance
        self.channel = channel
        self.max_workers = min(max_workers, len(names))
        self.timeout = timeout
        self.backend_factory = backend_factory or IBMBackend

    def _execute(self, backend_name, circuit, shots):
        backend = self.backend_factory(
            backend_name=backend_name,
            token=self.token,
            instance=self.instance,
            channel=self.channel,
        )
        return backend.run(circuit, shots=shots)

    def run(
        self,
        circuit: CircuitSpec,
        shots: int = 1024,
    ) -> IBMParallelResult:
        if not isinstance(circuit, CircuitSpec):
            raise TypeError("circuit must be a CircuitSpec")

        if isinstance(shots, bool) or not isinstance(shots, int) or shots < 1:
            raise ValueError("shots must be a positive integer")

        results = {}
        errors = {}

        pool = ThreadPoolExecutor(max_workers=self.max_workers)

        futures = {
            pool.submit(self._execute, name, circuit, shots): name
            for name in self.backend_names
        }

        try:
            done, pending = wait(futures, timeout=self.timeout)

            for future in done:
                name = futures[future]
                try:
                    results[name] = future.result()
                except Exception as exc:  # noqa: BLE001
                    errors[name] = f"{type(exc).__name__}: {exc}"

            for future in pending:
                name = futures[future]

                if future.cancel():
                    errors[name] = (
                        "TimeoutError: execution timed out before backend "
                        "started (queued)"
                    )
                elif future.done():
                    try:
                        results[name] = future.result()
                    except Exception as exc:  # noqa: BLE001
                        errors[name] = f"{type(exc).__name__}: {exc}"
                else:
                    errors[name] = (
                        "TimeoutError: execution timed out after backend "
                        "started; running job may continue in background"
                    )

        finally:
            pool.shutdown(wait=False, cancel_futures=True)

        return IBMParallelResult(
            results=results,
            errors=errors,
        )
