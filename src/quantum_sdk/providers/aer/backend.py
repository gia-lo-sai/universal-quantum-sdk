from quantum_sdk.backends import Backend
from quantum_sdk.circuits import CircuitSpec
from quantum_sdk.results import ExecutionResult


class AerBackend(Backend):
    """Backend locale basato su Qiskit Aer."""

    @property
    def name(self) -> str:
        return "qiskit-aer"

    def run(self, circuit: CircuitSpec, shots: int = 1024) -> ExecutionResult:
        if not isinstance(circuit, CircuitSpec):
            raise TypeError("circuit must be a CircuitSpec")

        if isinstance(shots, bool) or not isinstance(shots, int) or shots < 1:
            raise ValueError("shots must be a positive integer")

        if not circuit.measurements:
            raise ValueError("Circuit must contain at least one measurement")

        # Import lazy: Qiskit è necessario solo durante l'esecuzione.
        from qiskit import QuantumCircuit as QiskitCircuit
        from qiskit import transpile
        from qiskit_aer import AerSimulator

        qc = QiskitCircuit(circuit.num_qubits, circuit.num_clbits)

        for gate in circuit.gates:
            # SDK MSB-first -> Qiskit little-endian.
            q = tuple(circuit.num_qubits - 1 - i for i in gate.qubits)
            p = gate.params

            if gate.name == "I":
                qc.id(q[0])
            elif gate.name == "X":
                qc.x(q[0])
            elif gate.name == "Y":
                qc.y(q[0])
            elif gate.name == "Z":
                qc.z(q[0])
            elif gate.name == "H":
                qc.h(q[0])
            elif gate.name == "S":
                qc.s(q[0])
            elif gate.name == "T":
                qc.t(q[0])
            elif gate.name == "RX":
                qc.rx(p[0], q[0])
            elif gate.name == "RY":
                qc.ry(p[0], q[0])
            elif gate.name == "RZ":
                qc.rz(p[0], q[0])
            elif gate.name == "CX":
                qc.cx(q[0], q[1])
            elif gate.name == "CZ":
                qc.cz(q[0], q[1])
            elif gate.name == "SWAP":
                qc.swap(q[0], q[1])
            elif gate.name == "CCX":
                qc.ccx(q[0], q[1], q[2])
            else:
                raise ValueError(f"Unsupported gate: {gate.name}")

        for measurement in circuit.measurements:
            qc.measure(
                circuit.num_qubits - 1 - measurement.qubit,
                measurement.classical_bit,
            )

        simulator = AerSimulator()
        compiled = transpile(qc, simulator)
        raw_result = simulator.run(compiled, shots=shots).result()
        counts = raw_result.get_counts(compiled)

        return ExecutionResult(
            backend=self.name,
            shots=shots,
            counts={str(key): int(value) for key, value in counts.items()},
            metadata={
                "provider": "qiskit-aer",
                "simulator": "AerSimulator",
            },
        )
