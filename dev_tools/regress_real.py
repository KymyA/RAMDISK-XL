# Regressione di RAMDisk-XL v1.1 sul BASIC/KERNAL REALI (py65 + ROM originali in ./rom).
# Uso: python3 regress_real.py [file.asm] [--heavy]     (--heavy aggiunge @B/@I e @X)
# Richiede: acme, py65 e le ROM basic-901226-01.bin / kernal-901227-03.bin / chargen-901225-01.bin
# nella cartella ./rom (oppure variabile C64ROM). Le ROM NON sono incluse.
import sys, re, subprocess
args=[a for a in sys.argv[1:] if not a.startswith('--')]; heavy='--heavy' in sys.argv; cart='--cart' in sys.argv
asm=args[0] if args else 'RAMDisk-XL.asm'
r=subprocess.run(['acme','-o','_r.prg','--vicelabels','_r.lab','-r','_r.rep',asm],capture_output=True,text=True)
if r.returncode: print(r.stdout,r.stderr); sys.exit(1)
rep=open('_r.rep').read().split('\n')
for i,l in enumerate(rep):
    if l.strip().endswith('DIRECTORY_AREA:'): print("DIRECTORY_AREA termina a $%04X"%(int(rep[i+1].split()[1],16)+240))
from c64real import *
L={}
for l in open('_r.lab'):
    m=re.match(r'al C:([0-9a-f]{4}) \.(\S+)',l)
    if m: L[m.group(2)]=int(m.group(1),16)
print("area utente @G: $%04X-$CFFF (%d byte)"%(L['user_area'],0xD000-L['user_area']))
if cart:
    r2=subprocess.run(['python3','make_cart.py',asm,'_cart_out.crt'],capture_output=True,text=True)
    if r2.returncode: print(r2.stdout,r2.stderr); sys.exit(1)
    print(r2.stdout.strip()); CART=open('_cart/cart.bin','rb').read()
    c=C64(None,cart=CART); c.boot()
else:
    c=C64(open('_r.prg','rb').read()); c.boot()
R=c.mem.ram; bad=[]
def chk(label,cond):
    if not cond: print("  FAIL",label); bad.append(label)
def has(resp,txt): return any(txt in x for x in resp)
def ok(cmd,expect='OK'):
    r=c.resp(cmd); chk("%s -> %s (ottenuto %s)"%(cmd,expect,r), has(r,expect) and not has(r,'?SYNTAX') ) ; return r
def err(cmd,txt):
    r=c.resp(cmd); chk("%s -> '%s' (ottenuto %s)"%(cmd,txt,r), has(r,txt)); return r
def entry(i):
    a=L['DIRECTORY_AREA']+i*24; b=[R[a+k] for k in range(24)]
    return (b[0],''.join(chr(x) for x in b[1:16]).split('\x00')[0],b[16]|b[17]<<8,b[18]|b[19]<<8,b[23])
# ---------------- avvio ----------------
if cart:
    chk("avvio da cartuccia: banner a schermo", has(c.screen(),'RAMDISK-XL'))
    free=(R[0x37]|R[0x38]<<8)-(R[0x2B]|R[0x2C]<<8)
    chk("il banner indica i byte liberi reali (%d)"%free, has(c.screen(),'%d BASIC BYTES FREE'%free) and free<32768)
else:
    r=c.resp('SYS49152'); chk("SYS49152 stampa il banner", has(r,'RAMDISK-XL') or has(c.screen(),'RAMDISK-XL'))
    free=(R[0x37]|R[0x38]<<8)-(R[0x2B]|R[0x2C]<<8); chk("banner: byte liberi reali %d"%free, has(r,'%d BASIC BYTES FREE'%free) or has(c.screen(),'%d BASIC BYTES FREE'%free))
