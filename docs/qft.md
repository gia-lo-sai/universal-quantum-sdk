# Trasformata di Fourier quantistica (QFT)

## API pubblica

```python
from quantum_sdk.transforms import build_qft

qft = build_qft(4)
qft_inverse = build_qft(4, inverse=True)
```

La funzione restituisce un `CircuitSpec` provider-independent,
senza misurazioni.

Parametri:

| Parametro | Tipo | Default | Descrizione |
|---|---|---|---|
| `num_qubits` | int | obbligatorio | Numero di qubit, da 1 a 32 |
| `inverse` | bool | False | Costruisce la QFT inversa |
| `swaps` | bool | True | Include gli SWAP finali |

## Definizione matematica

Per n qubit:

\[
N = 2^n
\]

La trasformata diretta è:

\[
QFT_N |x\rangle =
\frac{1}{\sqrt{N}}
\sum_{y=0}^{N-1}
e^{2\pi ixy/N}|y\rangle
\]

La trasformazione inversa è:

\[
QFT_N^\dagger |x\rangle =
\frac{1}{\sqrt{N}}
\sum_{y=0}^{N-1}
e^{-2\pi ixy/N}|y\rangle
\]

Vale la proprietà:

\[
QFT_N^\dagger QFT_N = I
\]

## Convenzione degli indici

La QFT segue la convenzione MSB-first dello SDK:
- `q0` rappresenta il bit più significativo;
- `q[n-1]` rappresenta il bit meno significativo;
- `swaps=True` include gli SWAP finali necessari a ripristinare
  l'ordine standard dei qubit;
- `swaps=False` omette il riordino finale.

La convenzione vale per gli indici logici di `CircuitSpec`.
I provider traducono gli indici quantistici nella numerazione
della piattaforma di esecuzione.

Gli indici classici delle misurazioni restano espliciti:
la conversione dei qubit non modifica `classical_bit`.

La serializzazione JSON conserva gli indici logici originali.

## Decomposizione

Una fase controllata di angolo theta viene decomposta con:

1. RZ sul controllo con theta/2.
2. RZ sul target con theta/2.
3. CX dal controllo al target.
4. RZ sul target con -theta/2.
5. CX dal controllo al target.

La decomposizione è equivalente a meno di una fase globale.

La QFT inversa inverte l'ordine dei gate e il segno degli angoli RZ.
H, CX e SWAP sono auto-inversi.

## Complessità

Con `swaps=True`, il conteggio dei gate è:

\[
G(n) =
n + 5\frac{n(n-1)}{2} +
\left\lfloor\frac{n}{2}\right\rfloor
\]

La costruzione del circuito è O(n²).

La simulazione statevector è un'operazione distinta e richiede
O(2^n) ampiezze complesse per uno stato generico.

## Benchmark

```bash
python benchmarks/benchmark_qft.py
python benchmarks/benchmark_qft.py --max-qubits 16 --repeats 10
```

Il benchmark misura solo la costruzione del `CircuitSpec`, non
esegue simulazioni statevector. I tempi dipendono dall'hardware.

## Stabilità API

L'import pubblico è:

```python
from quantum_sdk.transforms import build_qft
```

Non sono richiesti provider o dipendenze esterne.
