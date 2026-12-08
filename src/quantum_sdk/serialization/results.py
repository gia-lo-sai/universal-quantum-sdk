"""Serializzazione JSON canonica dei risultati di esecuzione."""

import json
from collections.abc import Mapping
from typing import Any

from quantum_sdk.results import ExecutionResult

SCHEMA_VERSION = "1.0"


def execution_result_to_dict(result: ExecutionResult) -> dict[str, Any]:
    """Converte un ExecutionResult in un dizionario JSON compatibile."""
    if not isinstance(result, ExecutionResult):
        raise TypeError("result must be an ExecutionResult")

    return {
        "schema_version": SCHEMA_VERSION,
        "type": "execution_result",
        "backend": result.backend,
        "shots": result.shots,
        "counts": dict(result.counts),
        "metadata": dict(result.metadata),
    }


def execution_result_from_dict(data: Mapping[str, Any]) -> ExecutionResult:
    """Ricostruisce un ExecutionResult validando lo schema."""
    if not isinstance(data, Mapping):
        raise TypeError("data must be a mapping")

    expected = {
        "schema_version",
        "type",
        "backend",
        "shots",
        "counts",
        "metadata",
    }

    if set(data.keys()) != expected:
        raise ValueError("Invalid execution result fields")

    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported execution result schema version")

    if data["type"] != "execution_result":
        raise ValueError("Invalid serialized object type")

    if not isinstance(data["counts"], Mapping):
        raise ValueError("counts must be a mapping")  # noqa: TRY004

    if not isinstance(data["metadata"], Mapping):
        raise ValueError("metadata must be a mapping")  # noqa: TRY004

    return ExecutionResult(
        backend=data["backend"],
        shots=data["shots"],
        counts=dict(data["counts"]),
        metadata=dict(data["metadata"]),
    )


def execution_result_to_json(
    result: ExecutionResult,
    *,
    indent: int | None = 2,
) -> str:
    """Serializza un risultato in JSON deterministico."""
    return json.dumps(
        execution_result_to_dict(result),
        sort_keys=True,
        indent=indent,
        allow_nan=False,
    )


def execution_result_from_json(payload: str) -> ExecutionResult:
    """Deserializza JSON e ricostruisce un risultato validato."""
    if not isinstance(payload, str):
        raise TypeError("payload must be a string")

    def reject_constant(value: str) -> None:
        raise ValueError(f"Invalid JSON constant: {value}")

    data = json.loads(payload, parse_constant=reject_constant)
    return execution_result_from_dict(data)
