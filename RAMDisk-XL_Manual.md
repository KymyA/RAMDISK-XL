# RAMDisk-XL for the Commodore 64 — User Manual

**Version:** 1.1
**Program author:** KYMYA
**License:** CC BY-NC 4.0

---

## What’s new in version 1.1

- **Cartridge version** (`RAMDisk-XL.crt`): it starts by itself at power-on, and the RAM disk survives a RESET.
- **Parameters are BASIC expressions**: variables, calculations and string expressions are accepted everywhere. Names keep their spaces. Decimal numbers are now separated by commas, and names without quotes are no longer accepted (see §4).
- **`@G`**: a user area of 384 bytes for small machine-language routines.
- **`@F`** can also be used from a BASIC program.
- **Automatic formatting** on the first start, and an optional **`AUTOBOOT.ASM`** file that runs at start-up.
- **The start-up banner** shows the real number of free BASIC bytes.
- **Fixes:** `?SYNTAX ERROR` appearing after `OK`; names with spaces; saving and loading BASIC programs; screens with colour memory; loading by name with `@L`; range checks of `@A`; `@I` reading the backup file; protection against the RESTORE key during copies.

---

## 1. What it is

RAMDisk-XL is a machine-language utility for the Commodore 64 that turns the RAM «hidden» under the ROMs into a small virtual disk. It lets you save and recall, in an instant:

- **BASIC** programs;
- complete **screens** (characters and colour);
- any **memory area**;
- **assembly programs**, together with their entry point.

Commands are typed at the BASIC prompt, preceded by the `@` character (a «wedge»): for example `@P "SCREEN1"`.

The program lives in `$C000-$CFFF`. The data is kept in the RAM that sits under the BASIC ROM, under the I/O area and under the KERNAL ROM, so it **takes nothing away from the 38911 bytes of BASIC memory**.

## 2. Technical characteristics

| Item | Value |
|---|---|
| Capacity | 79 blocks of 256 bytes (20,224 bytes) |
| Directory entries | 10 (indexes 0 to 9) |
| Name length | up to 15 characters |
| Blocks 0-31 | RAM `$A000-$BFFF` (under the BASIC ROM) |
| Blocks 32-78 | RAM `$D000-$FEFF` (under I/O and KERNAL) |
| Not used | page `$FF00-$FFFF` (holds the hardware vectors) |
| Resident program | `$C000-$CE7F` (tables included) |
| User area (`@G`) | `$CE80-$CFFF` (384 bytes) |
| Disk device | 8 (fixed in the code) |

Files do not need to be contiguous: each file occupies a chain of blocks, described by a second table (the secondary BAM). A file uses `ceil(length / 256)` blocks.

> **Why 79 blocks and not 80.** The `$D000-$FFFF` area would hold 48 pages, but the last one (`$FF00-$FFFF`) is left free because it holds the hardware vectors. While data is being copied, ROM and I/O are switched out, and the RESTORE key (NMI), which `SEI` cannot mask, would read its vector from RAM. At start-up the program writes there a vector that points to an `RTI`: a RESTORE pressed at that moment is ignored instead of locking up the computer.

## 3. Starting

1. Load the program: `LOAD "RAMDISK-XL",8,1`
2. Start it: `SYS 49152`

On start-up the program:

- prints the banner;
- installs the `@` command;
- **erases the BASIC program in memory** (equivalent to `NEW`);
- if the RAM disk has never been initialised (BAM all zeros), **formats it by itself**;
- if the directory contains a file called `AUTOBOOT.ASM` (create it with `@A`, so that it is of type ASM), it **loads and runs it immediately** (see §8.4).

A second `SYS 49152` on a RAM disk already in use does **not** erase the files.

### Starting from the cartridge

The file `RAMDisk-XL.crt` is a normal 8 KB cartridge (at `$8000`). To try it in VICE: `x64sc -cartcrt RAMDisk-XL.crt`.

