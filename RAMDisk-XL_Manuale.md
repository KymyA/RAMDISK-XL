# RAMDisk-XL per Commodore 64 — Manuale operativo

**Versione:** 1.1
**Autore del programma:** KYMYA
**Licenza:** CC BY-NC 4.0

---

## Novità della versione 1.1

- **Versione su cartuccia** (`RAMDisk-XL.crt`): si avvia da sola all’accensione e la ramdisk sopravvive al RESET.
- **I parametri sono espressioni BASIC**: variabili, calcoli e stringhe sono accettati ovunque. I nomi conservano gli spazi. I numeri decimali si separano ora con virgole e i nomi senza virgolette non sono più ammessi (vedi §4).
- **`@G`**: un’area utente di 384 byte per piccole routine in linguaggio macchina.
- **`@F`** utilizzabile anche da programma BASIC.
- **Formattazione automatica** al primo avvio e file facoltativo **`AUTOBOOT.ASM`** eseguito all’avvio.
- **Il banner** all’avvio indica i byte BASIC liberi reali.
- **Correzioni:** `?SYNTAX ERROR` dopo `OK`; nomi con spazi; salvataggio e caricamento dei programmi BASIC; schermate con memoria colore; caricamento per nome con `@L`; controlli di intervallo di `@A`; lettura del file di backup con `@I`; protezione dal tasto RESTORE durante le copie.

---

## 1. Che cos’è

RAMDisk-XL è un’utility in linguaggio macchina per il Commodore 64 che trasforma la RAM «nascosta» sotto le ROM in un piccolo disco virtuale. Permette di salvare e richiamare in pochi istanti:

- programmi **BASIC**;
- **schermate** complete (caratteri e colore);
- **zone di memoria** qualsiasi;
- **programmi in assembly**, con relativo punto di ingresso.

I comandi si danno dal prompt del BASIC, preceduti dal carattere `@` (una «wedge»): per esempio `@P "SCHERMO1"`.

Il programma risiede in `$C000-$CFFF`. I dati stanno nella RAM che si trova sotto la ROM del BASIC, sotto l’area I/O e sotto la ROM del KERNAL, quindi **non sottraggono nulla ai 38911 byte del BASIC**.

## 2. Caratteristiche tecniche

| Voce | Valore |
|---|---|
| Capacità | 79 blocchi da 256 byte (20.224 byte) |
| Voci in directory | 10 (indici da 0 a 9) |
| Lunghezza nome | fino a 15 caratteri |
| Blocchi 0-31 | RAM `$A000-$BFFF` (sotto la ROM del BASIC) |
| Blocchi 32-78 | RAM `$D000-$FEFF` (sotto I/O e KERNAL) |
| Non utilizzata | pagina `$FF00-$FFFF` (contiene i vettori hardware) |
| Programma residente | `$C000-$CE7F` (tabelle comprese) |
| Area utente (`@G`) | `$CE80-$CFFF` (384 byte) |
| Dispositivo disco | 8 (fisso nel codice) |

I file non devono essere contigui: ogni file occupa una catena di blocchi, descritta in una seconda tabella (BAM secondaria). Un file usa `ceil(lunghezza / 256)` blocchi.

> **Perché 79 blocchi e non 80.** La zona `$D000-$FFFF` conterrebbe 48 pagine, ma l’ultima (`$FF00-$FFFF`) resta libera perché ospita i vettori hardware. Durante le copie ROM e I/O sono esclusi e il tasto RESTORE (NMI), che `SEI` non può mascherare, leggerebbe il suo vettore dalla RAM. All’avvio il programma vi scrive un vettore che punta a un `RTI`: un RESTORE premuto in quel momento viene ignorato invece di bloccare il computer.

## 3. Avvio

1. Carica il programma: `LOAD "RAMDISK-XL",8,1`
2. Avvialo: `SYS 49152`

All’avvio il programma:

