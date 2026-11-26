"""Misure quantistiche indipendenti dai provider."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Measurement:
    qubit: int
    classical_bit: int

    def __post_init__(self):
        for name, value in (
            ("qubit", self.qubit),
            ("classical_bit", self.classical_bit),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} deve essere un intero non negativo")
