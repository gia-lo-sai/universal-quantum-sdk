from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from quantum_sdk.results import ExecutionResult


@dataclass(frozen=True, slots=True)
class IBMParallelResult:
    results: Mapping[str, ExecutionResult]
    errors: Mapping[str, str]

    def __post_init__(self):
        results = dict(self.results)
        errors = dict(self.errors)

        if set(results) & set(errors):
            raise ValueError("A backend cannot have both a result and an error")

        if not all(isinstance(value, ExecutionResult) for value in results.values()):
            raise TypeError("results must contain ExecutionResult instances")

        if not all(isinstance(key, str) and isinstance(value, str)
                   for key, value in errors.items()):
            raise TypeError("errors must map backend names to strings")

        object.__setattr__(self, "results", MappingProxyType(results))
        object.__setattr__(self, "errors", MappingProxyType(errors))

    @property
    def success(self) -> bool:
        return bool(self.results) and not self.errors

    @property
    def failed(self) -> tuple[str, ...]:
        return tuple(sorted(self.errors))

    @property
    def completed(self) -> tuple[str, ...]:
        return tuple(sorted(self.results))