At power-on the cartridge initialises the machine the way the KERNAL would, copies the program to `$C000`, starts it and enters BASIC: **`SYS 49152` is not needed**.

- **Reduced BASIC memory.** The cartridge ROM occupies `$8000-$9FFF` and BASIC cannot use that area: about 30 KB remain instead of 38. The banner shows the real value.
- **RESTORE alone** does nothing. **STOP+RESTORE** performs the BASIC warm start: the BASIC program stays in memory and the `@` command keeps working.
- **RESET** (without switching off): the RAM disk **survives**, because the program is already in RAM and is not copied again. When the machine is switched off the data is lost, and the RAM disk is formatted at the next power-on.
- `AUTOBOOT.ASM` also works from the cartridge (see §8.4).

## 4. General syntax

Notation used in this manual: `<…>` mandatory parameter, `[…]` optional parameter.

### 4.1 Numbers

Every numeric parameter can be:

- a **BASIC numeric expression**: a decimal constant (`1024`), a variable (`A`), a calculation (`A+255`, `PEEK(43)+256*PEEK(44)`);
- a **hexadecimal** number, preceded by `$` and with **always 4 digits**: `$0400`. Written as `$400` it produces `?SYNTAX ERROR`.

Allowed values range from 0 to 65535 (beyond that: `?ILLEGAL QUANTITY ERROR`). The two formats can be mixed: `@U $0400,1279,"DATA"`.

> **Separate decimal numbers with commas.** BASIC ignores spaces inside numbers: `@U 1024 1279` would be read as the single number 10241279. After a hexadecimal value, spaces are enough too: `@U $0400 $04FF "DATA"`.
>
> Note: `0400` without `$` is the decimal number 400, not the hexadecimal `$0400`.

The `@E` and `@X` commands read their number with BASIC’s evaluation routine: they therefore accept variables and calculations, with a result from 0 to 255.

### 4.2 Names

A name is a **BASIC string expression**: a constant between quotes (`"MY FILE"`), a variable (`N$`), a concatenation (`N$+"1"`), a function (`LEFT$(N$,5)`)…

- A name has at most 15 characters (any further ones are ignored). Spaces and symbols are preserved.
- If the name is optional and you leave it out, the command’s default name is used.
- **A name without quotes is no longer accepted**: `@P NAME` is read as the numeric variable `NAME` and gives `?TYPE MISMATCH ERROR`.

```
N$="GAME 1":@S N$
@P "TEST PAGE"
```

### 4.3 Indexes

The index is the number on the left in the `@D` listing. In `@L` and `@R` the «index or name» parameter can be a numeric expression (an index, 0-9) or a string (a name): the type is recognised automatically.

```
@L 2          ← by index
I=2:@L I      ← by index, from a variable
@L "GAME"     ← by name
@L N$         ← by name, from a variable
```

Commands are ordinary statements: they can be followed by other statements after a colon, for example `@P "X":PRINT "DONE"`.

### 4.4 Direct mode and program mode

Almost all commands work **only in direct mode** (typed at the prompt). Used inside a BASIC program they give `?ILLEGAL DIRECT ERROR`. The exceptions are:

| Also usable from a program | `@D`, `@F`, `@G`, `@L`, `@P` |
|---|---|

The `OK` confirmation message is printed **only in direct mode**.

## 5. Command reference

| Command | Function |
|---|---|
| `@F` | Formats the RAM disk |
| `@D` | File listing (directory) |
| `@P [name]` | Saves the screen |
| `@S [name]` | Saves the BASIC program |
| `@U start,end[,name]` | Saves a memory area |
| `@A start,end,entry[,name]` | Saves an assembly program |
| `@L [index \| name]` | Loads a file |
| `@R address[,index \| name]` | Loads a file at another address |
| `@E index` | Deletes a file |
| `@G [parameters]` | Jumps to the user area |
| `@X n` | Saves a bootable image to disk |
| `@B` | Full backup to disk |
| `@I` | Full restore from disk |

