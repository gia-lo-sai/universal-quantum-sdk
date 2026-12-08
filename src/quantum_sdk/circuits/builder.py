"""Builder pubblico per circuiti quantistici."""

from .gates import Gate
from .measurements import Measurement
from .specification import CircuitSpec


class QuantumCircuit:
    """Builder di circuiti con indici dei qubit MSB-first.

    q0 identifica il qubit più significativo.
    """
    def __init__(self, num_qubits: int):
        if (isinstance(num_qubits, bool)
                or not isinstance(num_qubits, int)
                or not 1 <= num_qubits <= 32):
            raise ValueError("num_qubits deve essere compreso tra 1 e 32")
        self.num_qubits = num_qubits
        self._gates = []
        self._measurements = []

    def _add(self, name, *qubits, params=()):
        self._gates.append(Gate(name, tuple(qubits), tuple(params)))
        return self

    def i(self, q): return self._add("I", q)
    def x(self, q): return self._add("X", q)
    def y(self, q): return self._add("Y", q)
    def z(self, q): return self._add("Z", q)
    def h(self, q): return self._add("H", q)
    def s(self, q): return self._add("S", q)
    def t(self, q): return self._add("T", q)

    def rx(self, theta, q): return self._add("RX", q, params=(theta,))
    def ry(self, theta, q): return self._add("RY", q, params=(theta,))
    def rz(self, theta, q): return self._add("RZ", q, params=(theta,))

    def cx(self, control, target): return self._add("CX", control, target)
    def cz(self, control, target): return self._add("CZ", control, target)
    def swap(self, q1, q2): return self._add("SWAP", q1, q2)
    def ccx(self, control1, control2, target):
        return self._add("CCX", control1, control2, target)

    def measure(self, qubit, classical_bit):
        self._measurements.append(Measurement(qubit, classical_bit))
        return self

    def measure_all(self):
        existing = {m.qubit for m in self._measurements}
        for q in range(self.num_qubits):
            if q not in existing:
                self.measure(q, q)
        return self

    def build(self) -> CircuitSpec:
        return CircuitSpec(
            num_qubits=self.num_qubits,
            gates=tuple(self._gates),
            measurements=tuple(self._measurements),
        )

    def to_spec(self) -> CircuitSpec:
        return self.build()