- stampa il banner;
- installa il comando `@`;
- **cancella il programma BASIC presente in memoria** (equivale a un `NEW`);
- se la ramdisk non è mai stata inizializzata (BAM tutta a zero), la **formatta da solo**;
- se nella directory esiste un file chiamato `AUTOBOOT.ASM` (da creare con `@A`, in modo che sia di tipo ASM), lo **carica ed esegue subito** (vedi §8).

Un secondo `SYS 49152` su una ramdisk già in uso **non** cancella i file.

### Avvio da cartuccia

Il file `RAMDisk-XL.crt` è una cartuccia normale da 8 KB (a `$8000`). Per provarla in VICE: `x64sc -cartcrt RAMDisk-XL.crt`.

All’accensione la cartuccia inizializza la macchina come farebbe il KERNAL, copia il programma in `$C000`, lo avvia e passa al BASIC: **non serve `SYS 49152`**.

- **Memoria BASIC ridotta.** La ROM della cartuccia occupa `$8000-$9FFF` e il BASIC non può usare quella zona: restano circa 30 KB invece di 38. Il banner mostra il valore reale.
- **RESTORE da solo** non fa nulla. **STOP+RESTORE** esegue il warm start del BASIC: il programma BASIC resta in memoria e il comando `@` continua a funzionare.
- **RESET** (senza spegnere): la ramdisk **sopravvive**, perché il programma è già in RAM e non viene ricopiato. Spegnendo la macchina i dati vanno persi e alla riaccensione la ramdisk viene formattata.
- `AUTOBOOT.ASM` funziona anche da cartuccia (vedi §8.4).

## 4. Sintassi generale

Notazione usata nel manuale: `<…>` parametro obbligatorio, `[…]` parametro facoltativo.

### 4.1 Numeri

Ogni parametro numerico può essere:

- una **espressione numerica del BASIC**: una costante decimale (`1024`), una variabile (`A`), un calcolo (`A+255`, `PEEK(43)+256*PEEK(44)`);
- un numero **esadecimale**, preceduto da `$` e con **sempre 4 cifre**: `$0400`. Scritto `$400` produce `?SYNTAX ERROR`.

I valori ammessi vanno da 0 a 65535 (oltre: `?ILLEGAL QUANTITY ERROR`). I due formati si possono mescolare: `@U $0400,1279,"DATI"`.

> **Separa i numeri decimali con le virgole.** Il BASIC ignora gli spazi dentro i numeri: `@U 1024 1279` verrebbe letto come il numero 10241279. Dopo un valore esadecimale bastano anche gli spazi: `@U $0400 $04FF "DATI"`.
>
> Attenzione: `0400` senza `$` è il numero decimale 400, non l’esadecimale `$0400`.

I comandi `@E` e `@X` leggono il loro numero con la routine di valutazione del BASIC: accettano quindi variabili e calcoli, con risultato da 0 a 255.

### 4.2 Nomi

Un nome è una **espressione stringa del BASIC**: una costante tra virgolette (`"MIO FILE"`), una variabile (`N$`), una concatenazione (`N$+"1"`), una funzione (`LEFT$(N$,5)`)…

- Il nome ha al massimo 15 caratteri (gli altri vengono ignorati). Spazi e simboli sono conservati.
- Se il nome è facoltativo e lo ometti, si usa quello predefinito del comando.
- **Un nome senza virgolette non è più ammesso**: `@P NOME` viene letto come la variabile numerica `NOME` e dà `?TYPE MISMATCH ERROR`.

```
N$="GIOCO 1":@S N$
@P "PAGINA TEST"
```

### 4.3 Indici

L’indice è il numero a sinistra nell’elenco di `@D`. In `@L` e `@R` il parametro «indice o nome» può essere un’espressione numerica (indice, 0-9) oppure una stringa (nome): il tipo viene riconosciuto automaticamente.

```
@L 2          ← per indice
I=2:@L I      ← per indice, da variabile
@L "GIOCO"    ← per nome
@L N$         ← per nome, da variabile
```