### `@F` — Format

Clears the BAM and the directory: **all files are lost**. It can also be used from a BASIC program (in that case it does not print `OK`).

### `@D` — Directory

Shows one line for each file:

```
# FILENAME           TY  START  END  BLK
00 "SCREEN1        " SCR 0400   ---- 08
01 "PROGRAM        " BAS 0801   080D 01
(70/79) BLOCKS FREE.
```

- `TY` is the type (§6); `START` and `END` are in **hexadecimal**.
- For SCR files the end address is meaningless (screen and colour are in different areas) and `----` is shown.
- `BLK` is the number of blocks used (hexadecimal).
- The last line (free/total blocks) is shown only in direct mode.

### `@P [name]` — Save screen

Saves the character map (1000 bytes) **and** the colour memory (1000 bytes) in 8 blocks. Default name: `SCREEN`. The start of the character map is read from register `$D018`, so it also works with the screen moved (within VIC bank 0 only).

### `@S [name]` — Save BASIC program

Saves the program text, from its beginning up to the variables pointer. **Variables are not saved.** Default name: `PROGRAM`. With no program in memory you get `?OUT OF MEMORY ERROR`.

### `@U start,end[,name]` — Save memory

Saves the bytes from `start` to `end - 1` (the `end` address itself is not included). Default name: `BLOCK`. If `end` is lower than `start`: `?ILLEGAL QUANTITY ERROR`.

### `@A start,end,entry[,name]` — Save assembly program

Like `@U`, but it also stores the **entry point** `entry`, which must lie between `start` and `end`. `end` must be greater than `start`. Default name: `ASM`. Range errors: `?ILLEGAL QUANTITY ERROR`.

### `@L [index | name]` — Load

Puts the file back **at its original position**. With no parameter it loads entry 0. The behaviour depends on the type:

- **BAS** — copies the program back and repositions the BASIC pointers; then use `RUN`. Variables are cleared.
- **SCR** — restores characters and colour.
- **BYT** — copies the bytes back where they were.
- **ASM** — copies the program back and **runs it immediately** by jumping to the entry point.

Non-existent name: `?FILE NOT FOUND ERROR`.

### `@R address[,index | name]` — Load elsewhere

Loads a **BYT** or **SCR** file at an address different from the original one, thus «moving» the data. For SCR files it loads **only the character map** (1000 bytes), not the colour. With BAS or ASM files: `?SYNTAX ERROR`. Direct mode only.

```
@R $2000 "SCREEN1"
```

### `@E index` — Delete

Deletes the entry and frees its blocks. Index greater than 9: `?ILLEGAL QUANTITY ERROR`; entry already empty: `?FILE NOT FOUND ERROR`.

### `@G [parameters]` — User area

`@G` jumps to address `$CE80`, where the user can place a small machine-language program of their own (up to 384 bytes, `$CE80-$CFFF`) and call it conveniently from BASIC. By default there is only an `RTS`, so `@G` does nothing until you load something there. It works both in direct mode and from a program. (The letter `X` is already used by the image command.)

**How your routine is called**

- On entry the **accumulator holds the first character after `@G`** (spaces are already skipped) and the BASIC text pointer (`$7A/$7B`) points to that character.
- If you need to read more, the routine can call `CHRGET` (`JSR $0073`) or the BASIC and KERNAL routines.
- Return with `RTS`. Whatever is left of the line is skipped automatically, so there is no need to consume all the parameters.
- Do not leave extra bytes on the stack.
- Zero page `$FB-$FE` can be used freely: the program only uses it while running its own commands.

**Example:** `@G n` adds the digit `n` to the first 256 characters of the screen.

