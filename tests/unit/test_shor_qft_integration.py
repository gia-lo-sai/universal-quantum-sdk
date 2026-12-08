"""Test di integrazione tra QFT autonoma e algoritmo di Shor."""

from quantum_sdk.algorithms.shor.factorizer import ShorFactorizer
from quantum_sdk.circuits.gates import Gate
from quantum_sdk.transforms import build_qft


def _gate_signature(gate: Gate) -> tuple:
    """Restituisce la rappresentazione confrontabile di un gate."""
    return gate.name, gate.qubits, gate.params


def test_shor_uses_standalone_inverse_qft() -> None:
    """La QFT inversa di Shor deve coincidere con quella autonoma."""
    shor_circuit = ShorFactorizer.build_circuit()

    qft_circuit = build_qft(
        ShorFactorizer.CONTROL_QUBITS,
        inverse=True,
    )

    qft_gate_count = len(qft_circuit.gates)

    assert qft_gate_count > 0
    assert len(shor_circuit.gates) >= qft_gate_count

    actual_gates = shor_circuit.gates[-qft_gate_count:]

    expected_gates = tuple(
        Gate(
            gate.name,
            tuple(
                index
                for index in gate.qubits
            ),
            gate.params,
        )
        for gate in qft_circuit.gates
    )

    actual_signatures = tuple(
        _gate_signature(gate)
        for gate in actual_gates
    )

    expected_signatures = tuple(
        _gate_signature(gate)
        for gate in expected_gates
    )

    assert actual_signatures == expected_signatures


def test_shor_qft_uses_control_register() -> None:
    """La QFT deve operare esclusivamente sui qubit di controllo."""
    circuit = ShorFactorizer.build_circuit()

    qft = build_qft(
        ShorFactorizer.CONTROL_QUBITS,
        inverse=True,
    )

    qft_gates = circuit.gates[-len(qft.gates):]

    control_qubits = set(
        range(ShorFactorizer.CONTROL_QUBITS)
    )

    for gate in qft_gates:
        assert set(gate.qubits).issubset(control_qubits)
