# Algoritmo di Deutsch–Jozsa

## 1. Introduzione

Universal Quantum SDK implementa l'algoritmo di Deutsch–Jozsa in modo autonomo e indipendente dai provider.

L'algoritmo determina se una funzione booleana promessa è:

- **Costante:** restituisce sempre 0 oppure sempre 1.
- **Bilanciata:** restituisce 0 per metà degli input e 1 per l'altra metà.

La funzione è:

\[
f:\{0,1\}^n\rightarrow\{0,1\}
\]

La promessa impone che:

\[
\sum_{x\in\{0,1\}^n}f(x)\in\{0,2^n,2^{n-1}\}
\]

## 2. API pubblica

L'algoritmo è disponibile attraverso il package pubblico:

    from quantum_sdk.algorithms import DeutschJozsa

Costruttore:

    dj = DeutschJozsa(
        num_qubits=3,
        truth_table="00001111",
    )

Parametri:

- `num_qubits`: numero di qubit di input, compreso tra 1 e 16.
- `truth_table`: stringa binaria contenente esattamente \(2^n\) valori.

La tabella è ordinata lessicograficamente, dall'input `00...0` all'input `11...1`.

La convenzione utilizzata è MSB-first: il primo bit rappresenta il qubit logico più significativo.

La validazione rifiuta lunghezze errate, caratteri non binari, funzioni che non rispettano la promessa e valori non validi.

## 3. Esempi di funzioni

Per tre qubit sono necessari otto valori nella tabella.

Funzione costante zero:

    dj = DeutschJozsa(3, "00000000")

Funzione costante uno:

    dj = DeutschJozsa(3, "11111111")

Funzione bilanciata:

    dj = DeutschJozsa(3, "00001111")

Un'altra funzione bilanciata:

    dj = DeutschJozsa(3, "01010101")

La proprietà `constant_value` restituisce:

- `0` per una funzione costante zero;
- `1` per una funzione costante uno;
- `None` per una funzione bilanciata.

## 4. Architettura del circuito

Il metodo `build()` costruisce il circuito completo.

La costruzione comprende:

1. Preparazione degli input in sovrapposizione uniforme.
2. Preparazione dell'ancilla di fase nello stato \(|-\rangle\).
3. Applicazione dell'oracolo reversibile.
4. Applicazione delle porte Hadamard finali agli input.
5. Misurazione dei soli qubit di input.

Lo stato dell'ancilla è:

\[
|-\rangle=\frac{|0\rangle-|1\rangle}{\sqrt{2}}
\]

L'oracolo implementa:

\[
U_f|x,y\rangle=|x,y\oplus f(x)\rangle
\]

Grazie alla preparazione dell'ancilla:

\[
U_f|x\rangle|-\rangle=(-1)^{f(x)}|x\rangle|-\rangle
\]

Lo stato degli input dopo le Hadamard finali è:

\[
|\psi\rangle=
\frac{1}{2^n}
\sum_{z\in\{0,1\}^n}
\sum_{x\in\{0,1\}^n}
(-1)^{f(x)+x\cdot z}|z\rangle
\]

## 5. Interpretazione quantistica

Dopo l'oracolo e le Hadamard finali, si misura il registro degli input.

- Funzione costante: il registro restituisce sempre lo stato zero.
- Funzione bilanciata: il registro restituisce uno stato diverso da zero.

In termini ideali:

\[
f\text{ costante}\Rightarrow P(0^n)=1
\]

\[
f\text{ bilanciata}\Rightarrow P(0^n)=0
\]

La funzione costante uno produce una fase globale e restituisce anch'essa lo stato zero.

Il metodo `interpret(result)` restituisce:

- `"constant"`
- `"balanced"`

La classificazione dipende dai risultati effettivamente osservati.

## 6. Costruzione dell'oracolo

Il metodo `build_oracle()` genera l'oracolo reversibile dalla tabella di verità.

- Costante zero: non sono necessarie porte.
- Costante uno: viene applicata una porta X all'ancilla target.
- Bilanciata: ogni ingresso con valore 1 viene codificato mediante porte X temporanee e una porta MCX.

La decomposizione MCX utilizza:

- X per zero controlli;
- CX per un controllo;
- CCX per due controlli;
- sequenze di CCX con ancille temporanee per più controlli.

Le ancille vengono ripristinate al termine della decomposizione.

La costruzione è indipendente dai provider.

## 7. Qubit e ancille

Il numero di ancille di lavoro è:

\[
A=\max(0,n-2)
\]

Il numero totale di qubit è:

\[
Q=n+1+\max(0,n-2)
\]

Sono utilizzati:

- \(n\) qubit di input;
- un qubit target;
- \(A\) ancille temporanee.

Con 16 qubit di input il circuito utilizza al massimo 31 qubit, rispettando il limite di 32 qubit di `CircuitSpec`.

| Input | Ancille | Totale |
|---:|---:|---:|
| 1 | 0 | 2 |
| 2 | 0 | 3 |
| 3 | 1 | 5 |
| 4 | 2 | 7 |
| 8 | 6 | 15 |
| 16 | 14 | 31 |

Le ancille non vengono misurate.

## 8. Ordinamento dei bit e misurazioni

Lo SDK utilizza la convenzione MSB-first:

