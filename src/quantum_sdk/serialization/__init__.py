"""API pubblica per la serializzazione dei circuiti e dei risultati."""

from quantum_sdk.serialization.circuits import (
    circuit_from_dict,
    circuit_from_json,
    circuit_to_dict,
    circuit_to_json,
)
from quantum_sdk.serialization.results import (
    execution_result_from_dict,
    execution_result_from_json,
    execution_result_to_dict,
    execution_result_to_json,
)

__all__ = [
    "circuit_from_dict",
    "circuit_from_json",
    "circuit_to_dict",
    "circuit_to_json",
    "execution_result_from_dict",
    "execution_result_from_json",
    "execution_result_to_dict",
    "execution_result_to_json",
]