chk("avvio a freddo: BAM formattata", R[L['BAM']]==0xFF)
# ---------------- BASIC: salva / carica con il programma vero ----------------
c.line('10 PRINT"CIAO MONDO"'); ok('@S"PROG UNO"'); c.line('NEW')
r=c.resp('LIST'); chk("NEW ha svuotato il programma (%s)"%r, not has(r,'CIAO'))
ok('@L"PROG UNO"'); r=c.resp('LIST'); chk("LIST dopo @L (%s)"%r, has(r,'10 PRINT"CIAO MONDO"'))
r=c.resp('RUN'); chk("RUN dopo @L (%s)"%r, has(r,'CIAO MONDO'))
# ---------------- nomi con spazi, variabili, espressioni ----------------
ok('@P"PAGINA TEST"'); chk("nome con spazio conservato: %r"%(entry(1),), entry(1)[1]=='PAGINA TEST')
ok('A$="NOME VAR":@P A$'); chk("nome da variabile: %r"%(entry(2),), entry(2)[1]=='NOME VAR')
r=c.resp('@P"X":PRINT"DOPO"'); chk("istruzione dopo i due punti eseguita (%s)"%r, has(r,'DOPO') and not has(r,'?'))
ok('@L A$'); ok('@L"PAGINA TEST"'); ok('@L 0'); ok('I=1:@L I'); ok('@L I+1'); ok('@L')
err('@L 99','ILLEGAL QUANTITY'); err('@L"NONESISTE"','FILE NOT FOUND'); err('@P 5','TYPE MISMATCH'); err('@P NOME','TYPE MISMATCH')
err('@Z','SYNTAX')
# ---------------- schermate: schermo + colore reali (memoria colore separata, vista solo con I/O attivo) ----------------
for vic,addr in ((0x15,0x0400),(0xC5,0x3000)):
    ok('@F'); c.clear(); c.mem.io[0x18]=vic
    first=5 if addr==0x0400 else 0     # sul vero schermo le prime righe restano libere per i messaggi
    for i in range(first*40,1000): R[addr+i]=0x41+(i%7)
    for i in range(1000): c.mem.color[i]=3+(i%5)
    ref=([R[addr+i] for i in range(first*40,1000)],[c.mem.color[i] for i in range(200,1000)])   # il colore delle prime 5 righe ospita i messaggi OK
    c.call(L['SAVESCREEN'],a=0); chk("@P (VIC=%02X) crea la voce SCREEN: %r"%(vic,entry(0)), entry(0)[:2]==(2,'SCREEN') and entry(0)[2]==addr)
    for i in range(1000): R[addr+i]=0; c.mem.color[i]=0
    c.call(L['LOADFILE'],a=0)
    chk("schermata (VIC=%02X, $%04X) ripristinata, caratteri e colore"%(vic,addr), ([R[addr+i] for i in range(first*40,1000)],[c.mem.color[i] for i in range(200,1000)])==ref)
