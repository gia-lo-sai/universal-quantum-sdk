from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    backend: str
    shots: int
    counts: Mapping[str, int]
    metadata: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.backend or not isinstance(self.backend, str):
            raise ValueError("backend must be a non-empty string")
        if isinstance(self.shots, bool) or not isinstance(self.shots, int) or self.shots < 1:
            raise ValueError("shots must be a positive integer")

        normalized = dict(self.counts)
        if any(
            not isinstance(key, str)
            or isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
            for key, value in normalized.items()
        ):
            raise ValueError("counts must map strings to non-negative integers")

        if sum(normalized.values()) > self.shots:
            raise ValueError("total counts cannot exceed shots")

        object.__setattr__(self, "counts", MappingProxyType(normalized))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def probabilities(self) -> Mapping[str, float]:
        return MappingProxyType({
            key: value / self.shots
            for key, value in self.counts.items()
        })
