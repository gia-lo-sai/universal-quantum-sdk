"""Misure quantistiche indipendenti dai provider."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Measurement:
    """Associa un qubit logico a un indice classico esplicito.

    Il qubit segue la convenzione MSB-first dello SDK.
    L'indice classico non viene rimappato automaticamente.
    """
    qubit: int
    classical_bit: int

    def __post_init__(self):
        for name, value in (
            ("qubit", self.qubit),
            ("classical_bit", self.classical_bit),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} deve essere un intero non negativo")
