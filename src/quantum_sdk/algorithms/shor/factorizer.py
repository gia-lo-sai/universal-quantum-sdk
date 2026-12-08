"""Implementazione dimostrativa dell'algoritmo di Shor per N=15.

La demo usa un registro di lavoro compresso a due qubit:
|00> -> 1, |01> -> 2, |10> -> 4, |11> -> 8.

La moltiplicazione per 2 modulo 15, limitata a questi quattro
residui raggiungibili, corrisponde a un incremento ciclico modulo 4.

Questa implementazione non è un fattorizzatore generale.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from math import gcd

from quantum_sdk.backends import Backend
from quantum_sdk.circuits import CircuitSpec
from quantum_sdk.circuits.gates import Gate
from quantum_sdk.circuits.measurements import Measurement
from quantum_sdk.transforms import build_qft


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
        # QFT MSB-first: q3 controlla U^(1), q2 controlla U^(2).
        # CCX precede CX affinché usi il valore originale di work0.
        gates.append(Gate("CCX", (control[3], work0, work1)))
        gates.append(Gate("CX", (control[3], work0)))

        # U^(2), controllata da q2: incremento di due.
        gates.append(Gate("CX", (control[2], work1)))

        # U^(4) e U^(8), controllate rispettivamente da q1 e q0,
        # sono identità perché U ha periodo 4.

        # QFT inversa sul registro di controllo.
        qft_inverse = build_qft(
            cls.CONTROL_QUBITS,
            inverse=True,
        )

        # Rimappatura dei qubit locali sui qubit di controllo di Shor.
        for gate in qft_inverse.gates:
            mapped_qubits = tuple(
                control[index] for index in gate.qubits
            )
            gates.append(
                Gate(gate.name, mapped_qubits, gate.params)
            )

        # q0 è MSB: lo associamo al bit classico più significativo.
        measurements = tuple(
            Measurement(qubit, cls.CONTROL_QUBITS - 1 - qubit)
            for qubit in control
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

                if (
                    pow(cls.BASE, period, cls.NUMBER) == 1
                    and period not in candidates
                ):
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

    @classmethod
    def analyze_counts(
        cls,
        counts: Mapping[str, int],
    ) -> tuple[int, tuple[int, int]] | None:
        """Ricava periodo e fattori dai conteggi misurati."""
        if not isinstance(counts, Mapping):
            raise TypeError("counts deve essere una Mapping")

        for period in cls._candidate_periods(counts):
            factors = cls._derive_factors(period)
            if factors is not None:
                return period, factors

        return None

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

        analysis = self.analyze_counts(counts)
        if analysis is not None:
            period, factors = analysis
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
