"""Serializzazione JSON canonica dei circuiti quantistici."""

import json
from collections.abc import Mapping
from typing import Any

from quantum_sdk.circuits import CircuitSpec, Gate, Measurement

SCHEMA_VERSION = "1.0"


def circuit_to_dict(circuit: CircuitSpec) -> dict[str, Any]:
    """Converte un CircuitSpec in un dizionario JSON compatibile."""
    if not isinstance(circuit, CircuitSpec):
        raise TypeError("circuit must be a CircuitSpec")

    return {
        "schema_version": SCHEMA_VERSION,
        "type": "circuit",
        "num_qubits": circuit.num_qubits,
        "gates": [
            {
                "name": gate.name,
                "qubits": list(gate.qubits),
                "params": list(gate.params),
            }
            for gate in circuit.gates
        ],
        "measurements": [
            {
                "qubit": measurement.qubit,
                "classical_bit": measurement.classical_bit,
            }
            for measurement in circuit.measurements
        ],
    }


def circuit_from_dict(data: Mapping[str, Any]) -> CircuitSpec:
    """Ricostruisce un CircuitSpec da un dizionario validando lo schema."""
    if not isinstance(data, Mapping):
        raise TypeError("data must be a mapping")

    expected = {
        "schema_version",
        "type",
        "num_qubits",
        "gates",
        "measurements",
    }
    if set(data.keys()) != expected:
        raise ValueError("Invalid circuit fields")

    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported circuit schema version")

    if data["type"] != "circuit":
        raise ValueError("Invalid serialized object type")

    if not isinstance(data["gates"], list):
        raise ValueError("gates must be a list")  # noqa: TRY004

    if not isinstance(data["measurements"], list):
        raise ValueError("measurements must be a list")  # noqa: TRY004

    gates = []
    for item in data["gates"]:
        if not isinstance(item, Mapping):
            raise ValueError("Each gate must be a mapping")  # noqa: TRY004
        if set(item.keys()) != {"name", "qubits", "params"}:
            raise ValueError("Invalid gate fields")
        if not isinstance(item["qubits"], list):
            raise ValueError("gate qubits must be a list")  # noqa: TRY004
        if not isinstance(item["params"], list):
            raise ValueError("gate params must be a list")  # noqa: TRY004

        gates.append(
            Gate(
                name=item["name"],
                qubits=tuple(item["qubits"]),
                params=tuple(item["params"]),
            )
        )

    measurements = []
    for item in data["measurements"]:
        if not isinstance(item, Mapping):
            raise ValueError("Each measurement must be a mapping")  # noqa: TRY004
        if set(item.keys()) != {"qubit", "classical_bit"}:
            raise ValueError("Invalid measurement fields")

        measurements.append(
            Measurement(
                qubit=item["qubit"],
                classical_bit=item["classical_bit"],
            )
        )

    return CircuitSpec(
        num_qubits=data["num_qubits"],
        gates=tuple(gates),
        measurements=tuple(measurements),
    )


def circuit_to_json(circuit: CircuitSpec, *, indent: int | None = 2) -> str:
    """Serializza un circuito in JSON deterministico."""
    return json.dumps(
        circuit_to_dict(circuit),
        sort_keys=True,
        indent=indent,
        allow_nan=False,
    )


def circuit_from_json(payload: str) -> CircuitSpec:
    """Deserializza JSON e ricostruisce un circuito validato."""
    if not isinstance(payload, str):
        raise TypeError("payload must be a string")

    def reject_constant(value: str) -> None:
        raise ValueError(f"Invalid JSON constant: {value}")

    data = json.loads(payload, parse_constant=reject_constant)
    return circuit_from_dict(data)