I comandi sono normali istruzioni: possono essere seguiti da altre istruzioni dopo i due punti, per esempio `@P "X":PRINT "FATTO"`.

### 4.4 Modo diretto e da programma

Quasi tutti i comandi funzionano **solo in modo diretto** (digitati dal prompt). Usati dentro a un programma BASIC danno `?ILLEGAL DIRECT ERROR`. Fanno eccezione:

| Utilizzabili anche da programma | `@D`, `@F`, `@G`, `@L`, `@P` |
|---|---|

Il messaggio di conferma `OK` viene stampato **solo in modo diretto**.

## 5. Riferimento dei comandi

| Comando | Funzione |
|---|---|
| `@F` | Formatta la ramdisk |
| `@D` | Elenco dei file (directory) |
| `@P [nome]` | Salva la schermata |
| `@S [nome]` | Salva il programma BASIC |
| `@U inizio,fine[,nome]` | Salva una zona di memoria |
| `@A inizio,fine,entry[,nome]` | Salva un programma assembly |
| `@L [indice \| nome]` | Carica un file |
| `@R indirizzo[,indice \| nome]` | Carica un file in un altro indirizzo |
| `@E indice` | Cancella un file |
| `@G [parametri]` | Salta all’area utente |
| `@X n` | Salva un’immagine avviabile su disco |
| `@B` | Backup completo su disco |
| `@I` | Ripristino completo da disco |

### `@F` — Formatta

Azzera BAM e directory: **tutti i file vengono persi**. Utilizzabile anche da programma BASIC (in quel caso non stampa `OK`).

### `@D` — Directory

Mostra una riga per ogni file:

```
# FILENAME           TY  START  END  BLK
00 "SCHERMO1       " SCR 0400   ---- 08
01 "PROGRAMMA      " BAS 0801   080D 01
(70/79) BLOCKS FREE.
```

- `TY` è il tipo (§6); `START` e `END` sono in **esadecimale**.
- Per i file SCR la fine non ha senso (schermo e colore sono in zone diverse) e compare `----`.
- `BLK` è il numero di blocchi usati (esadecimale).
- L’ultima riga (blocchi liberi/totali) compare solo in modo diretto.

### `@P [nome]` — Salva schermata

Salva la mappa caratteri (1000 byte) **e** la memoria colore (1000 byte) in 8 blocchi. Nome predefinito: `SCREEN`. L’inizio della mappa caratteri viene letto dal registro `$D018`, quindi funziona anche con lo schermo spostato (limitatamente al banco VIC 0).

### `@S [nome]` — Salva programma BASIC

Salva il testo del programma, dall’inizio fino al puntatore delle variabili. **Le variabili non vengono salvate.** Nome predefinito: `PROGRAM`. Con nessun programma in memoria si ottiene `?OUT OF MEMORY ERROR`.

### `@U inizio,fine[,nome]` — Salva memoria

Salva i byte da `inizio` a `fine - 1` (l’indirizzo `fine` non è incluso). Nome predefinito: `BLOCK`. Se `fine` è minore di `inizio`: `?ILLEGAL QUANTITY ERROR`.

### `@A inizio,fine,entry[,nome]` — Salva programma assembly

Come `@U`, ma memorizza anche il **punto di ingresso** `entry`, che deve stare tra `inizio` e `fine`. `fine` deve essere maggiore di `inizio`. Nome predefinito: `ASM`. Errori di intervallo: `?ILLEGAL QUANTITY ERROR`.

### `@L [indice | nome]` — Carica

Riporta il file **nella posizione originale**. Senza parametri carica la voce 0. Il comportamento dipende dal tipo:

- **BAS** — ricopia il programma e riposiziona i puntatori del BASIC; poi si usa `RUN`. Le variabili vengono azzerate.
- **SCR** — ripristina caratteri e colore.
- **BYT** — ricopia i byte dove erano.
- **ASM** — ricopia il programma e **lo esegue subito** saltando al punto di ingresso.

