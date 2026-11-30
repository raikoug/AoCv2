# Advent of Code – Multi-language Playground (AoCv2)

Un repository per risolvere [Advent of Code](https://adventofcode.com/) in Python,
Rust e Nim. Ogni giorno ha una soluzione per linguaggio e una sola copia locale
dei dati, condivisa da tutte le soluzioni.

## Da un clone fresco

1. Apri **questa root** in VS Code. Per Python installa l'estensione Microsoft
   Python. Per i pulsanti `Run` di Rust installa rust-analyzer.
2. Crea l'ambiente Python dalla root. VS Code rileva `.venv` quando esiste.
   Selezionalo con **Python: Select Interpreter** se hai già scelto un altro interprete.

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

   Su Windows usa `py -m venv .venv` e, da PowerShell, `.\.venv\Scripts\Activate.ps1`.
3. Per Rust serve Cargo nel `PATH` di VS Code. Per Nim servono `nim` e un
   compilatore C compatibile.
4. Per il primo download apri gli strumenti sviluppatore del browser dopo il login
   su Advent of Code. Copia il valore del cookie `session` e rendilo disponibile
   come variabile d'ambiente `AOC_SESSION` nel terminale da cui lanci il downloader.
   Su Bash puoi inserirlo senza mostrarlo nel terminale o nella cronologia.

   ```bash
   read -rs -p 'AoC session: ' AOC_SESSION
   export AOC_SESSION
   ```

Un clone parte senza `data/`. Questa cartella contiene input personali e testo
dei problemi, da tenere in locale secondo le [indicazioni di Advent of Code](https://adventofcode.com/about).
Git ignora anche `.env`, `.venv/`, cache Python, build Rust e binari Nim. Le
utility leggono il cookie dall'ambiente del processo.

## Preparare la giornata

Per una soluzione esistente, scarica i dati del giorno.

```bash
python tools/get_day.py -y 2025 -d 1
```

Se premi **Run** in Python o Rust e manca `input_1.txt`, il lettore usa
`tools/get_day.py --input-only` e poi rilegge l'input. Python usa l'interprete
della soluzione. Rust cerca prima il Python di `.venv` e usa il Python nel
`PATH` come alternativa. Per il download automatico `AOC_SESSION` deve essere
disponibile al processo lanciato da VS Code.
Se l'hai esportata solo in un terminale, puoi usare il comando manuale da quel
terminale. Quel comando scarica anche il testo del problema.

Per una soluzione nuova, scegli un generatore. Ognuno riusa la stessa cache e
crea lo scheletro nella cartella del linguaggio. Il generatore Rust crea anche
il crate annuale se serve. Un file di soluzione già presente viene protetto
dalla sovrascrittura.

```bash
python tools/new_python.py -y 2026 -d 1
python tools/new_rust.py   -y 2026 -d 1
python tools/new_nim.py    -y 2026 -d 1
```

Di default si usa la data locale di dicembre. Per scegliere una giornata passa
entrambi `-y` e `-d`. Il download è su richiesta. Con entrambi i file già in cache,
le utility funzionano anche senza cookie e senza connessione. Per identificare
il client nelle richieste puoi impostare `AOC_USER_AGENT` con un recapito.

Dopo aver sbloccato la seconda parte, aggiorna il testo salvato con
`python tools/get_day.py -y 2025 -d 1 --refresh-instructions`. L'input già presente
viene riutilizzato. Entrambe le parti di norma leggono `input_1.txt`. Il parametro
`part` dei lettori seleziona un eventuale file alternativo creato in locale.

## Eseguire il file aperto in VS Code

| Linguaggio | File | Avvio |
| --- | --- | --- |
| Python | `python/aoc_solutions/{anno}/day_{NN}.py` | Pulsante **Run Python File** in alto a destra |
| Rust | `rust/crates/y{anno}/src/bin/day_{NN}.rs` | **Run** vicino a `fn main()` con rust-analyzer |
| Nim | `nim/aoc_solutions/{anno}/day_{NN}.nim` | Configurazione **AoC · Run active file** |

**AoC · Run active file** vale per tutti e tre i linguaggi. Con il file salvato
e attivo, selezionala in **Run and Debug** e usa il triangolo verde oppure
`Ctrl+F5`. Lo stesso comando è disponibile in **Terminal → Run Task → AoC: Run
active file** o con `Ctrl+Shift+B` (`Cmd+Shift+B` su macOS). Per i breakpoint di
Python scegli **AoC · Debug Python file**.

Il task esegue Python con l'interprete selezionato, Rust con il pacchetto e
il binario del file aperto e Nim con `nim c -r`. In un terminale puoi ottenere lo
stesso avvio con `python tools/run_file.py <file>`. Un esempio manuale per
ciascun linguaggio, dalla root.

```bash
python python/aoc_solutions/2025/day_01.py
cargo run --manifest-path rust/Cargo.toml -p y2025 --bin day_01
nim c -r nim/aoc_solutions/2025/day_01.nim
```

## Leggere i dati dalla soluzione

```text
data/{anno}/day_{NN}/
├── input_1.txt
└── instructions.md
```

- **Python** usa `python/get_input.py`. Il template passa il testo alle funzioni di soluzione e rende importabile il modulo
  a partire da `__file__`. `GetInput()` ricava anno e giorno dal chiamante.
  `GI.input` è il testo completo e `GI.input_list` contiene le righe.
- **Rust** usa `aoclib::read_input(anno, giorno, 1)`. Cargo fornisce la posizione
  del crate condiviso a partire dalla quale il lettore trova la root.
- **Nim** importa `../../aoclib/aoc_input` e usa `readInput(Year, Day)`. Il
  modulo individua la root dal proprio sorgente durante la compilazione.

I tre lettori e il downloader accettano `AOC_ROOT` con il percorso assoluto
della cartella che contiene `data/`. In Python, un `root=` passato a `GetInput`
ha precedenza. Se sposti un binario compilato in un altro checkout, imposta
`AOC_ROOT` per puntare ai dati del nuovo checkout.

## Assessment del clone

- I dati del giorno hanno un solo formato condiviso e i generatori usano lo
  stesso downloader. Il flusso permette di iniziare in un linguaggio e
  aggiungerne un altro senza scaricare nuovamente.
- La configurazione VS Code riconosce il workspace Rust annidato sotto
  `rust/`. In Nim l'import relativo funziona a partire dal sorgente. In tutti
  e tre i linguaggi la ricerca dei dati parte da un percorso stabilito dal
  sorgente o dal checkout, indipendentemente dal terminale usato per il Run.
- Nel clone iniziale Git tracciava tre output diagnostici generati dalle
  soluzioni 2023/10, 2023/11 e 2024/24. Le soluzioni li scrivono ora nella
  cartella dati del rispettivo giorno. Le copie dei commit precedenti
  restano nella cronologia. Le GIF usate dalla visualizzazione di 2015/18
  sono asset del sorgente e sono tracciate.
- Le soluzioni Python storiche spesso leggono l'input all'import. Per portare
  altre giornate verso test autonomi, si può applicare lo stesso schema
  del nuovo template, che legge il file all'avvio e passa il testo alle funzioni.