c.mem.io[0x18]=0x15
chk("banner integro", R[L['imsg']]==0x93)
# ---------------- numeri: decimale con virgole, esadecimale, variabili, espressioni ----------------
ok('@F')
for i in range(0x100): R[0x6000+i]=0x66
ok('@U 24576,24831,"BLK D"'); ok('A=24576:B=A+255:@U A,B,"BLK V"'); ok('@U $6000 $60FF "BLK H"'); ok('@U $6000,24831,"BLK M"')
ok('@U 24576,24831 "BLK S"'); ok('@U 24576,24831'); chk("nome di default BLOCK", any(entry(i)[1]=='BLOCK' for i in range(10)))
err('@U 70000,80000,"X"','ILLEGAL QUANTITY'); err('@U 24576,24831,"BLK D"','FILE EXISTS'); err('@U 25000,24000,"Y"','ILLEGAL QUANTITY')
for i in range(0x100): R[0x7000+i]=0
ok('@R 28672,"BLK D"'); chk("@R decimale sposta (trovato %s)"%[R[0x7000+i] for i in range(4)], all(R[0x7000+i]==0x66 for i in range(255)))
for i in range(0x100): R[0x7100+i]=0
ok('@R $7100,"BLK D"'); chk("@R esadecimale sposta (trovato %s)"%[R[0x7100+i] for i in range(4)], all(R[0x7100+i]==0x66 for i in range(255)))
ok('A$="BLK D":@R $7200 A$'); ok('@R 29184,0')
ok('@A 24576,24831,24580,"ASM UNO"'); err('@A 24576,24576,24576,"Z1"','ILLEGAL QUANTITY'); err('@A 24576,24831,30000,"Z2"','ILLEGAL QUANTITY')
err('@R 28672,"ASM UNO"','SYNTAX')
# ---------------- @E, @D ----------------
d=[i for i in range(10) if entry(i)[0]]; last=d[-1]
ok('@E %d'%last); chk("@E svuota la voce", entry(last)[0]==0); ok('A=%d:@E A'%d[-2])
err('@E %d'%last,'FILE NOT FOUND'); err('@E 99','ILLEGAL QUANTITY')
r=c.resp('@D'); chk("@D intestazione/righe/riepilogo (%s)"%r[:2], has(r,'FILENAME') and has(r,'BLOCKS FREE') and all(len(x)<=40 for x in r))
# ---------------- da programma (non diretto) ----------------
c.line('NEW'); c.line('10 @F'); c.mem.ram[L['BAM']]=0; r=c.resp('RUN'); chk("@F da programma: nessun errore, nessun OK (%s)"%r, R[L['BAM']]==0xFF and not has(r,'OK') and not has(r,'?'))
c.line('NEW'); c.line('10 @S"Z"'); r=c.resp('RUN'); chk("@S da programma -> ILLEGAL DIRECT (%s)"%r, has(r,'ILLEGAL DIRECT'))
c.line('NEW'); c.line('10 @P"DA PROG":@L"DA PROG":PRINT"FINE"'); r=c.resp('RUN'); chk("@P/@L da programma (%s)"%r, has(r,'FINE') and not has(r,'?'))
c.line('NEW')
# ---------------- @G area utente ----------------
ua=L['user_area']; chk("area utente inizia con RTS", R[ua]==0x60)
ok('@G','READY') if False else None
r=c.resp('@G'); chk("@G a vuoto (%s)"%r, not has(r,'?'))
prog=[0x38,0xE9,0x30,0x85,0xFB,0xA2,0x00,0xBD,0x00,0x70,0x18,0x65,0xFB,0x9D,0x00,0x70,0xE8,0xD0,0xF4,0x60]  # come l'esempio del manuale, su $7000
for i,b in enumerate(prog): R[ua+i]=b
for i in range(256): R[0x7000+i]=10
r=c.resp('@G 3'); chk("@G 3 somma 3 a 256 byte (%s)"%r, all(R[0x7000+i]==13 for i in range(256)) and not has(r,'?'))
# ---------------- AUTOBOOT ----------------
ok('@F'); 
for i,b in enumerate([0xA9,0x42,0x8D,0x10,0x09,0x60]): R[0x7300+i]=b
ok('@A 29440,29446,29440,"AUTOBOOT.ASM"'); R[0x910]=0; c.resp('SYS49152'); chk("AUTOBOOT eseguito ($0910=$42)", R[0x910]==0x42)
chk("SYS49152 ripetuto non cancella i file", entry(0)[1]=='AUTOBOOT.ASM')
# ---------------- RESTORE nella finestra tutta-RAM (vale con e senza cartuccia) ----------------
c2=C64(None,cart=CART) if cart else C64(open('_r.prg','rb').read())
c2.boot()
if not cart: c2.line('SYS49152')
m=c2.mem; m.port=0x30; m.ram[0x334]=0x4C; m.ram[0x335]=0x34; m.ram[0x336]=0x03
c2.cpu.pc=0x0334; sp0=c2.cpu.sp; c2.cpu.p|=0x04
for _ in range(50): c2.cpu.step()
c2.nmi()
for _ in range(300): c2.cpu.step()
chk("RESTORE con tutta la RAM visibile viene ignorato (pc=%04X)"%c2.cpu.pc, c2.cpu.pc==0x334 and c2.cpu.sp==sp0)
# ---------------- solo cartuccia ----------------
if cart:
    c.line('NEW'); c.line('10 PRINT"PROGRAMMA"'); ok('@F'); ok('@P"RST"')
    c.nmi(); c.run_until(c.idle)
    r=c.resp('@D'); chk("RESTORE da solo: ramdisk intatta (%s)"%r[-2:], has(r,'RST'))
    r=c.resp('PRINT 1+1'); chk("RESTORE da solo: BASIC vivo (%s)"%r, r==['2'])
    R[0x91]=0x7F; c.nmi(); c.run_until(c.idle); R[0x91]=0xFF
    r=c.resp('LIST'); chk("STOP+RESTORE conserva il programma BASIC (%s)"%r, has(r,'10 PRINT"PROGRAMMA"'))
    r=c.resp('@D'); chk("STOP+RESTORE: il comando @ funziona ancora (%s)"%r[-2:], has(r,'RST'))
    ok('@P"PERSISTE"'); c.reset(); b=c.boot()
    r=c.resp('@D'); chk("dopo un RESET la ramdisk sopravvive (%s)"%r, b and has(r,'PERSISTE') and has(r,'RST'))
    ok('@L"PERSISTE"')
    c3=C64(None,cart=CART); c3.boot(); r=c3.resp('@D'); chk("accensione a freddo: ramdisk vuota e formattata (%s)"%r, has(r,'(79/79) BLOCKS FREE'))
