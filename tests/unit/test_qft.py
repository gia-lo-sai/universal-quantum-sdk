import cmath
import math

import pytest

from quantum_sdk.transforms import build_qft


def simulate(circuit, initial_state):
    """Simulatore minimale per H, RZ, CX e SWAP."""
    n = circuit.num_qubits
    size = 1 << n

    state = [0j] * size
    state[initial_state] = 1 + 0j

    def bit(index, qubit):
        return (index >> (n - 1 - qubit)) & 1

    for gate in circuit.gates:
        if gate.name == "H":
            q = gate.qubits[0]
            updated = state.copy()
            scale = 1 / math.sqrt(2)

            for index in range(size):
                if bit(index, q) == 0:
                    other = index | (1 << (n - 1 - q))
                    a = state[index]
                    b = state[other]
                    updated[index] = (a + b) * scale
                    updated[other] = (a - b) * scale

            state = updated

        elif gate.name == "RZ":
            q = gate.qubits[0]
            angle = gate.params[0]

            for index in range(size):
                sign = 1 if bit(index, q) else -1
                state[index] *= cmath.exp(1j * sign * angle / 2)

        elif gate.name == "CX":
            control, target = gate.qubits
            updated = state.copy()

            for index in range(size):
                if bit(index, control) and not bit(index, target):
                    other = index ^ (1 << (n - 1 - target))
                    updated[index], updated[other] = (
                        state[other],
                        state[index],
                    )

            state = updated

        elif gate.name == "SWAP":
            first, second = gate.qubits
            updated = state.copy()

            for index in range(size):
                if bit(index, first) != bit(index, second):
                    mask = (
                        (1 << (n - 1 - first))
                        | (1 << (n - 1 - second))
                    )
                    other = index ^ mask
                    updated[index] = state[other]

            state = updated

        else:
            raise AssertionError(f"Porta non gestita: {gate.name}")

    return state


def assert_equal_up_to_global_phase(actual, expected):
    """Confronta due stati ignorando una fase globale."""
    overlap = sum(
        a.conjugate() * b
        for a, b in zip(expected, actual)
    )

    assert abs(abs(overlap) - 1.0) < 1e-9

    phase = overlap / abs(overlap)

    for actual_value, expected_value in zip(actual, expected):
        assert abs(actual_value - phase * expected_value) < 1e-9


@pytest.mark.parametrize("num_qubits", [1, 2, 3])
def test_qft_matches_fourier_definition(num_qubits):
    circuit = build_qft(num_qubits)
    size = 1 << num_qubits

    for input_state in range(size):
        actual = simulate(circuit, input_state)

        expected = [
            cmath.exp(
                2j * math.pi * input_state * output_state / size
            ) / math.sqrt(size)
            for output_state in range(size)
        ]

        assert_equal_up_to_global_phase(actual, expected)


@pytest.mark.parametrize("num_qubits", [1, 2, 3])
def test_inverse_qft_recovers_initial_state(num_qubits):
    forward = build_qft(num_qubits)
    inverse = build_qft(num_qubits, inverse=True)

    size = 1 << num_qubits

    for input_state in range(size):
        transformed = simulate(forward, input_state)

        # Applica la QFT inversa allo stato ottenuto.
        # Il simulatore accetta uno stato iniziale base:
        # qui si usa una versione generalizzata.
        result = [0j] * size

        for basis_state, amplitude in enumerate(transformed):
            if abs(amplitude) < 1e-15:
                continue

            output = simulate(inverse, basis_state)

            for index, value in enumerate(output):
                result[index] += amplitude * value

        expected = [0j] * size
        expected[input_state] = 1 + 0j

        assert_equal_up_to_global_phase(result, expected)


def test_qft_without_swaps_has_no_swap_gates():
    circuit = build_qft(3, swaps=False)

    assert not any(gate.name == "SWAP" for gate in circuit.gates)


def test_qft_with_swaps_contains_swap_gate():
    circuit = build_qft(3, swaps=True)

    assert any(gate.name == "SWAP" for gate in circuit.gates)


def test_qft_has_no_measurements():
    circuit = build_qft(3)

    assert circuit.measurements == ()


@pytest.mark.parametrize("value", [0, -1, 33, True, 1.5, "3"])
def test_qft_rejects_invalid_qubit_count(value):
    with pytest.raises(ValueError):
        build_qft(value)


def test_qft_rejects_invalid_inverse_type():
    with pytest.raises(TypeError):
        build_qft(2, inverse=1)


def test_qft_rejects_invalid_swaps_type():
    with pytest.raises(TypeError):
        build_qft(2, swaps=1)


@pytest.mark.parametrize("num_qubits", range(1, 9))
def test_qft_public_api_and_gate_count(num_qubits):
    from quantum_sdk.circuits import CircuitSpec

    circuit = build_qft(num_qubits)
    expected = (
        num_qubits
        + 5 * num_qubits * (num_qubits - 1) // 2
        + num_qubits // 2
    )

    assert isinstance(circuit, CircuitSpec)
    assert circuit.num_qubits == num_qubits
    assert len(circuit.gates) == expected
    assert circuit.measurements == ()


def test_qft_public_namespace_exports_build_qft():
    from quantum_sdk import transforms

    assert transforms.build_qft is build_qft
    assert transforms.__all__ == ["build_qft"]


@pytest.mark.parametrize("num_qubits", range(1, 9))
def test_inverse_qft_gate_count(num_qubits):
    forward = build_qft(num_qubits)
    inverse = build_qft(num_qubits, inverse=True)

    assert len(inverse.gates) == len(forward.gates)
    assert inverse.measurements == ()


@pytest.mark.parametrize("num_qubits", range(1, 9))
def test_qft_without_swaps_gate_count(num_qubits):
    circuit = build_qft(num_qubits, swaps=False)
    expected = num_qubits + 5 * num_qubits * (num_qubits - 1) // 2

    assert len(circuit.gates) == expected
    assert not any(gate.name == "SWAP" for gate in circuit.gates)
