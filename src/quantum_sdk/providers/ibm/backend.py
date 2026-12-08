from collections.abc import Callable

from quantum_sdk.backends import Backend
from quantum_sdk.circuits import CircuitSpec
from quantum_sdk.results import ExecutionResult


class IBMBackend(Backend):
    """Backend IBM Quantum basato su SamplerV2."""

    def __init__(
        self,
        backend_name: str,
        token: str | None = None,
        instance: str | None = None,
        channel: str = "ibm_quantum_platform",
        service_factory: Callable | None = None,
        sampler_factory: Callable | None = None,
    ) -> None:
        if not isinstance(backend_name, str) or not backend_name.strip():
            raise ValueError("backend_name must be a non-empty string")

        if token is not None and (not isinstance(token, str) or not token.strip()):
            raise ValueError("token must be a non-empty string")

        self._backend_name = backend_name
        self._token = token
        self._instance = instance
        self._channel = channel
        self._service_factory = service_factory
        self._sampler_factory = sampler_factory

    @property
    def name(self) -> str:
        return f"ibm:{self._backend_name}"

    @staticmethod
    def _build_circuit(circuit: CircuitSpec):
        from qiskit import QuantumCircuit

        qc = QuantumCircuit(circuit.num_qubits, circuit.num_clbits)

        for gate in circuit.gates:
            # SDK MSB-first -> Qiskit little-endian.
            q = tuple(circuit.num_qubits - 1 - i for i in gate.qubits)
            p = gate.params

            match gate.name:
                case "I":
                    qc.id(q[0])
                case "X":
                    qc.x(q[0])
                case "Y":
                    qc.y(q[0])
                case "Z":
                    qc.z(q[0])
                case "H":
                    qc.h(q[0])
                case "S":
                    qc.s(q[0])
                case "T":
                    qc.t(q[0])
                case "RX":
                    qc.rx(p[0], q[0])
                case "RY":
                    qc.ry(p[0], q[0])
                case "RZ":
                    qc.rz(p[0], q[0])
                case "CX":
                    qc.cx(q[0], q[1])
                case "CZ":
                    qc.cz(q[0], q[1])
                case "SWAP":
                    qc.swap(q[0], q[1])
                case "CCX":
                    qc.ccx(q[0], q[1], q[2])
                case _:
                    raise ValueError(f"Unsupported gate: {gate.name}")

        for measurement in circuit.measurements:
            qc.measure(
                circuit.num_qubits - 1 - measurement.qubit,
                measurement.classical_bit,
            )

        return qc

    def run(self, circuit: CircuitSpec, shots: int = 1024) -> ExecutionResult:
        if not isinstance(circuit, CircuitSpec):
            raise TypeError("circuit must be a CircuitSpec")

        if isinstance(shots, bool) or not isinstance(shots, int) or shots < 1:
            raise ValueError("shots must be a positive integer")

        if not circuit.measurements:
            raise ValueError("Circuit must contain at least one measurement")

        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

        service_factory = self._service_factory or QiskitRuntimeService
        sampler_factory = self._sampler_factory or SamplerV2

        service_options = {"channel": self._channel}

        if self._token is not None:
            service_options["token"] = self._token

        if self._instance is not None:
            service_options["instance"] = self._instance

        service = service_factory(**service_options)
        backend = service.backend(self._backend_name)

        sampler = sampler_factory(mode=backend)
        from qiskit import transpile

        qiskit_circuit = self._build_circuit(circuit)
        isa_circuit = transpile(qiskit_circuit, backend=backend)

        job = sampler.run([isa_circuit], shots=shots)
        result = job.result()

        data = result[0].data
        registers = [
            value
            for _, value in data.items()
            if callable(getattr(value, "get_counts", None))
        ]

        if len(registers) != 1:
            raise ValueError(
                "Expected exactly one classical measurement register"
            )

        counts = registers[0].get_counts()

        return ExecutionResult(
            backend=self.name,
            shots=shots,
            counts={str(key): int(value) for key, value in counts.items()},
            metadata={
                "provider": "qiskit-ibm-runtime",
                "sampler": "SamplerV2",
                "hardware_backend": self._backend_name,
            },
        )