Nome inesistente: `?FILE NOT FOUND ERROR`.

### `@R indirizzo[,indice | nome]` — Carica altrove

Carica un file **BYT** o **SCR** a un indirizzo diverso da quello originale, quindi «sposta» i dati. Per i file SCR carica **solo la mappa caratteri** (1000 byte), non il colore. Con file BAS o ASM: `?SYNTAX ERROR`. Solo modo diretto.

```
@R $2000 "SCHERMO1"
```

### `@E indice` — Cancella

Cancella la voce e libera i suoi blocchi. Indice maggiore di 9: `?ILLEGAL QUANTITY ERROR`; voce già vuota: `?FILE NOT FOUND ERROR`.

### `@G [parametri]` — Area utente

`@G` salta all’indirizzo `$CE80`, dove l’utente può mettere un proprio piccolo programma in linguaggio macchina (fino a 384 byte, `$CE80-$CFFF`) e richiamarlo comodamente dal BASIC. Di serie c’è soltanto un `RTS`, quindi `@G` non fa nulla finché non ci si carica qualcosa. Funziona sia in modo diretto sia da programma. (La lettera `X` è già usata dal comando delle immagini.)

**Come viene chiamata la tua routine**

- All’ingresso l’**accumulatore contiene il primo carattere dopo `@G`** (gli spazi sono già saltati) e il puntatore del testo BASIC (`$7A/$7B`) punta a quel carattere.
- Se serve leggere altro, la routine può chiamare `CHRGET` (`JSR $0073`) o le routine del BASIC e del KERNAL.
- Si ritorna con `RTS`. Quello che resta della riga viene saltato automaticamente, quindi non serve consumare tutti i parametri.
- Non lasciare byte in più sullo stack.
- La zero page `$FB-$FE` può essere usata liberamente: il programma la usa solo durante i propri comandi.

**Esempio:** `@G n` somma la cifra `n` ai primi 256 caratteri dello schermo.

```
        SEC
        SBC  #$30         ; da carattere a valore: '3' -> 3
        STA  $FB
        LDX  #0
LOOP    LDA  $0400,X
        CLC
        ADC  $FB
        STA  $0400,X
        INX
        BNE  LOOP
        RTS
```

Lo si carica dal BASIC con le istruzioni `POKE` (52864 = `$CE80`) e poi lo si richiama:

```
10 FOR I=0 TO 19:READ B:POKE 52864+I,B:NEXT
20 DATA 56,233,48,133,251,162,0,189,0,4,24,101,251,157,0,4,232,208,244,96
RUN
@G 3
```

**Cose da sapere**

- L’indirizzo `$CE80` è **fisso**: non cambia tra una versione e l’altra, quindi le tue routine restano valide.
- Il programma caricato da disco contiene nell’area utente solo il `RTS`; il resto è RAM non inizializzata.
- L’area viene salvata e ripristinata dalle immagini create con `@X`, quindi le routine ci sopravvivono (`@F` non la tocca).
- Per riavviare con le tue routine già pronte, salva un’immagine dopo averle caricate.

### `@X n` — Immagine avviabile

Salva la memoria da `$A000` a `$CFFF` (comprendente il programma stesso, le tabelle e i blocchi 0-31) sul disco, nel file `IMAGEn.RDXL` (`n` da 0 a 9; valori maggiori danno `?OVERFLOW ERROR`). Si ripristina con:

```
LOAD "IMAGE0.RDXL",8,1
SYS 49152
```

> **Attenzione:** l’immagine **non contiene i blocchi 32-78** (RAM `$D000-$FEFF`). Dopo il ripristino la directory elencherebbe anche file i cui dati non sono stati salvati. Per salvare tutto usa `@B`.

