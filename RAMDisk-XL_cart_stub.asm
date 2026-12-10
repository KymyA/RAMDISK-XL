; ============================================================================
; CART_STUB - cartuccia 8K (a $8000) per RAMDisk-XL v1.1.
;
; All'accensione il KERNAL riconosce la firma CBM80 e salta qui PRIMA di
; inizializzare qualsiasi cosa (schermo, CIA, vettori, BASIC). Per questo lo
; stub esegue per conto suo la sequenza standard del reset (IOINIT, RAMTAS,
; RESTOR, CINT), copia il programma in RAM, inizializza il BASIC come
; farebbe il suo avvio a freddo, lancia START e infine entra nel BASIC.
;
; $C000-$CFFF non e' mappabile dalla cartuccia: e' RAM di scheda madre, quindi
; il programma (payload) va copiato da ROM a RAM. La copia viene SALTATA se
; il programma e' gia' residente (RESET senza spegnere): cosi' la ramdisk
; sopravvive al reset, perche' la directory sta dentro il programma.
;
; NOTA: con la cartuccia a $8000 il test della RAM del reset si ferma a $8000
; (la ROM della cartuccia risponde al posto della RAM) e il BASIC dispone di
; circa 30 KB invece di 38. Non si puo' evitare con una cartuccia normale da 8K:
; la RAM sotto $8000-$9FFF e' scrivibile ma non rileggibile.
;
; La firma "CBM80" non e' testo normale: C,B,M con il bit 7 a 1 ($C3,$C2,$CD),
; poi le cifre 8,0 ($38,$30).
; ============================================================================

PAYLOAD_SIZE  = payload_end - payload
PAYLOAD_PAGES = (PAYLOAD_SIZE + 255) / 256
RAM_BASE      = $C000

* = $8000

    !word cart_start               ; $8000: vettore di avvio a freddo
    !word cart_warm                ; $8002: vettore RESTORE (il KERNAL lo usa se c'e' la firma)
    !byte $C3, $C2, $CD, $38, $30  ; $8004: firma "CBM80"

cart_start:
    STX  $D016                     ; sequenza standard del reset del KERNAL
    JSR  $FDA3                     ; IOINIT
    JSR  $FD50                     ; RAMTAS
    JSR  $FD15                     ; RESTOR
    JSR  $FF5B                     ; CINT
    CLI

    LDY  #15                       ; il programma e' gia' in RAM? (16 byte di
sig_loop:                          ; firma: il codice di START non cambia mai)
    LDA  payload, Y
    CMP  RAM_BASE, Y
    BNE  do_copy
    DEY
    BPL  sig_loop
    BMI  after_copy                ; gia' residente: ramdisk intatta

do_copy:
    LDA  #<payload
    STA  $FB
    LDA  #>payload
    STA  $FC
    LDA  #<RAM_BASE
    STA  $FD
    LDA  #>RAM_BASE
    STA  $FE
    LDX  #PAYLOAD_PAGES
    LDY  #0
copy_page:
    LDA  ($FB), Y
    STA  ($FD), Y
    INY
    BNE  copy_page
    INC  $FC
    INC  $FE
    DEX
    BNE  copy_page

after_copy:
    JSR  $E453                     ; come l'avvio a freddo del BASIC ($E394):
    JSR  $E3BF                     ; vettori e memoria del BASIC...
    LDX  #$FB
    TXS
    JSR  RAM_BASE                  ; START: installa il comando @, banner, ecc.
    JMP  $E386                     ; ...e prompt READY.

; ----------------------------------------------------------------------------
; RESTORE: il KERNAL arriva qui (dopo SEI e con A/X/Y sullo stack) invece di
; proseguire da solo. Riproduce la sua gestione ($FE5E): STOP premuto =
; warm start, altrimenti l'NMI normale (che non fa nulla di visibile).
; Il warm start del KERNAL azzera i vettori del BASIC e con loro il comando @:
; qui lo reinstalliamo. NEWGONE e' l'indirizzo dell'handler, passato
; dall'assemblaggio (-DNEWGONE=...).
; ----------------------------------------------------------------------------
cart_warm:
    JSR  $F6BC                     ; esamina il tasto STOP
    JSR  $FFE1
    BNE  not_stop
    JSR  $FD15                     ; RESTOR
    JSR  $FDA3                     ; IOINIT
    JSR  $E518                     ; schermo
    LDA  #<NEWGONE                 ; il comando @ sopravvive a STOP+RESTORE
    STA  $0308
    LDA  #>NEWGONE
    STA  $0309
    JMP  ($A002)                   ; warm start del BASIC (il programma resta)
not_stop:
    JMP  $FE72                     ; NMI normale (RS232...) e ritorno con RTI

payload:
    !binary "RAMDisk-XL.prg"
payload_end:
