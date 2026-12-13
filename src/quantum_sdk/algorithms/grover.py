"""Algoritmo di ricerca quantistica di Grover, indipendente dai provider."""

from __future__ import annotations

import math
from collections.abc import Iterable

from quantum_sdk.backends import Backend
from quantum_sdk.circuits import CircuitSpec, Gate, Measurement
from quantum_sdk.results import ExecutionResult


class Grover:
    """Ricerca di uno o più stati marcati mediante l'algoritmo di Grover.

    La convenzione dei qubit è MSB-first: q0 è il bit più significativo.

    Per i circuiti con almeno quattro qubit di ricerca vengono utilizzate
    ancille temporanee per decomporre i controlli multipli in porte CCX.
    """

    def __init__(
        self,
        num_qubits: int,
        target_states: str | Iterable[str],
        iterations: int | None = None,
    ) -> None:
        if (
            isinstance(num_qubits, bool)
            or not isinstance(num_qubits, int)
            or not 1 <= num_qubits <= 32
        ):
            raise ValueError("num_qubits deve essere compreso tra 1 e 32")

        if isinstance(target_states, str):
            states = (target_states,)
        else:
            try:
                states = tuple(target_states)
            except TypeError as exc:
                raise TypeError("target_states deve essere una stringa o un iterabile") from exc

        if not states:
            raise ValueError("È necessario almeno uno stato marcato")

        if any(
            not isinstance(state, str)
            or len(state) != num_qubits
            or any(bit not in "01" for bit in state)
            for state in states
        ):
            raise ValueError(
                "Ogni stato marcato deve essere una stringa binaria "
                "della lunghezza num_qubits"
            )

        if len(set(states)) != len(states):
            raise ValueError("Gli stati marcati non possono contenere duplicati")

        if iterations is not None and (
            isinstance(iterations, bool)
            or not isinstance(iterations, int)
            or iterations < 0
        ):
            raise ValueError("iterations deve essere un intero non negativo")

        ancillas = max(0, num_qubits - 3)
        total_qubits = num_qubits + ancillas

        if total_qubits > 32:
            raise ValueError(
                "Il circuito supera il limite di 32 qubit: "
                "massimo 17 qubit di ricerca con questa decomposizione"
            )

        self.num_qubits = num_qubits
        self.target_states = states
        self.iterations = iterations
        self.num_ancillas = ancillas
        self.total_qubits = total_qubits

    def optimal_iterations(self) -> int:
        """Restituisce il numero di iterazioni teoricamente ottimale."""
        total_states = 2**self.num_qubits
        marked_states = len(self.target_states)

        if marked_states == total_states:
            return 0

        theta = math.asin(math.sqrt(marked_states / total_states))
        return max(0, round(math.pi / (4 * theta) - 0.5))

    @staticmethod
    def _append_mcx(
        gates: list[Gate],
        controls: tuple[int, ...],
        target: int,
        ancillas: tuple[int, ...],
    ) -> None:
        """Aggiunge un MCX usando esclusivamente CX e CCX."""
        count = len(controls)

        if count == 0:
            gates.append(Gate("X", (target,)))
            return

        if count == 1:
            gates.append(Gate("CX", (controls[0], target)))
            return

        if count == 2:
            gates.append(Gate("CCX", (*controls, target)))
            return

        required = count - 2
        if len(ancillas) < required:
            raise ValueError("Ancille insufficienti per decomporre il MCX")

        work = ancillas[:required]

        gates.append(Gate("CCX", (controls[0], controls[1], work[0])))

        for index in range(2, count - 1):
            gates.append(
                Gate("CCX", (work[index - 2], controls[index], work[index - 1]))
            )

        gates.append(Gate("CCX", (work[-1], controls[-1], target)))

        for index in range(count - 2, 1, -1):
            gates.append(
                Gate("CCX", (work[index - 2], controls[index], work[index - 1]))
            )

        gates.append(Gate("CCX", (controls[0], controls[1], work[0])))

    @classmethod
    def _append_mcz(
        cls,
        gates: list[Gate],
        qubits: tuple[int, ...],
        ancillas: tuple[int, ...],
    ) -> None:
        """Aggiunge una fase -1 quando tutti i qubit indicati sono 1."""
        if len(qubits) == 1:
            gates.append(Gate("Z", (qubits[0],)))
            return

        if len(qubits) == 2:
            gates.append(Gate("CZ", qubits))
            return

        target = qubits[-1]
        controls = qubits[:-1]

        gates.append(Gate("H", (target,)))
        cls._append_mcx(gates, controls, target, ancillas)
        gates.append(Gate("H", (target,)))

    def build_oracle(self) -> CircuitSpec:
        """Costruisce l'oracolo di fase per gli stati marcati."""
        gates: list[Gate] = []
        search_qubits = tuple(range(self.num_qubits))
        ancillas = tuple(range(self.num_qubits, self.total_qubits))

        for state in self.target_states:
            zero_qubits = tuple(
                index for index, bit in enumerate(state) if bit == "0"
            )

            for qubit in zero_qubits:
                gates.append(Gate("X", (qubit,)))

            self._append_mcz(gates, search_qubits, ancillas)

            for qubit in reversed(zero_qubits):
                gates.append(Gate("X", (qubit,)))

        return CircuitSpec(
            num_qubits=self.total_qubits,
            gates=tuple(gates),
            measurements=(),
        )

    def build_diffuser(self) -> CircuitSpec:
        """Costruisce l'operatore di diffusione."""
        gates: list[Gate] = []
        search_qubits = tuple(range(self.num_qubits))
        ancillas = tuple(range(self.num_qubits, self.total_qubits))

        for qubit in search_qubits:
            gates.append(Gate("H", (qubit,)))

        for qubit in search_qubits:
            gates.append(Gate("X", (qubit,)))

        self._append_mcz(gates, search_qubits, ancillas)

        for qubit in search_qubits:
            gates.append(Gate("X", (qubit,)))

        for qubit in search_qubits:
            gates.append(Gate("H", (qubit,)))

        return CircuitSpec(
            num_qubits=self.total_qubits,
            gates=tuple(gates),
            measurements=(),
        )

    def build(self) -> CircuitSpec:
        """Costruisce il circuito completo di Grover."""
        gates: list[Gate] = []

        for qubit in range(self.num_qubits):
            gates.append(Gate("H", (qubit,)))

        oracle = self.build_oracle()
        diffuser = self.build_diffuser()

        count = (
            self.iterations
            if self.iterations is not None
            else self.optimal_iterations()
        )

        for _ in range(count):
            gates.extend(oracle.gates)
            gates.extend(diffuser.gates)

        measurements = tuple(
            Measurement(qubit, self.num_qubits - 1 - qubit)
            for qubit in range(self.num_qubits)
        )

        return CircuitSpec(
            num_qubits=self.total_qubits,
            gates=tuple(gates),
            measurements=measurements,
        )

    def run(self, backend: Backend, shots: int = 1024) -> ExecutionResult:
        """Esegue Grover sul backend selezionato."""
        if not isinstance(backend, Backend):
            raise TypeError("backend deve essere un'istanza di Backend")

        return backend.run(self.build(), shots=shots)