# ---------------- pesanti: @B/@I e @X ----------------
if heavy:
    for n in range(79):
        base=(0xA000+n*256) if n<32 else (0xD000+(n-32)*256)
        for i in range(256): R[base+i]=(n*7+i)&0xFF
    ok('@F'); 
    for i in range(0x100): R[0x6000+i]=0x66
    ok('@U 24576,24831,"PROVA"'); ok('@P"SCHERMO"')
    regs=[(L['BAM'],79),(L['BAM_NEXT'],79),(L['DIRECTORY_AREA'],240)]+[(((0xA000+n*256) if n<32 else (0xD000+(n-32)*256)),256) for n in range(79)]
    snap=[bytes(R[a:a+l]) for a,l in regs]
    c.disk.errs.clear(); ok('@B'); f=c.disk.files.get('RAMDISK.IMG',b'')
    chk("@B: RAMDISK.IMG di 20622 byte (ha %d), errori disco %s"%(len(f),c.disk.errs[:1]), len(f)==79+79+240+79*256 and not c.disk.errs)
    for a,l in regs:
        for i in range(l): R[a+i]=0
    ok('@I'); chk("@I senza errori disco %s"%c.disk.errs[:1], not c.disk.errs)
    chk("@B/@I: stato identico", [bytes(R[a:a+l]) for a,l in regs]==snap)
    c.disk.errs.clear(); R[ua+1]=0x5A; ok('@X 0'); img=c.disk.files.get('IMAGE0.RDXL',b'')
    chk("@X 0: IMAGE0.RDXL di %d byte, header $A000, errori %s"%(len(img),c.disk.errs[:1]), len(img)==2+48*256 and img[:2]==b'\x00\xA0' and not c.disk.errs)
    chk("l'immagine contiene l'area utente", img[2+(ua-0xA000)+1]==0x5A)
if heavy: print("file su disco simulato:",{k:len(v) for k,v in c.disk.files.items()})
print("REGRESSIONE:", "TUTTO OK" if not bad else "FALLITI %d: %s"%(len(bad),bad)); sys.exit(1 if bad else 0)
