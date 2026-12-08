"""Quantum Fourier Transform indipendente dai provider."""

import math

from quantum_sdk.circuits import CircuitSpec, Gate


def _append_controlled_phase(
    gates: list[Gate],
    control: int,
    target: int,
    angle: float,
) -> None:
    """Decompone una controlled-phase usando RZ e CX.

    La decomposizione è equivalente a CP(angle) a meno di una
    fase globale, irrilevante per le probabilità di misura.
    """
    half = angle / 2

    gates.append(Gate("RZ", (control,), (half,)))
    gates.append(Gate("RZ", (target,), (half,)))
    gates.append(Gate("CX", (control, target)))
    gates.append(Gate("RZ", (target,), (-half,)))
    gates.append(Gate("CX", (control, target)))


def build_qft(
    num_qubits: int,
    *,
    inverse: bool = False,
    swaps: bool = True,
) -> CircuitSpec:
    """Costruisce la QFT o la sua inversa.

    Convenzione:
        - qubit 0 rappresenta il bit più significativo;
        - swaps=True ripristina l'ordine standard dei bit;
        - il circuito non contiene misurazioni.
    """
    if (
        isinstance(num_qubits, bool)
        or not isinstance(num_qubits, int)
        or not 1 <= num_qubits <= 32
    ):
        raise ValueError("num_qubits deve essere compreso tra 1 e 32")

    if not isinstance(inverse, bool):
        raise TypeError("inverse deve essere booleano")

    if not isinstance(swaps, bool):
        raise TypeError("swaps deve essere booleano")

    gates: list[Gate] = []

    for target in range(num_qubits):
        gates.append(Gate("H", (target,)))

        for control in range(target + 1, num_qubits):
            angle = math.pi / (2 ** (control - target))
            _append_controlled_phase(
                gates,
                target,
                control,
                angle,
            )

    if swaps:
        for index in range(num_qubits // 2):
            gates.append(
                Gate(
                    "SWAP",
                    (index, num_qubits - 1 - index),
                )
            )

    if inverse:
        inverse_gates = []

        for gate in reversed(gates):
            if gate.name == "RZ":
                inverse_gates.append(
                    Gate("RZ", gate.qubits, (-gate.params[0],))
                )
            else:
                inverse_gates.append(gate)

        gates = inverse_gates

    return CircuitSpec(
        num_qubits=num_qubits,
        gates=tuple(gates),
    )
