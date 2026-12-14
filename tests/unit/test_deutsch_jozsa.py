import pytest

from quantum_sdk.algorithms import DeutschJozsa
from quantum_sdk.circuits import Measurement
from quantum_sdk.results import ExecutionResult


@pytest.mark.parametrize(
    ("num_qubits", "table", "expected"),
    [
        (1, "00", 0),
        (1, "11", 1),
        (1, "01", None),
        (2, "0000", 0),
        (2, "1111", 1),
        (2, "0011", None),
        (3, "00000000", 0),
        (3, "11111111", 1),
        (3, "00001111", None),
    ],
)
def test_deutsch_jozsa_configuration(num_qubits, table, expected):
    algorithm = DeutschJozsa(num_qubits, table)

    assert algorithm.constant_value == expected
    assert algorithm.total_qubits == (
        num_qubits + 1 + max(0, num_qubits - 2)
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"num_qubits": 0, "truth_table": "0"},
        {"num_qubits": 17, "truth_table": "0"},
        {"num_qubits": True, "truth_table": "0"},
        {"num_qubits": 3, "truth_table": "000"},
        {"num_qubits": 3, "truth_table": "0000000"},
        {"num_qubits": 3, "truth_table": "0000000x"},
        {"num_qubits": 3, "truth_table": "00000002"},
        {"num_qubits": 3, "truth_table": "00000001"},
        {"num_qubits": 2, "truth_table": "0001"},
    ],
)
def test_deutsch_jozsa_invalid_configuration(kwargs):
    with pytest.raises((TypeError, ValueError)):
        DeutschJozsa(**kwargs)


def test_deutsch_jozsa_measurements_follow_msb_order():
    algorithm = DeutschJozsa(3, "00001111")
    circuit = algorithm.build()

    assert circuit.measurements == (
        Measurement(0, 2),
        Measurement(1, 1),
        Measurement(2, 0),
    )


def test_deutsch_jozsa_uses_only_input_measurements():
    algorithm = DeutschJozsa(4, "0000000011111111")
    circuit = algorithm.build()

    assert len(circuit.measurements) == 4
    assert {measurement.qubit for measurement in circuit.measurements} == {
        0, 1, 2, 3
    }


def test_deutsch_jozsa_oracle_constant_zero_is_empty():
    algorithm = DeutschJozsa(3, "00000000")

    assert algorithm.build_oracle().gates == ()


def test_deutsch_jozsa_oracle_constant_one_flips_ancilla():
    algorithm = DeutschJozsa(3, "11111111")
    oracle = algorithm.build_oracle()

    assert len(oracle.gates) == 1
    assert oracle.gates[0].name == "X"
    assert oracle.gates[0].qubits == (3,)


def test_deutsch_jozsa_oracle_uses_mcx_decomposition():
    algorithm = DeutschJozsa(3, "00001111")
    oracle = algorithm.build_oracle()

    assert any(gate.name == "CCX" for gate in oracle.gates)
    assert all(gate.name in {"X", "CX", "CCX"} for gate in oracle.gates)


def test_deutsch_jozsa_build_has_expected_qubit_count():
    algorithm = DeutschJozsa(4, "0000000011111111")
    circuit = algorithm.build()

    assert circuit.num_qubits == 7
    assert len(circuit.measurements) == 4


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        ({"000": 1024}, "constant"),
        ({"100": 1024}, "balanced"),
        ({"001": 1024}, "balanced"),
        ({"010": 1024}, "balanced"),
        ({"000": 500, "100": 524}, "balanced"),
    ],
)
def test_deutsch_jozsa_interpretation(counts, expected):
    algorithm = DeutschJozsa(3, "00001111")
    result = ExecutionResult(
        backend="test",
        shots=1024,
        counts=counts,
    )

    assert algorithm.interpret(result) == expected


@pytest.mark.parametrize(
    "counts",
    [
        {},
        {"00": 1024},
        {"000x": 1024},
    ],
)
def test_deutsch_jozsa_rejects_invalid_results(counts):
    algorithm = DeutschJozsa(3, "00001111")
    result = ExecutionResult(
        backend="test",
        shots=1024,
        counts=counts,
    )

    with pytest.raises(ValueError):
        algorithm.interpret(result)


def test_deutsch_jozsa_rejects_wrong_result_type():
    algorithm = DeutschJozsa(3, "00001111")

    with pytest.raises(TypeError):
        algorithm.interpret({"000": 1024})


def test_deutsch_jozsa_aer_simulation():
    pytest.importorskip("qiskit")
    pytest.importorskip("qiskit_aer")

    from quantum_sdk.providers.aer.backend import AerBackend

    cases = [
        ("00000000", "constant"),
        ("11111111", "constant"),
        ("00001111", "balanced"),
        ("01010101", "balanced"),
        ("01101001", "balanced"),
    ]

    backend = AerBackend()

    for table, expected in cases:
        algorithm = DeutschJozsa(3, table)
        result = algorithm.run(backend, shots=512)

        assert algorithm.interpret(result) == expected