- `q0` rappresenta il bit più significativo;
- `q0` viene misurato nel bit classico `n-1`;
- `q(n-1)` viene misurato nel bit classico `0`.

Soltanto i qubit di input vengono misurati.

L'ancilla di fase e le ancille di lavoro non vengono misurate.

## 9. Esecuzione con Qiskit Aer

Deutsch–Jozsa utilizza l'interfaccia astratta `Backend`.

Esempio:

    from quantum_sdk.algorithms import DeutschJozsa
    from quantum_sdk.providers.aer.backend import AerBackend

    dj = DeutschJozsa(
        num_qubits=3,
        truth_table="00001111",
    )

    backend = AerBackend()
    result = dj.run(backend, shots=2048)

    print("Conteggi:", result.counts)
    print("Classificazione:", dj.interpret(result))

Installazione del provider Aer:

    python -m pip install -e ".[aer]"

Qualsiasi backend compatibile con `Backend` può essere utilizzato tramite `run()`.

L'esecuzione restituisce un oggetto `ExecutionResult`.

## 10. Metodi e proprietà disponibili

| Membro | Descrizione |
|---|---|
| `constant_value` | Restituisce 0, 1 oppure None |
| `build_oracle()` | Costruisce l'oracolo reversibile |
| `build()` | Costruisce il circuito completo |
| `run(backend, shots=1024)` | Esegue il circuito |
| `interpret(result)` | Classifica il risultato |
| `num_qubits` | Numero di qubit di input |
| `num_ancillas` | Numero di ancille temporanee |
| `total_qubits` | Numero complessivo di qubit |
| `truth_table` | Tabella di verità |

Esempio completo:

    from quantum_sdk.algorithms import DeutschJozsa
    from quantum_sdk.providers.aer.backend import AerBackend

    algorithm = DeutschJozsa(
        num_qubits=3,
        truth_table="01010101",
    )

    circuit = algorithm.build()
    oracle = algorithm.build_oracle()

    print("Qubit input:", algorithm.num_qubits)
    print("Ancille:", algorithm.num_ancillas)
    print("Qubit totali:", algorithm.total_qubits)

    result = algorithm.run(AerBackend(), shots=2048)

    print("Conteggi:", result.counts)
    print("Risultato:", algorithm.interpret(result))

## 11. Complessità e limitazioni

Deutsch–Jozsa richiede una sola interrogazione quantistica dell'oracolo.

Una strategia classica deterministica può richiedere nel caso peggiore:

\[
2^{n-1}+1
\]

valutazioni.

Questa complessità presuppone che l'oracolo sia disponibile come operazione unitaria.

L'implementazione dello SDK costruisce l'oracolo dalla tabella di verità completa. La tabella richiede \(2^n\) valori e, nel caso bilanciato, possono essere necessarie fino a \(2^{n-1}\) operazioni MCX.

Il costo della sintesi esplicita cresce quindi esponenzialmente con il numero di input.

Il limite di 16 qubit è un limite di rappresentabilità dell'implementazione, non una garanzia di esecuzione pratica per qualsiasi tabella.

Limitazioni:

- è supportata soltanto la promessa costante/bilanciata;
- non è previsto un oracolo generico fornito dall'utente;
- l'interpretazione dipende dai risultati osservati;
- rumore e imperfezioni del backend possono influenzare la classificazione;
- la tabella esplicita non è adatta a funzioni molto grandi.

Per funzioni più grandi è preferibile una rappresentazione strutturata dell'oracolo anziché una tabella esplicita.

## 12. Test e validazione

La suite dedicata si trova in:

    tests/unit/test_deutsch_jozsa.py

I test verificano:

### Validazione

- numero di qubit minimo e massimo;
- rifiuto di valori non validi;
- lunghezza della tabella di verità;
- caratteri ammessi;
- rispetto della promessa costante/bilanciata.

### Costruzione del circuito

- funzioni costanti zero e uno;
- funzioni bilanciate;
- preparazione dell'ancilla di fase;
- mapping delle misurazioni MSB-first;
- misurazione esclusiva dei qubit di input;
- numero totale di qubit e ancille.

### Oracolo

- oracolo costante zero senza porte;
- oracolo costante uno con porta X;
- decomposizione MCX tramite X, CX e CCX;
- ripristino delle ancille.

### Interpretazione

- classificazione dei risultati costanti;
- classificazione dei risultati bilanciati;
- rifiuto di risultati non validi;
- verifica del tipo di risultato.

### Simulazione Aer

I test di integrazione verificano l'esecuzione di più funzioni tramite Qiskit Aer e controllano la classificazione prevista.

La decomposizione MCX è stata verificata esaustivamente per configurazioni da 1 a 16 controlli, senza errori.

Comando per i test dedicati:

    qiskit-env/bin/python -m pytest -q tests/unit/test_deutsch_jozsa.py

Suite completa:

    qiskit-env/bin/python -m pytest -q

Controllo statico:

    qiskit-env/bin/ruff check src tests

Controllo delle modifiche:

    git diff --check

Risultati registrati durante lo sviluppo:

    34 passed
    186 passed, 4 subtests passed
    All checks passed!

Questi risultati rappresentano l'ultima verifica eseguita durante lo sviluppo e possono variare dopo modifiche successive.