> **Da verificare:** se `IMAGEn.RDXL` esiste già, il drive rifiuta la scrittura (errore DOS 63). Cancella prima il vecchio file o usa un altro indice.

### `@B` e `@I` — Backup e ripristino completi

`@B` scrive su disco, nel file sequenziale `RAMDISK.IMG`, **tutto** lo stato: BAM, tabella delle catene, directory e tutti i 79 blocchi (un eventuale file con lo stesso nome viene sostituito). `@I` rilegge quel file (deve essere stato creato da `@B`) e ripristina lo stato. Errori del disco: `?LOAD ERROR`. L’operazione è lunga su un 1541 reale, perché i dati passano un byte alla volta.

## 6. Tipi di file

| Sigla | Tipo | Creato da | Contenuto |
|---|---|---|---|
| `BAS` | Programma BASIC | `@S` | Testo del programma |
| `SCR` | Schermata | `@P` | Caratteri + colore (2000 byte, 8 blocchi) |
| `ASM` | Assembly | `@A` | Codice + punto di ingresso |
| `BYT` | Memoria | `@U` | Zona di memoria |

## 7. Messaggi di errore

Il programma riusa i messaggi standard del BASIC; l’unico testo proprio è `FILE EXISTS`.

| Messaggio | Quando compare |
|---|---|
| `?TYPE MISMATCH ERROR` | Un numero dove serve un nome, o viceversa (`@P 5`, `@P NOME`) |
| `?SYNTAX ERROR` | Parametri errati; numero esadecimale non a 4 cifre; `@R` su un file BAS/ASM; comando `@` sconosciuto |
| `?ILLEGAL QUANTITY ERROR` | Intervallo non valido (`fine` ≤ `inizio`, `entry` fuori dall’intervallo); indice maggiore di 9 |
| `?OUT OF MEMORY ERROR` | Nessuna voce di directory libera o blocchi insufficienti; `@S` senza programma |
| `FILE EXISTS` | Esiste già un file con lo stesso nome |
| `?FILE NOT FOUND ERROR` | Nome inesistente in `@L`/`@R`; voce vuota in `@E` |
| `?ILLEGAL DIRECT ERROR` | Comando solo-diretto usato dentro un programma |
| `?LOAD ERROR` | Problema di disco in `@X`, `@B`, `@I` |
| `?OVERFLOW ERROR` | Indice di `@X` maggiore di 9 |

## 8. Esempi

### 8.1 Prima sessione

```
SYS 49152
@P "TITOLO"          ← salva la schermata attuale
@S "GIOCO"           ← salva il programma BASIC in memoria
@D                   ← elenco
NEW
@L "GIOCO"           ← lo ricarica
RUN
```

### 8.2 Salvare e spostare una zona di memoria

```
@U $0400 $0500 "MAPPA"      ← salva $0400-$04FF
@R $2000 "MAPPA"            ← la ricarica a partire da $2000
```

### 8.3 Programma assembly

```
@A $9000 $9100 $9000 "ROUTINE"
@L "ROUTINE"                ← lo ricarica e lo esegue
```

### 8.4 Disco di avvio automatico

1. Formatta con `@F` e salva i programmi che ti servono.
2. Salva il programma da avviare come ASM con il nome esatto `AUTOBOOT.ASM`:
   `@A $9000 $9100 $9000 "AUTOBOOT.ASM"`
3. Crea l’immagine: `@X 0`
4. Alla prossima accensione: `LOAD "IMAGE0.RDXL",8,1` e `SYS 49152`. Il programma `AUTOBOOT.ASM` parte da solo.

> **Consiglio:** i blocchi si assegnano dal numero più basso, quindi i primi ~8 KB di file finiscono nei blocchi 0-31, che l’immagine contiene. Salva `AUTOBOOT.ASM` e i suoi dati **per primi** dopo un `@F`.

### 8.5 Uso da programma BASIC

```
10 @P "SCHERMO"
20 @L "SCHERMO"
```

### 8.6 Variabili e calcoli

