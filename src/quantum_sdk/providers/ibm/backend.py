from collections.abc import Mapping
from typing import Callable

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

        if token is not None and not token.strip():
            raise ValueError("token cannot be empty")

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
            q = gate.qubits
            p = gate.params

            operations = {
                "I": lambda: qc.id(q[0]),
                "X": lambda: qc.x(q[0]),
                "Y": lambda: qc.y(q[0]),
                "Z": lambda: qc.z(q[0]),
                "H": lambda: qc.h(q[0]),
                "S": lambda: qc.s(q[0]),
                "T": lambda: qc.t(q[0]),
                "RX": lambda: qc.rx(p[0], q[0]),
                "RY": lambda: qc.ry(p[0], q[0]),
                "RZ": lambda: qc.rz(p[0], q[0]),
                "CX": lambda: qc.cx(q[0], q[1]),
                "CZ": lambda: qc.cz(q[0], q[1]),
                "SWAP": lambda: qc.swap(q[0], q[1]),
                "CCX": lambda: qc.ccx(q[0], q[1], q[2]),
            }

            operation = operations.get(gate.name)
            if operation is None:
                raise ValueError(f"Unsupported gate: {gate.name}")
            operation()

        for measurement in circuit.measurements:
            qc.measure(measurement.qubit, measurement.classical_bit)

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
        job = sampler.run([self._build_circuit(circuit)], shots=shots)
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
