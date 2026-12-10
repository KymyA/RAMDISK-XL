#!/usr/bin/env python3
# RAMDisk-XL v1.1 - costruisce la cartuccia: assembla il programma, poi lo stub (che lo include), poi il file .crt.
# Uso: python3 make_cart.py [sorgente.asm] [uscita.crt]      (richiede acme)
# Genera anche _cart/cart.bin (immagine ROM da 8K).
import subprocess, shutil, os, re, sys
src = sys.argv[1] if len(sys.argv)>1 else 'RAMDisk-XL.asm'
out = sys.argv[2] if len(sys.argv)>2 else 'RAMDisk-XL.crt'
here = os.path.dirname(os.path.abspath(__file__)); tmp = '_cart'
os.makedirs(tmp, exist_ok=True)
def acme(*a, cwd=None):
    r = subprocess.run(['acme']+list(a), capture_output=True, text=True, cwd=cwd)
    if r.returncode: sys.exit("acme: "+r.stdout+r.stderr)
acme('-o', tmp+'/RAMDisk-XL.prg', '--vicelabels', tmp+'/labels.txt', src)
labels = {m.group(2): int(m.group(1),16) for m in (re.match(r'al C:([0-9a-f]{4}) \.(\S+)', l) for l in open(tmp+'/labels.txt')) if m}
shutil.copy(next(p for p in (os.path.join(here,'RAMDisk-XL_cart_stub.asm'),os.path.join(here,'..','RAMDisk-XL_cart_stub.asm'),'RAMDisk-XL_cart_stub.asm') if os.path.exists(p)), tmp+'/cart_stub.asm')
acme('-DNEWGONE=%d' % labels['newgone'], '-o', 'stub.bin', 'cart_stub.asm', cwd=tmp)
rom = open(tmp+'/stub.bin','rb').read()
if len(rom) > 8192: sys.exit("ERRORE: stub+programma (%d byte) superano gli 8K della cartuccia" % len(rom))
rom += b'\xff' * (8192 - len(rom)); open(tmp+'/cart.bin','wb').write(rom)
# --- file CRT: cartuccia "normale" 8K (EXROM=0, GAME=1), un solo pacchetto CHIP a $8000 ---
hdr  = b'C64 CARTRIDGE   ' + (0x40).to_bytes(4,'big') + (0x0100).to_bytes(2,'big') + (0).to_bytes(2,'big')
hdr += bytes([0, 1, 0]) + bytes(5) + b'RAMDisk-XL v1.1'.ljust(32, b'\0')
chip = b'CHIP' + (0x10+0x2000).to_bytes(4,'big') + (0).to_bytes(2,'big') + (0).to_bytes(2,'big') + (0x8000).to_bytes(2,'big') + (0x2000).to_bytes(2,'big')
open(out,'wb').write(hdr + chip + rom)
print("CRT: %s (%d byte); programma %d byte; stub+programma %d byte su 8192" % (out, os.path.getsize(out), os.path.getsize(tmp+'/RAMDisk-XL.prg'), len(rom.rstrip(b'\xff'))))
