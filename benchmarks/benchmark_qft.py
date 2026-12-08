"""Benchmark della costruzione dei circuiti QFT."""

import argparse
import statistics
import time

from quantum_sdk.transforms import build_qft


def measure(num_qubits: int, repeats: int) -> tuple[float, int]:
    """Misura il tempo mediano di costruzione in millisecondi."""
    build_qft(num_qubits)
    samples = []
    gate_count = 0

    for _ in range(repeats):
        start = time.perf_counter()
        circuit = build_qft(num_qubits)
        samples.append(time.perf_counter() - start)
        gate_count = len(circuit.gates)

    return statistics.median(samples) * 1000, gate_count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark della costruzione QFT."
    )
    parser.add_argument("--max-qubits", type=int, default=32)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()

    if not 1 <= args.max_qubits <= 32:
        parser.error("--max-qubits deve essere tra 1 e 32")
    if args.repeats < 1:
        parser.error("--repeats deve essere almeno 1")

    print("QFT - benchmark costruzione CircuitSpec")
    print(f"Ripetizioni: {args.repeats}")
    print(f"{'Qubit':>8} {'Gate':>10} {'Mediana ms':>14}")
    print("-" * 36)

    for n in range(1, args.max_qubits + 1):
        elapsed, gates = measure(n, args.repeats)
        print(f"{n:8d} {gates:10d} {elapsed:14.6f}")


if __name__ == "__main__":
    main()
