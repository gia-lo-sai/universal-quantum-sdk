"""Implementazione dimostrativa dell'algoritmo di Shor per N=15.

La demo usa un registro di lavoro compresso a due qubit:
|00> -> 1, |01> -> 2, |10> -> 4, |11> -> 8.

La moltiplicazione per 2 modulo 15, limitata a questi quattro
residui raggiungibili, corrisponde a un incremento ciclico modulo 4.

Questa implementazione non è un fattorizzatore generale.
"""

from dataclasses import dataclass
from fractions import Fraction
from math import gcd
from typing import Mapping

from quantum_sdk.circuits import CircuitSpec
from quantum_sdk.circuits.gates import Gate
from quantum_sdk.circuits.measurements import Measurement
from quantum_sdk.backends import Backend


@dataclass(frozen=True, slots=True)
class ShorResult:
    """Risultato della demo di fattorizzazione."""

    number: int
    base: int
    period: int
    factors: tuple[int, int]
    counts: Mapping[str, int]
    backend: str

    @property
    def success(self) -> bool:
        return (
            len(self.factors) == 2
            and self.factors[0] * self.factors[1] == self.number
        )


class ShorFactorizer:
    """Shor dimostrativo per la fattorizzazione di 15."""

    NUMBER = 15
    BASE = 2
    CONTROL_QUBITS = 4
    WORK_QUBITS = 2
    TOTAL_QUBITS = CONTROL_QUBITS + WORK_QUBITS
    SHOTS_DEFAULT = 4096

    def __init__(self, backend: Backend) -> None:
        if not isinstance(backend, Backend):
            raise TypeError("backend deve implementare Backend")
        self.backend = backend

    @staticmethod
    def _append_controlled_phase(
        gates: list[Gate],
        control: int,
        target: int,
        angle: float,
    ) -> None:
        """Aggiunge CP(angle) usando solo RZ e CX.

        La decomposizione è equivalente a CP a meno di una fase globale,
        irrilevante per le probabilità di misura.
        """
        half = angle / 2.0
        gates.extend(
            (
                Gate("RZ", (control,), (half,)),
                Gate("RZ", (target,), (half,)),
                Gate("CX", (control, target)),
                Gate("RZ", (target,), (-half,)),
                Gate("CX", (control, target)),
            )
        )

    @classmethod
    def build_circuit(cls) -> CircuitSpec:
        """Costruisce il circuito di stima della fase per N=15, a=2."""
        gates: list[Gate] = []

        control = tuple(range(cls.CONTROL_QUBITS))
        work0 = cls.CONTROL_QUBITS
        work1 = cls.CONTROL_QUBITS + 1

        # Sovrapposizione uniforme del registro di controllo.
        for qubit in control:
            gates.append(Gate("H", (qubit,)))

        # |00> è la codifica del residuo 1.
        # U: incremento ciclico:
        # q0 <- NOT(q0), q1 <- q1 XOR q0 (con q0 precedente).
        #
        # U^(1), controllata dal qubit 0:
        # CCX prima di CX, così CCX usa il valore originale di q0.
        gates.append(Gate("CCX", (control[0], work0, work1)))
        gates.append(Gate("CX", (control[0], work0)))

        # U^(2), controllata dal qubit 1: incremento di due,
        # equivalente al flip del bit più significativo.
        gates.append(Gate("CX", (control[1], work1)))

        # U^(4) e U^(8) sono identità perché U ha periodo 4.

        # QFT inversa sul registro di controllo.
        # Prima inversione dell'ordine dei qubit.
        gates.append(Gate("SWAP", (control[0], control[3])))
        gates.append(Gate("SWAP", (control[1], control[2])))

        # Operazioni controllate di fase inverse, poi Hadamard.
        for target_index in range(cls.CONTROL_QUBITS):
            target = control[target_index]
            for control_index in range(target_index):
                phase_control = control[control_index]
                angle = -(3.141592653589793 / (2 ** (target_index - control_index)))
                cls._append_controlled_phase(
                    gates,
                    phase_control,
                    target,
                    angle,
                )
            gates.append(Gate("H", (target,)))

        measurements = tuple(
            Measurement(qubit, qubit) for qubit in control
        )

        return CircuitSpec(
            num_qubits=cls.TOTAL_QUBITS,
            gates=tuple(gates),
            measurements=measurements,
        )

    @classmethod
    def _candidate_periods(
        cls,
        counts: Mapping[str, int],
    ) -> tuple[int, ...]:
        """Estrae periodi candidati dalle fasi misurate."""
        candidates: list[int] = []
        denominator = 2 ** cls.CONTROL_QUBITS

        # Esamina prima gli esiti più frequenti.
        for bitstring, _frequency in sorted(
            counts.items(),
            key=lambda item: item[1],
            reverse=True,
        ):
            bits = bitstring.replace(" ", "")
            try:
                measured = int(bits, 2)
            except ValueError:
                continue

            phase = measured / denominator
            fraction = Fraction(phase).limit_denominator(cls.NUMBER)

            if fraction.numerator == 0:
                continue

            base_period = fraction.denominator

            # Il denominatore può essere un divisore del periodo reale.
            for multiplier in range(1, cls.NUMBER + 1):
                period = base_period * multiplier
                if period > cls.NUMBER:
                    break

                if pow(cls.BASE, period, cls.NUMBER) == 1:
                    if period not in candidates:
                        candidates.append(period)

        return tuple(candidates)

    @classmethod
    def _derive_factors(cls, period: int) -> tuple[int, int] | None:
        """Ricava i fattori dal periodo usando il post-processing classico."""
        if period <= 0 or period % 2:
            return None

        value = pow(cls.BASE, period // 2, cls.NUMBER)

        if value in (1, cls.NUMBER - 1):
            return None

        factor_a = gcd(value - 1, cls.NUMBER)
        factor_b = gcd(value + 1, cls.NUMBER)

        if (
            factor_a in (1, cls.NUMBER)
            or factor_b in (1, cls.NUMBER)
            or factor_a * factor_b != cls.NUMBER
        ):
            return None

        return tuple(sorted((factor_a, factor_b)))

    def factor(
        self,
        number: int = NUMBER,
        shots: int = SHOTS_DEFAULT,
    ) -> ShorResult:
        """Esegue la demo e restituisce i fattori di 15."""
        if isinstance(number, bool) or not isinstance(number, int):
            raise TypeError("number deve essere un intero")

        if number != self.NUMBER:
            raise ValueError("Questa versione supporta esclusivamente N=15")

        if isinstance(shots, bool) or not isinstance(shots, int) or shots < 1:
            raise ValueError("shots deve essere un intero positivo")

        circuit = self.build_circuit()
        execution = self.backend.run(circuit, shots=shots)

        counts = dict(execution.counts)
        if not counts:
            raise RuntimeError("Il backend non ha restituito conteggi")

        for period in self._candidate_periods(counts):
            factors = self._derive_factors(period)
            if factors is not None:
                return ShorResult(
                    number=number,
                    base=self.BASE,
                    period=period,
                    factors=factors,
                    counts=counts,
                    backend=execution.backend,
                )

        raise RuntimeError(
            "Non è stato possibile ricavare i fattori dai risultati. "
            "Aumentare shots e riprovare."
        )
