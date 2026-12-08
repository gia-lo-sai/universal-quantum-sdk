"""Command-line interface for Universal Quantum SDK."""

import argparse
import importlib.util
import os
import platform
import sys
from pathlib import Path

from quantum_sdk import __version__
from quantum_sdk.circuits import QuantumCircuit
from quantum_sdk.serialization import (
    circuit_from_json,
    circuit_to_json,
    execution_result_to_json,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qiskit-sdk",
        description="Universal Quantum SDK command-line interface",
    )
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(
        "info",
        help="Mostra le informazioni dello SDK",
    )

    subparsers.add_parser(
        "backends",
        help="Mostra i backend disponibili",
    )

    circuit_parser = subparsers.add_parser(
        "circuit",
        help="Genera circuiti di esempio",
    )
    circuit_sub = circuit_parser.add_subparsers(
        dest="circuit_type",
        required=True,
    )

    bell_parser = circuit_sub.add_parser(
        "bell",
        help="Genera un circuito Bell",
    )
    bell_parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="File JSON di destinazione",
    )

    validate_parser = subparsers.add_parser(
        "validate",
        help="Valida un circuito JSON",
    )
    validate_parser.add_argument("file", type=Path)

    run_parser = subparsers.add_parser(
        "run",
        help="Esegue un circuito",
    )
    run_parser.add_argument("file", type=Path)
    run_parser.add_argument(
        "--backend",
        required=True,
        help="Backend: qiskit-aer oppure ibm:<backend_name>",
    )
    run_parser.add_argument(
        "--shots",
        type=int,
        default=1024,
        help="Numero di shots",
    )

    return parser


def command_info() -> int:
    print(f"Universal Quantum SDK: {__version__}")
    print(f"Python: {platform.python_version()}")
    print("Runtime dependencies: none")
    return 0


def command_backends() -> int:
    print("Backend disponibili:")

    providers = (
        ("qiskit-aer", ("qiskit", "qiskit_aer")),
        ("ibm-quantum", ("qiskit", "qiskit_ibm_runtime")),
    )

    for name, modules in providers:
        available = all(
            importlib.util.find_spec(module) is not None
            for module in modules
        )
        status = (
            "dipendenze presenti"
            if available
            else "dipendenze mancanti"
        )
        print(f"  {name}: {status}")

    print("\nNessun backend remoto viene avviato automaticamente.")
    return 0


def command_bell(output: Path | None) -> int:
    circuit = (
        QuantumCircuit(2)
        .h(0)
        .cx(0, 1)
        .measure_all()
        .build()
    )

    serialized = circuit_to_json(circuit)

    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            serialized + "\n",
            encoding="utf-8",
        )
        print(f"Circuito Bell salvato in: {output}")
    else:
        print(serialized)

    return 0


def load_circuit(file: Path):
    return circuit_from_json(
        file.read_text(encoding="utf-8")
    )


def command_validate(file: Path) -> int:
    circuit = load_circuit(file)

    print("VALIDATION: OK")
    print(f"Qubits: {circuit.num_qubits}")
    print(f"Classical bits: {circuit.num_clbits}")
    print(f"Gates: {len(circuit.gates)}")
    print(f"Measurements: {len(circuit.measurements)}")

    return 0


def command_run(
    file: Path,
    backend_name: str,
    shots: int,
) -> int:
    if shots < 1:
        raise ValueError("shots deve essere almeno 1")

    circuit = load_circuit(file)

    if backend_name == "qiskit-aer":
        from quantum_sdk.providers.aer import AerBackend

        backend = AerBackend()

    elif backend_name.startswith("ibm:"):
        ibm_backend_name = backend_name.partition(":")[2].strip()

        if not ibm_backend_name:
            raise ValueError(
                "Nome backend IBM mancante. "
                "Usare --backend ibm:<backend_name>"
            )

        token = os.environ.get("IBM_QUANTUM_TOKEN")
        instance = os.environ.get("IBM_QUANTUM_INSTANCE")
        channel = os.environ.get(
            "IBM_QUANTUM_CHANNEL",
            "ibm_quantum_platform",
        )

        if not token:
            raise ValueError(
                "Credenziali IBM mancanti. "
                "Impostare la variabile IBM_QUANTUM_TOKEN."
            )

        from quantum_sdk.providers.ibm import IBMBackend

        backend = IBMBackend(
            backend_name=ibm_backend_name,
            token=token,
            instance=instance,
            channel=channel,
        )

    else:
        raise ValueError(
            f"Backend non supportato dalla CLI: {backend_name}. "
            "Backend disponibili: qiskit-aer, ibm:<backend_name>"
        )

    result = backend.run(circuit, shots=shots)
    print(execution_result_to_json(result))

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "info":
            return command_info()

        if args.command == "backends":
            return command_backends()

        if args.command == "circuit":
            return command_bell(args.output)

        if args.command == "validate":
            return command_validate(args.file)

        if args.command == "run":
            return command_run(
                args.file,
                args.backend,
                args.shots,
            )

        parser.error("Comando non riconosciuto")

    except Exception as exc:  # noqa: BLE001
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
