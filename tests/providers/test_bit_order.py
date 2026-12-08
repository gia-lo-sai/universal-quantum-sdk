from quantum_sdk.circuits import CircuitSpec, Gate, Measurement
from quantum_sdk.providers.aer import AerBackend
from quantum_sdk.providers.ibm.backend import IBMBackend
from quantum_sdk.transforms import build_qft


def _asymmetric_qft_circuit():
    qft = build_qft(2)
    return CircuitSpec(
        num_qubits=2,
        gates=(Gate("H", (0,)),) + qft.gates,
        measurements=(
            Measurement(0, 1),
            Measurement(1, 0),
        ),
    )


def test_aer_preserves_sdk_msb_order():
    result = AerBackend().run(_asymmetric_qft_circuit(), shots=4096)

    assert set(result.counts).issubset({"00", "10"})
    assert result.counts.get("00", 0) > 0
    assert result.counts.get("10", 0) > 0


def test_ibm_circuit_maps_sdk_qubits_to_qiskit_order():
    circuit = _asymmetric_qft_circuit()
    qc = IBMBackend._build_circuit(circuit)

    # SDK q0 -> Qiskit q1; SDK q1 -> Qiskit q0.
    assert qc.find_bit(qc.data[0].qubits[0]).index == 1

    # Le misure mantengono gli indici classici esplicitamente richiesti.
    measurements = [
        instruction
        for instruction in qc.data
        if instruction.operation.name == "measure"
    ]

    assert [
        (
            qc.find_bit(instruction.qubits[0]).index,
            qc.find_bit(instruction.clbits[0]).index,
        )
        for instruction in measurements
    ] == [(1, 1), (0, 0)]


def test_shor_assigns_controlled_powers_msb_first():
    circuit = __import__(
        "quantum_sdk.algorithms.shor.factorizer",
        fromlist=["ShorFactorizer"],
    ).ShorFactorizer.build_circuit()

    # I primi quattro gate sono gli H del registro di controllo.
    assert [gate.name for gate in circuit.gates[:4]] == ["H"] * 4

    # U^(1) su q3.
    assert circuit.gates[4].name == "CCX"
    assert circuit.gates[4].qubits == (3, 4, 5)
    assert circuit.gates[5].name == "CX"
    assert circuit.gates[5].qubits == (3, 4)

    # U^(2) su q2.
    assert circuit.gates[6].name == "CX"
    assert circuit.gates[6].qubits == (2, 5)

    # q0 MSB -> c3; q3 LSB -> c0.
    assert [
        (measurement.qubit, measurement.classical_bit)
        for measurement in circuit.measurements
    ] == [(0, 3), (1, 2), (2, 1), (3, 0)]
