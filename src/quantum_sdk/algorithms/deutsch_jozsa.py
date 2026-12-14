"""Algoritmo di Deutsch-Jozsa con oracolo booleano reversibile."""

from quantum_sdk.backends import Backend
from quantum_sdk.circuits import CircuitSpec, Gate, Measurement
from quantum_sdk.results import ExecutionResult


class DeutschJozsa:
    """Classifica una funzione promessa costante o bilanciata.

    La tabella di verità è ordinata lessicograficamente, da 00...0
    a 11...1, secondo la convenzione MSB-first dello SDK.
    """

    MAX_INPUT_QUBITS = 16

    def __init__(self, num_qubits: int, truth_table: str) -> None:
        if (
            isinstance(num_qubits, bool)
            or not isinstance(num_qubits, int)
            or not 1 <= num_qubits <= self.MAX_INPUT_QUBITS
        ):
            raise ValueError(
                f"num_qubits deve essere compreso tra 1 e "
                f"{self.MAX_INPUT_QUBITS}"
            )

        if not isinstance(truth_table, str):
            raise TypeError("truth_table deve essere una stringa")

        expected_length = 2**num_qubits

        if len(truth_table) != expected_length:
            raise ValueError(
                f"truth_table deve contenere esattamente "
                f"{expected_length} bit"
            )

        if any(bit not in "01" for bit in truth_table):
            raise ValueError("truth_table può contenere soltanto 0 e 1")

        ones = truth_table.count("1")

        if ones not in (0, expected_length, expected_length // 2):
            raise ValueError(
                "La funzione deve essere costante oppure bilanciata"
            )

        self.num_qubits = num_qubits
        self.truth_table = truth_table
        self.num_ancillas = max(0, num_qubits - 2)
        self.total_qubits = num_qubits + 1 + self.num_ancillas

    @property
    def constant_value(self) -> int | None:
        """Restituisce 0 o 1 per una funzione costante, altrimenti None."""
        if self.truth_table.count("1") == 0:
            return 0
        if self.truth_table.count("1") == len(self.truth_table):
            return 1
        return None

    @staticmethod
    def _append_mcx(
        gates: list[Gate],
        controls: tuple[int, ...],
        target: int,
        ancillas: tuple[int, ...],
    ) -> None:
        """Decompone un MCX usando esclusivamente CX e CCX."""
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

    def build_oracle(self) -> CircuitSpec:
        """Costruisce U_f: |x,y> -> |x,y XOR f(x)>."""
        gates: list[Gate] = []
        controls = tuple(range(self.num_qubits))
        target = self.num_qubits
        ancillas = tuple(
            range(self.num_qubits + 1, self.total_qubits)
        )

        if self.constant_value == 1:
            gates.append(Gate("X", (target,)))
        elif self.constant_value is None:
            for index, value in enumerate(self.truth_table):
                if value == "0":
                    continue

                state = format(index, f"0{self.num_qubits}b")
                zero_qubits = tuple(
                    qubit
                    for qubit, bit in enumerate(state)
                    if bit == "0"
                )

                for qubit in zero_qubits:
                    gates.append(Gate("X", (qubit,)))

                self._append_mcx(gates, controls, target, ancillas)

                for qubit in reversed(zero_qubits):
                    gates.append(Gate("X", (qubit,)))

        return CircuitSpec(
            num_qubits=self.total_qubits,
            gates=tuple(gates),
            measurements=(),
        )

    def build(self) -> CircuitSpec:
        """Costruisce il circuito completo di Deutsch-Jozsa."""
        gates: list[Gate] = []
        target = self.num_qubits

        # Sovrapposizione uniforme degli input.
        for qubit in range(self.num_qubits):
            gates.append(Gate("H", (qubit,)))

        # Ancilla di fase |->.
        gates.append(Gate("X", (target,)))
        gates.append(Gate("H", (target,)))

        # Oracolo reversibile.
        gates.extend(self.build_oracle().gates)

        # Trasformata di Hadamard finale sugli input.
        for qubit in range(self.num_qubits):
            gates.append(Gate("H", (qubit,)))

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
        """Esegue il circuito sul backend selezionato."""
        if not isinstance(backend, Backend):
            raise TypeError("backend deve implementare Backend")

        return backend.run(self.build(), shots=shots)

    def interpret(self, result: ExecutionResult) -> str:
        """Interpreta il risultato: 'constant' oppure 'balanced'."""
        if not isinstance(result, ExecutionResult):
            raise TypeError("result deve essere un ExecutionResult")

        observed = []

        for bitstring, count in result.counts.items():
            if count == 0:
                continue

            normalized = bitstring.replace(" ", "")

            if (
                len(normalized) != self.num_qubits
                or any(bit not in "01" for bit in normalized)
            ):
                raise ValueError("Il risultato contiene bitstring non validi")

            observed.append(normalized)

        if not observed:
            raise ValueError("Il risultato non contiene misurazioni valide")

        if all(state == "0" * self.num_qubits for state in observed):
            return "constant"

        return "balanced"
