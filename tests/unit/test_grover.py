import pytest

from quantum_sdk.algorithms import Grover
from quantum_sdk.circuits import Measurement


@pytest.mark.parametrize(
    ("num_qubits", "target", "ancillas", "iterations"),
    [
        (3, "110", 0, 2),
        (4, "1011", 1, 3),
        (5, "10110", 2, 4),
    ],
)
def test_grover_configuration(num_qubits, target, ancillas, iterations):
    grover = Grover(num_qubits, target)

    assert grover.num_ancillas == ancillas
    assert grover.total_qubits == num_qubits + ancillas
    assert grover.optimal_iterations() == iterations


def test_grover_measurements_follow_sdk_msb_order():
    grover = Grover(4, "1011")
    circuit = grover.build()

    assert circuit.measurements == (
        Measurement(0, 3),
        Measurement(1, 2),
        Measurement(2, 1),
        Measurement(3, 0),
    )


def test_grover_oracle_uses_ancilla_decomposition():
    grover = Grover(4, "1011")
    oracle = grover.build_oracle()

    ccx_gates = [gate for gate in oracle.gates if gate.name == "CCX"]

    assert len(ccx_gates) == 3
    assert grover.num_ancillas == 1


def test_grover_all_states_marked_requires_no_iterations():
    grover = Grover(2, ["00", "01", "10", "11"])

    assert grover.optimal_iterations() == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"num_qubits": 0, "target_states": "0"},
        {"num_qubits": 3, "target_states": ""},
        {"num_qubits": 3, "target_states": "1111"},
        {"num_qubits": 3, "target_states": "10x"},
        {"num_qubits": 3, "target_states": ["101", "101"]},
        {"num_qubits": 3, "target_states": "101", "iterations": -1},
    ],
)
def test_grover_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        Grover(**kwargs)