```
        SEC
        SBC  #$30         ; from character to value: '3' -> 3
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

Load it from BASIC with `POKE` statements (52864 = `$CE80`) and then call it:

```
10 FOR I=0 TO 19:READ B:POKE 52864+I,B:NEXT
20 DATA 56,233,48,133,251,162,0,189,0,4,24,101,251,157,0,4,232,208,244,96
RUN
@G 3
```

**Things to know**

- The address `$CE80` is **fixed**: it does not change from one version to another, so your routines stay valid.
- The program loaded from disk contains only the `RTS` in the user area; the rest is uninitialised RAM.
- The area is saved and restored by the images created with `@X`, so your routines survive in them (`@F` does not touch it).
- To restart with your routines already in place, save an image after loading them.

### `@X n` — Bootable image

Saves the memory from `$A000` to `$CFFF` (which includes the program itself, the tables and blocks 0-31) to disk, in the file `IMAGEn.RDXL` (`n` from 0 to 9; larger values give `?OVERFLOW ERROR`). It is restored with:

```
LOAD "IMAGE0.RDXL",8,1
SYS 49152
```

> **Warning:** the image **does not contain blocks 32-78** (RAM `$D000-$FEFF`). After restoring, the directory would also list files whose data was not saved. To save everything use `@B`.

> **To be verified:** if `IMAGEn.RDXL` already exists, the drive refuses the write (DOS error 63). Delete the old file first or use another index.

### `@B` and `@I` — Full backup and restore

`@B` writes to disk, in the sequential file `RAMDISK.IMG`, the **whole** state: BAM, chain table, directory and all 79 blocks (a file with the same name, if present, is replaced). `@I` reads that file back (it must have been created by `@B`) and restores the state. Disk errors: `?LOAD ERROR`. The operation is slow on a real 1541, because the data goes through one byte at a time.

## 6. File types

| Code | Type | Created by | Contents |
|---|---|---|---|
| `BAS` | BASIC program | `@S` | Program text |
| `SCR` | Screen | `@P` | Characters + colour (2000 bytes, 8 blocks) |
| `ASM` | Assembly | `@A` | Code + entry point |
| `BYT` | Memory | `@U` | A memory area |

## 7. Error messages

The program reuses the standard BASIC messages; the only text of its own is `FILE EXISTS`.

| Message | When it appears |
|---|---|
| `?TYPE MISMATCH ERROR` | A number where a name is expected, or vice versa (`@P 5`, `@P NAME`) |
| `?SYNTAX ERROR` | Wrong parameters; hexadecimal number not of 4 digits; `@R` on a BAS/ASM file; unknown `@` command |
| `?ILLEGAL QUANTITY ERROR` | Invalid range (`end` ≤ `start`, `entry` outside the range); index greater than 9 |
| `?OUT OF MEMORY ERROR` | No free directory entry or not enough blocks; `@S` with no program |
| `FILE EXISTS` | A file with the same name already exists |
| `?FILE NOT FOUND ERROR` | Non-existent name in `@L`/`@R`; empty entry in `@E` |
| `?ILLEGAL DIRECT ERROR` | Direct-only command used inside a program |
| `?LOAD ERROR` | Disk problem in `@X`, `@B`, `@I` |
| `?OVERFLOW ERROR` | `@X` index greater than 9 |

## 8. Examples

### 8.1 First session

```
SYS 49152
@P "TITLE"           ← saves the current screen
@S "GAME"            ← saves the BASIC program in memory
@D                   ← listing
NEW
@L "GAME"            ← loads it back
RUN
```

### 8.2 Saving and moving a memory area

```
@U $0400 $0500 "MAP"       ← saves $0400-$04FF
@R $2000 "MAP"             ← loads it back starting at $2000
```

### 8.3 Assembly program

```
@A $9000 $9100 $9000 "ROUTINE"
@L "ROUTINE"                ← loads it back and runs it
```

### 8.4 Auto-start disk

1. Format with `@F` and save the programs you need.
2. Save the program to be started as ASM, with the exact name `AUTOBOOT.ASM`:
   `@A $9000 $9100 $9000 "AUTOBOOT.ASM"`
3. Create the image: `@X 0`
4. At the next power-on: `LOAD "IMAGE0.RDXL",8,1` and `SYS 49152`. The `AUTOBOOT.ASM` program starts by itself.

> **Tip:** blocks are assigned starting from the lowest number, so the first ~8 KB of files end up in blocks 0-31, which the image contains. Save `AUTOBOOT.ASM` and its data **first** after an `@F`.

### 8.5 Use from a BASIC program

```
10 @P "SCREEN"
20 @L "SCREEN"
```

### 8.6 Variables and calculations

```
A=1024:B=A+999:N$="SCREEN"
@U A,B,N$              ← saves memory 1024-2022 under the name SCREEN
I=0:@L I               ← loads entry 0
FOR I=0 TO 3:@L I:NEXT ← loads the first four entries
```

## 9. Known limits and warnings

- **Cartridge (CRT):** so far verified only in emulation with the original C64 ROMs; it still has to be tried on VICE and on real hardware.
- **Variables and expressions:** they are accepted in every parameter and are evaluated by BASIC (see §4). A name written without quotes is read as a variable and, if the variable does not exist, it is created with value 0 before the `?TYPE MISMATCH ERROR`.
- **VIC bank:** for screens, VIC bank 0 (`$0000-$3FFF`) is assumed.
- **Use of the RAM under the ROMs:** programs that switch out the BASIC or KERNAL ROM and use those areas overwrite the RAM disk data.
- **RESTORE key:** while data is being copied the KERNAL is temporarily switched out; the program sets a safety NMI vector (see §2), so a RESTORE pressed at that moment is ignored. Verified only in emulation.
- **`@L` on an empty entry** reports no error and does nothing.
- **`@L` of an ASM file** always runs it: only load what you trust.
- **Space:** code and tables end at `$CE76`; the user area (`@G`) starts at `$CE80`, a fixed address. About 10 bytes of margin remain for source modifications (if the code exceeds them, the assembler reports an error).

## 10. For developers

### 10.1 Building

The source is written for the **ACME** assembler (its comments are in Italian). The program is assembled with start address `$C000`; to obtain a `.prg` that can be loaded with `LOAD "...",8,1`, the header with the address is needed:

```
acme -f cbm -o RAMDisk-XL.prg RAMDisk-XL.asm
```

To build the cartridge (an 8 KB `.crt` file) you also need the stub `RAMDisk-XL_cart_stub.asm`, in the same folder as the script:

```
python3 make_cart.py RAMDisk-XL.asm RAMDisk-XL.crt
```

### 10.2 Format of a directory entry (24 bytes)

| Offset | Contents |
|---|---|
| 0 | Type: 0 = free, 1 = BAS, 2 = SCR, 3 = ASM, 4 = BYT |
| 1-15 | Name (terminated by 0 if shorter) |
| 16-17 | Start address |
| 18-19 | End address |
| 20 | First block |
| 21-22 | Entry point (ASM) |
| 23 | Number of blocks |

### 10.3 BAM and chains

- **BAM:** 79 bytes, one per block. `$FF` = free; otherwise the index of the owning directory entry.
- **Secondary BAM:** 79 bytes; for each block it gives the next block of the file, `$FF` = last.
- **Physical address:** blocks 0-31 → `$A000 + n × 256`; blocks 32-78 → `$D000 + (n − 32) × 256`.

### 10.4 Notes on the integration with BASIC

The `@` command hooks into vector `$0308`. After every command the text pointer is moved to the end of the statement (`$00` or `:`), because the interpreter checks it and would otherwise report `?SYNTAX ERROR`. The colour memory (`$D800`), unlike the rest, can be read and written only with I/O active; that is why the screen is copied in half blocks, switching the memory configuration each time.

---

_Document written on the basis of the source code and of the tests carried out during development._

