
# Universal Quantum SDK

SDK Python modulare e indipendente dai provider per costruire, validare, serializzare ed eseguire circuiti quantistici attraverso backend intercambiabili.

Il core non dipende da Hermes né da servizi quantistici esterni. Le integrazioni con simulatori e provider hardware sono opzionali.

## Funzionalità

- API per la costruzione di circuiti quantistici.
- Definizione e validazione di gate e misurazioni.
- Specifica indipendente dal provider (`CircuitSpec`).
- Architettura modulare per backend intercambiabili.
- Integrazione opzionale con Qiskit Aer.
- Provider IBM Quantum tramite Qiskit IBM Runtime.
- Serializzazione e deserializzazione JSON.
- Modello uniforme dei risultati di esecuzione.
- CLI per generazione, validazione ed esecuzione dei circuiti.
- Test automatici per core, CLI e provider.
- Trasformata di Fourier quantistica (QFT) e QFT inversa.

## Architettura

```text
src/quantum_sdk/
├── circuits/        # Circuiti, gate e misurazioni
├── backends/        # Contratti e gestione dei backend
├── engine/          # Motore di esecuzione
├── providers/
│   ├── aer/         # Integrazione Qiskit Aer
│   └── ibm/         # Integrazione IBM Quantum
├── transforms/     # Trasformazioni quantistiche (QFT)
├── serialization/   # Serializzazione JSON
├── results/         # Modelli dei risultati
└── cli/             # Interfaccia a riga di comando
```

## Requisiti

- Python 3.11 o superiore.
- Il core non richiede dipendenze runtime esterne.
- Qiskit Aer e IBM Quantum richiedono le rispettive dipendenze opzionali.

## Installazione

### Solo core

```bash
python -m pip install .
```

### Ambiente di sviluppo

```bash
python -m pip install -e ".[dev]"
```

### Con Qiskit Aer

```bash
python -m pip install -e ".[aer]"
```

### Con IBM Quantum

```bash
python -m pip install -e ".[ibm]"
```

### Con tutti i componenti

```bash
python -m pip install -e ".[dev,aer,ibm]"
```

## Utilizzo della CLI

Il comando installato è:

```bash
qiskit-sdk
```

### Informazioni sullo SDK

```bash
qiskit-sdk info
```

### Backend disponibili

```bash
qiskit-sdk backends
```

### Generazione di un circuito Bell

```bash
qiskit-sdk circuit bell -o bell.json
```

### Validazione

```bash
qiskit-sdk validate bell.json
```

### Esecuzione con Qiskit Aer

```bash
qiskit-sdk run bell.json --backend qiskit-aer --shots 1024
```

### Esecuzione con IBM Quantum

La CLI supporta il formato:

```text
ibm:<backend_name>
```

Configurare le variabili d'ambiente:

```bash
export IBM_QUANTUM_TOKEN="YOUR_IBM_TOKEN"
export IBM_QUANTUM_INSTANCE="YOUR_IBM_INSTANCE"
export IBM_QUANTUM_CHANNEL="ibm_quantum_platform"
```

`IBM_QUANTUM_INSTANCE` è opzionale. Il canale predefinito è `ibm_quantum_platform`.

Esempio di esecuzione:

```bash
qiskit-sdk run bell.json --backend ibm:ibm_fez --shots 1024
```

La disponibilità del backend e l'autorizzazione dell'account IBM dipendono dal servizio remoto.

**Sicurezza:** non inserire token o credenziali nei file sorgente, nel README o nel repository Git.

## Test

Eseguire l'intera suite:

```bash
python -m pytest tests -q
```

Test specifici della CLI:

```bash
python -m pytest tests/unit/test_cli.py -v
```

Test del provider IBM:

```bash
python -m pytest tests/providers/test_ibm.py -v
```

I test IBM utilizzano mock per simulare il servizio e il sampler. Non richiedono l'invio di circuiti a un backend hardware reale.

## Dipendenze opzionali

| Extra | Dipendenze |
|---|---|
| `aer` | Qiskit e Qiskit Aer |
| `ibm` | Qiskit IBM Runtime |
| `dev` | pytest, build e Ruff |

## Principi architetturali

- Indipendenza del core dai provider.
- Separazione tra circuiti e implementazioni hardware.
- Backend intercambiabili.
- Dipendenze opzionali.
- Formato JSON per l'interoperabilità.
- Testabilità tramite mock.

## Convenzione degli indici dei qubit

Lo SDK utilizza una convenzione MSB-first per gli indici dei qubit:
- `q0` identifica il bit più significativo;
- gli indici crescono verso il bit meno significativo;
- gli indici dei gate e delle misurazioni si riferiscono alla
  numerazione logica dello SDK;
- i provider traducono gli indici quantistici nella convenzione
  richiesta dalla piattaforma di esecuzione;
- `Measurement.classical_bit` rimane esplicito e non viene
  rimappato automaticamente.

La serializzazione JSON conserva gli indici logici dello SDK,
senza applicare trasformazioni specifiche dei provider.

## Trasformata di Fourier quantistica (QFT)

Lo SDK include una QFT autonoma, indipendente dai provider.

```python
from quantum_sdk.transforms import build_qft

qft = build_qft(4)
qft_inverse = build_qft(4, inverse=True)
```

La funzione restituisce un `CircuitSpec` senza misurazioni.
Supporta da 1 a 32 qubit, la QFT inversa e l'opzione per omettere
gli SWAP finali.

La convenzione considera il qubit 0 come bit più significativo.
Per formule, endianess, decomposizione e benchmark consultare
[docs/qft.md](docs/qft.md).

## Algoritmo di Grover

Lo SDK include un'implementazione autonoma dell'algoritmo
quantistico di ricerca di Grover, indipendente dai provider.

```python
from quantum_sdk.algorithms import Grover

grover = Grover(
    num_qubits=4,
    target_states="1011",
)

circuit = grover.build()

print("Iterazioni ottimali:", grover.optimal_iterations())
print("Qubit totali:", circuit.num_qubits)
```

### Funzionalità

- Ricerca di uno o più stati marcati.
- Calcolo automatico delle iterazioni ottimali.
- Numero di iterazioni personalizzabile.
- Costruzione dell'oracolo e del diffusore.
- Decomposizione dei controlli multipli con porte CCX.
- Utilizzo di ancille temporanee.
- Convenzione MSB-first.
- Esecuzione tramite backend compatibili con lo SDK.

### Esecuzione con Qiskit Aer

```python
from quantum_sdk.algorithms import Grover
from quantum_sdk.providers.aer.backend import AerBackend

grover = Grover(4, "1011")
result = grover.run(AerBackend(), shots=4096)

print(result.counts)
```

### Installazione

```bash
python -m pip install -e ".[aer]"
```

La decomposizione corrente supporta fino a 17 qubit di ricerca,
rispettando il limite complessivo di 32 qubit dello SDK.

Documentazione tecnica: [docs/grover.md](docs/grover.md)

## Licenza

MIT
