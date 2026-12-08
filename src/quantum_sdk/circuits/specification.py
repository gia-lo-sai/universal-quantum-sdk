"""Rappresentazione canonica e immutabile di un circuito."""

from dataclasses import dataclass

from .gates import Gate
from .measurements import Measurement


@dataclass(frozen=True, slots=True)
class CircuitSpec:
    """Specifica provider-independent con indici dei qubit MSB-first.

    q0 identifica il bit più significativo. Gli indici classici
    delle misurazioni sono indipendenti e definiti esplicitamente.
    """
    num_qubits: int
    gates: tuple[Gate, ...] = ()
    measurements: tuple[Measurement, ...] = ()

    def __post_init__(self):
        if (isinstance(self.num_qubits, bool)
                or not isinstance(self.num_qubits, int)
                or not 1 <= self.num_qubits <= 32):
            raise ValueError("num_qubits deve essere compreso tra 1 e 32")

        gates = tuple(self.gates)
        measurements = tuple(self.measurements)

        if not all(isinstance(g, Gate) for g in gates):
            raise TypeError("gates deve contenere esclusivamente Gate")

        if not all(isinstance(m, Measurement) for m in measurements):
            raise TypeError("measurements deve contenere esclusivamente Measurement")

        for gate in gates:
            if any(q >= self.num_qubits for q in gate.qubits):
                raise ValueError("Porta riferita a un qubit fuori dal circuito")

        measured_qubits = [m.qubit for m in measurements]
        classical_bits = [m.classical_bit for m in measurements]

        if any(q >= self.num_qubits for q in measured_qubits):
            raise ValueError("Misura riferita a un qubit fuori dal circuito")

        if len(set(measured_qubits)) != len(measured_qubits):
            raise ValueError("Un qubit non può essere misurato più volte")

        if len(set(classical_bits)) != len(classical_bits):
            raise ValueError("Un bit classico non può essere assegnato più volte")

        object.__setattr__(self, "gates", gates)
        object.__setattr__(self, "measurements", measurements)

    @property
    def num_clbits(self) -> int:
        if not self.measurements:
            return 0
        return max(m.classical_bit for m in self.measurements) + 1
