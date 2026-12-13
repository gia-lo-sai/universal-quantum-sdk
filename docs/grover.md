# Algoritmo di Grover

## 1. Introduzione

Universal Quantum SDK implementa l'algoritmo di ricerca quantistica
di Grover in modo autonomo e indipendente dai provider.

L'algoritmo amplifica la probabilità di misurazione di uno o più
stati marcati all'interno di uno spazio di ricerca non strutturato.

Indicando con:

- \(n\) il numero di qubit di ricerca;
- \(N = 2^n\) il numero totale di stati;
- \(M\) il numero di stati marcati;

la complessità ideale della ricerca è dell'ordine di:

\[
O\left(\sqrt{\frac{N}{M}}\right)
\]

## 2. API pubblica

L'algoritmo è disponibile attraverso il package pubblico:

```python
from quantum_sdk.algorithms import Grover
```

Costruttore:

```python
Grover(
    num_qubits: int,
    target_states: str | Iterable[str],
    iterations: int | None = None,
)
```

Parametri:

- `num_qubits`: numero di qubit dedicati alla ricerca.
- `target_states`: stringa binaria oppure iterabile di stringhe
  binarie che identifica gli stati marcati.
- `iterations`: numero di iterazioni personalizzato. Se `None`,
  viene calcolato automaticamente.

Ogni stato deve avere esattamente `num_qubits` bit.
Gli stati duplicati, vuoti o non binari vengono rifiutati.

## 3. Esempio: ricerca di uno stato

```python
from quantum_sdk.algorithms import Grover

grover = Grover(
    num_qubits=4,
    target_states="1011",
)

print("Iterazioni ottimali:", grover.optimal_iterations())

circuit = grover.build()

print("Qubit totali:", circuit.num_qubits)
print("Numero di gate:", len(circuit.gates))
```

L'esempio cerca lo stato `1011` in uno spazio di 16 stati.

## 4. Ricerca di più stati

 possibile indicare più stati marcati:

```python
from quantum_sdk.algorithms import Grover

grover = Grover(
    num_qubits=4,
    target_states=["0011", "1011"],
)

circuit = grover.build()
```

Il calcolo automatico delle iterazioni tiene conto del numero
complessivo di stati marcati.

## 5. Calcolo delle iterazioni

Il metodo:

```python
iterations = grover.optimal_iterations()
```

calcola il numero di iterazioni teoricamente ottimale secondo
la formula:

\[
k \approx
\frac{\pi}{4\arcsin\left(\sqrt{M/N}\right)}-\frac{1}{2}
\]

L'implementazione arrotonda il risultato all'intero più vicino
e impedisce valori negativi.

Se tutti gli stati sono marcati, restituisce zero.

È possibile specificare direttamente il numero di iterazioni
attraverso il parametro `iterations` del costruttore.

## 6. Architettura del circuito

Il metodo `build()` costruisce il circuito quantistico completo.

La costruzione comprende:

1. Preparazione della sovrapposizione uniforme.
2. Applicazione ripetuta dell'oracolo.
3. Applicazione ripetuta del diffusore.
4. Misurazione dei qubit di ricerca.

### 6.1 Preparazione iniziale

Viene applicata una porta Hadamard a ciascun qubit di ricerca,
ottenendo una sovrapposizione uniforme degli stati computazionali.

### 6.2 Oracolo

`build_oracle()` costruisce l'oracolo di fase.

Per ogni stato marcato:

1. Applica X ai qubit corrispondenti ai bit zero.
2. Applica una trasformazione multi-controlled Z.
3. Ripristina i qubit modificati mediante le porte X inverse.

Lo stato marcato acquisisce una fase relativa pari a -1.

### 6.3 Diffusore

`build_diffuser()` costruisce l'operatore di diffusione.

La trasformazione applica:

1. Hadamard ai qubit di ricerca.
2. X ai qubit di ricerca.
3. Una trasformazione multi-controlled Z.
4. X inverse.
5. Hadamard inverse.

L'oracolo e il diffusore vengono ripetuti per il numero
di iterazioni selezionato.

## 7. Decomposizione dei controlli multipli

L'implementazione realizza la trasformazione MCX utilizzando
le porte disponibili nel core dello SDK:

- zero controlli: X;
- un controllo: CX;
- due controlli: CCX;
- più di due controlli: catena di porte CCX con ancille.

Le ancille temporanee vengono ripristinate al termine
della decomposizione.

Il numero di ancille utilizzate è:

\[
A = \max(0,n-3)
\]

Il numero complessivo di qubit è:

\[
Q = n + A
\]

Poiché `CircuitSpec` impone un limite complessivo di 32 qubit,
l'implementazione supporta al massimo 17 qubit di ricerca.

## 8. Ordinamento dei bit e misurazioni

Lo SDK utilizza la convenzione MSB-first:

- `q0` rappresenta il bit più significativo;
- `q0` viene misurato nel bit classico `n-1`;
- `q(n-1)` viene misurato nel bit classico `0`.

Le misurazioni riguardano esclusivamente i qubit di ricerca.
Le ancille temporanee non vengono misurate.

Questa scelta mantiene coerenti i risultati con la convenzione
degli indici logici dello SDK.

## 9. Esecuzione con Qiskit Aer

Grover non dipende direttamente da Aer o da IBM Quantum.
L'esecuzione utilizza l'interfaccia astratta `Backend`.

Esempio:

```python
from quantum_sdk.algorithms import Grover
from quantum_sdk.providers.aer.backend import AerBackend

grover = Grover(
    num_qubits=4,
    target_states="1011",
)

backend = AerBackend()
result = grover.run(backend, shots=4096)

print(result.counts)
```

Per installare il provider Aer:

```bash
python -m pip install -e ".[aer]"
```

Qualsiasi backend compatibile con l'interfaccia `Backend`
può essere utilizzato tramite il metodo `run()`.

## 10. Metodi disponibili

| Metodo | Descrizione |
|---|---|
| `optimal_iterations()` | Calcola le iterazioni ottimali |
| `build_oracle()` | Costruisce l'oracolo di fase |
| `build_diffuser()` | Costruisce il diffusore |
| `build()` | Costruisce il circuito completo |
| `run(backend, shots=1024)` | Esegue il circuito sul backend |

## 11. Limitazioni

- Il numero di qubit di ricerca deve essere compreso tra 1 e 17.
- Gli stati marcati devono essere stringhe binarie della lunghezza
  prevista.
- La decomposizione multi-controllo utilizza ancille temporanee.
- Il risultato della ricerca è probabilistico.
- La probabilità di successo dipende dal numero di iterazioni,
  dagli stati marcati e dagli shot.
- Le prestazioni effettive dipendono dal backend utilizzato.
