"""Primitive gate indipendenti dai provider quantistici."""

import math
from dataclasses import dataclass

GATE_ARITY = {
    "I": 1, "X": 1, "Y": 1, "Z": 1,
    "H": 1, "S": 1, "T": 1,
    "RX": 1, "RY": 1, "RZ": 1,
    "CX": 2, "CZ": 2, "SWAP": 2, "CCX": 3,
}
PARAMETERIZED_GATES = {"RX", "RY", "RZ"}


@dataclass(frozen=True, slots=True)
class Gate:
    name: str
    qubits: tuple[int, ...]
    params: tuple[float, ...] = ()

    def __post_init__(self):
        name = self.name.upper()
        if name not in GATE_ARITY:
            raise ValueError(f"Porta non supportata: {name}")

        qubits = tuple(self.qubits)
        params = tuple(float(p) for p in self.params)

        if len(qubits) != GATE_ARITY[name]:
            raise ValueError(f"{name} richiede {GATE_ARITY[name]} qubit")

        if any(isinstance(q, bool) or not isinstance(q, int) or q < 0
               for q in qubits):
            raise ValueError("Indici qubit non validi")

        if len(set(qubits)) != len(qubits):
            raise ValueError("Una porta non può usare lo stesso qubit più volte")

        if name in PARAMETERIZED_GATES:
            if len(params) != 1 or not math.isfinite(params[0]):
                raise ValueError(f"{name} richiede un parametro numerico finito")
        elif params:
            raise ValueError(f"{name} non accetta parametri")

        object.__setattr__(self, "name", name)
        object.__setattr__(self, "qubits", qubits)
        object.__setattr__(self, "params", params)
