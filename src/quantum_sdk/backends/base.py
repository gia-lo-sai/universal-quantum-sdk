from abc import ABC, abstractmethod

from quantum_sdk.circuits import CircuitSpec
from quantum_sdk.results import ExecutionResult


class Backend(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Identificatore univoco del backend."""

    @abstractmethod
    def run(self, circuit: CircuitSpec, shots: int = 1024) -> ExecutionResult:
        """Esegue un circuito e restituisce il risultato standard."""
