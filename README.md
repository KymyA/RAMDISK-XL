# RAMDISK-XL
for Commodore64 - RAMDISK XL (Extended)

RAM-Disk XL is a machine-language utility for the Commodore 64 that turns the "hidden" RAM underneath the ROMs into a small virtual disk. It allows you to save and recall in a few moments:
- **BASIC** programs;
- complete **screens** (characters and color);
- any **memory areas**;
- **assembly programs**, with their relative entry point.

Commands are issued from the BASIC prompt, preceded by the `@` character (a "wedge"): for example `@P "SCREEN1"`.

The program resides in `$C000-$CFFF`. The data resides in the RAM located under the BASIC ROM, under the I/O area, and under the KERNAL ROM, therefore **they do not take anything away from the 38,911 bytes of BASIC**.

## Technical Characteristics (v1.1)
| Item                | Value                                              |
|---------------------|----------------------------------------------------|
| Capacity            | 79 blocks of 256 bytes (20,224 bytes)              |
| Dir entries         | 10 (indices from 0 to 9)                           |
| Name Lenght         | up to 15 characters                                |
| Blocks 0-31         | RAM `$A000-$BFFF` (under BASIC ROM)                |
| Blocks 32-78        | RAM `$D000-$FEFF` (under I/O and KERNAL)           |
| Unused              | page `$FF00-$FFFF` (contains hardware vectors)     |
| Resident program    | `$C000-$CF2F` (tables include)                     |
| User area (`@G`)    | `$CE80-$CFFF` (384 bytes)                          |
| Disk device         | 8 (hardcoded)                                      |
|---------------------|----------------------------------------------------|

What’s new in version 1.1
- Cartridge version (RAMDisk-XL.crt): it starts by itself at power-on, and the RAM disk survives a RESET.
- Parameters are BASIC expressions: variables, calculations and string expressions are accepted everywhere. Names keep their spaces. Decimal numbers are now separated by commas, and names without quotes are no longer accepted (see §4).
- @G: a user area of 384 bytes for small machine-language routines.
- @F can also be used from a BASIC program.
- Automatic formatting on the first start, and an optional AUTOBOOT.ASM file that runs at start-up.
- The start-up banner shows the real number of free BASIC bytes.
- Fixes: ?SYNTAX ERROR appearing after OK; names with spaces; saving and loading BASIC programs; screens with colour memory; loading by name with @L; range checks of @A; @I reading the backup file; protection against the RESTORE key during copies.

Copyright (c)2026 by KymyA

License and Terms of Use
This source code for the Commodore 64 is distributed for educational, study, and personal entertainment purposes.
You are permitted to download, modify, and distribute the code provided that:
Original attribution to the author is preserved.
Any significant modifications are reported to the author (e.g., via Pull Request on GitHub).
The code, its components, or compiled binaries are NOT used in any way for commercial purposes or sale without prior written authorization.


# RAMDISK-XL
per Commodore64 - RAMDISK XL (Extended)

RAMDisk XL è un’utility in linguaggio macchina per il Commodore 64 che trasforma la RAM «nascosta» sotto le ROM in un piccolo disco virtuale. Permette di salvare e richiamare in pochi istanti:

- programmi **BASIC**;
- **schermate** complete (caratteri e colore);
- **zone di memoria** qualsiasi;
- **programmi in assembly**, con relativo punto di ingresso.

I comandi si danno dal prompt del BASIC, preceduti dal carattere `@` (una «wedge»): per esempio `@P "SCHERMO1"`.

Il programma risiede in `$C000-$CFFF`. I dati stanno nella RAM che si trova sotto la ROM del BASIC, sotto l’area I/O e sotto la ROM del KERNAL, quindi **non sottraggono nulla ai 38911 byte del BASIC**.

## Caratteristiche tecniche (v1.1)

| Voce                | Valore                                             |
|---------------------|----------------------------------------------------|
| Capacità            | 79 blocchi da 256 byte (20.224 byte)               |
| Voci in directory   | 10 (indici da 0 a 9)                               |
| Lunghezza nome      | fino a 15 caratteri                                |
| Blocchi 0-31        | RAM `$A000-$BFFF` (sotto la ROM del BASIC)         |
| Blocchi 32-78       | RAM `$D000-$FEFF` (sotto I/O e KERNAL)             |
| Non utilizzata      | pagina `$FF00-$FFFF` (contiene i vettori hardware) |
| Programma residente | `$C000-$CF2F` (tabelle comprese)                   |
| Area utente (`@G`)  | `$CE80-$CFFF` (384 byte)                           |
| Dispositivo disco   | 8 (fisso nel codice)                               |

Novità della versione 1.1
- Versione su cartuccia (RAMDisk-XL.crt): si avvia automaticamente all'accensione e il RAM disk rimane integro anche dopo un RESET.
- I parametri possono essere espressioni BASIC: variabili, calcoli ed espressioni stringa sono ammessi ovunque. I nomi mantengono gli spazi. I numeri decimali sono ora separati da virgole; i nomi non racchiusi tra virgolette non sono più accettati (si veda il §4).
- @G: un'area utente di 384 byte destinata a brevi routine in linguaggio macchina.
- @F può essere utilizzato anche all'interno di un programma BASIC.
- Formattazione automatica al primo avvio; è inoltre possibile utilizzare un file opzionale, denominato AUTOBOOT.ASM, che viene eseguito all'avvio.
- Il messaggio di avvio indica l'effettiva quantità di byte BASIC disponibili.
- Correzioni: risolto il problema della comparsa di "?SYNTAX ERROR" dopo il messaggio "OK"; gestione dei nomi contenenti spazi; salvataggio e caricamento di programmi BASIC; supporto per schermate con memoria colore; caricamento tramite nome mediante il comando @L; controlli sull'intervallo dei parametri per @A; lettura del file di backup tramite @I; protezione contro l'interruzione tramite il tasto RESTORE durante le operazioni di copia.

  
Copyright (c)2026 by KymyA

Questo codice sorgente per Commodore 64 è distribuito per scopi didattici, di studio e di intrattenimento personale.

È permesso scaricare, modificare e distribuire il codice a condizione che:
1. Venga mantenuta l'attribuzione originale all'autore.
2. Eventuali modifiche significative vengano segnalate all'autore (es. tramite Pull Request su GitHub).
3. Il codice, le sue parti o i binari compilati NON vengano usati in alcun modo per scopi commerciali o di vendita senza autorizzazione scritta.