```
A=1024:B=A+999:N$="SCHERMO"
@U A,B,N$              ← salva la memoria 1024-2022 con il nome SCHERMO
I=0:@L I               ← carica la voce 0
FOR I=0 TO 3:@L I:NEXT ← carica le prime quattro voci
```

## 9. Limiti noti e avvertenze

- **Cartuccia (CRT):** verificata finora solo in emulazione con le ROM originali del C64; da provare su VICE e su hardware reale.
- **Variabili ed espressioni:** sono ammesse in tutti i parametri e vengono valutate dal BASIC (vedi §4). Un nome scritto senza virgolette viene letto come variabile e, se la variabile non esiste, viene creata con valore 0 prima del `?TYPE MISMATCH ERROR`.
- **Banco VIC:** per le schermate si assume il banco VIC 0 (`$0000-$3FFF`).
- **Uso della RAM sotto le ROM:** programmi che escludono la ROM del BASIC o del KERNAL e usano quelle aree sovrascrivono i dati della ramdisk.
- **Tasto RESTORE:** durante le copie il KERNAL è temporaneamente escluso; il programma imposta un vettore NMI di sicurezza (vedi §2), quindi un RESTORE premuto in quel momento viene ignorato. Verificato solo in emulazione.
- **`@L` su una voce vuota** non segnala errore e non fa nulla.
- **`@L` di un file ASM** lo esegue sempre: carica solo ciò di cui ti fidi.
- **Spazio:** codice e tabelle terminano a `$CE76`; l’area utente (`@G`) parte da `$CE80`, indirizzo fisso. Restano circa 10 byte di margine per modifiche al sorgente (se il codice li supera, l’assemblatore segnala errore).

## 10. Per sviluppatori

### 10.1 Compilazione

Il sorgente è per l’assemblatore **ACME**. Il programma si assembla con indirizzo di partenza `$C000`; per ottenere un `.prg` caricabile con `LOAD "...",8,1` serve l’intestazione con l’indirizzo:

```
acme -f cbm -o RAMDisk-XL.prg RAMDisk-XL.asm
```

Per costruire la cartuccia (file `.crt` da 8 KB) serve anche lo stub `RAMDisk-XL_cart_stub.asm`, nella stessa cartella dello script:

```
python3 make_cart.py RAMDisk-XL.asm RAMDisk-XL.crt
```

### 10.2 Formato di una voce di directory (24 byte)

| Offset | Contenuto |
|---|---|
| 0 | Tipo: 0 = libera, 1 = BAS, 2 = SCR, 3 = ASM, 4 = BYT |
| 1-15 | Nome (terminato da 0 se più corto) |
| 16-17 | Indirizzo di inizio |
| 18-19 | Indirizzo di fine |
| 20 | Primo blocco |
| 21-22 | Punto di ingresso (ASM) |
| 23 | Numero di blocchi |

### 10.3 BAM e catene

- **BAM:** 79 byte, uno per blocco. `$FF` = libero; altrimenti l’indice della voce di directory proprietaria.
- **BAM secondaria:** 79 byte; per ogni blocco indica il blocco successivo del file, `$FF` = ultimo.
- **Indirizzo fisico:** blocchi 0-31 → `$A000 + n × 256`; blocchi 32-78 → `$D000 + (n − 32) × 256`.

### 10.4 Note sull’integrazione con il BASIC

Il comando `@` si aggancia al vettore `$0308`. Dopo ogni comando il puntatore del testo viene portato a fine istruzione (`$00` o `:`), perché l’interprete lo controlla e altrimenti segnalerebbe `?SYNTAX ERROR`. La memoria colore (`$D800`), a differenza del resto, si legge e si scrive solo con l’I/O attivo, per questo la copia della schermata avviene a mezzi blocchi con cambio di configurazione della memoria.

---

_Documento redatto sulla base del sorgente e dei collaudi svolti durante lo sviluppo._

