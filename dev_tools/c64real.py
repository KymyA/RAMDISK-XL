# Banco di prova autentico: py65 + ROM C64 reali (da fornire in ./rom) + disco simulato.
import os, sys, re
from py65.devices.mpu6502 import MPU
ROMDIR = os.environ.get('C64ROM', 'rom')
BASIC  = open(ROMDIR+'/basic-901226-01.bin','rb').read()
KERNAL = open(ROMDIR+'/kernal-901227-03.bin','rb').read()
CHARGEN= open(ROMDIR+'/chargen-901225-01.bin','rb').read()

class Mem:
    def __init__(s):
        s.ram=bytearray(65536); s.color=bytearray(1024); s.io=bytearray(0x1000)
        s.ddr=0x2F; s.port=0x37; s.rast=0; s.cart=None
    def eff(s): return (s.port & s.ddr) | (0xFF & ~s.ddr)
    def __getitem__(s,a):
        a&=0xFFFF
        if a<2: return s.ddr if a==0 else s.eff()
        p=s.eff()
        if 0x8000<=a<0xA000 and s.cart is not None and (p&3)==3: return s.cart[a-0x8000]
        if 0xA000<=a<0xC000: return BASIC[a-0xA000] if (p&3)==3 else s.ram[a]
        if 0xD000<=a<0xE000:
            if (p&3)==0: return s.ram[a]
            if p&4:
                if 0xD800<=a<0xDC00: return s.color[a-0xD800]|0xF0
                if a==0xD012: s.rast=(s.rast+1)%312; return s.rast&0xFF
                if a==0xD011: return (s.io[0x11]&0x7F)|(0x80 if s.rast>255 else 0)
                if a==0xD019: return 0x71
                if a in (0xDC0D,0xDD0D): return 0
                return s.io[a-0xD000]
            return CHARGEN[a-0xD000]
        if a>=0xE000: return KERNAL[a-0xE000] if (p&2) else s.ram[a]
        return s.ram[a]
    def __setitem__(s,a,v):
        a&=0xFFFF; v&=0xFF
        if a==0: s.ddr=v; return
        if a==1: s.port=v; return
        p=s.eff()
        if 0xD000<=a<0xE000 and (p&3)!=0 and (p&4):
            if 0xD800<=a<0xDC00: s.color[a-0xD800]=v&0x0F
            else: s.io[a-0xD000]=v
            return
        s.ram[a]=v

class Disk:
    def __init__(s): s.files={}; s.name=b''; s.sa=0; s.ch=None; s.inp=False; s.outp=False; s.errs=[]

class C64:
    def __init__(s, prg=None, load=0xC000, cart=None):
        s.mem=Mem(); s.disk=Disk(); s.mem.cart=cart
        if prg:
            for i,b in enumerate(prg): s.mem.ram[load+i]=b
        s.cpu=MPU(memory=s.mem); s.cpu.pc=s.mem[0xFFFC]|(s.mem[0xFFFD]<<8); s.cpu.sp=0xFF
        s.steps=0
    # --- stack/rts ---
    def ret(s):
        c=s.cpu; lo=s.mem[0x100+((c.sp+1)&0xFF)]; hi=s.mem[0x100+((c.sp+2)&0xFF)]
        c.sp=(c.sp+2)&0xFF; c.pc=((hi<<8)|lo)+1
    def ker(s,pc):
        d=s.disk; c=s.cpu; m=s.mem
        if pc==0xFFBD: d.name=bytes(m[(c.x|(c.y<<8))+i] for i in range(c.a))
        elif pc==0xFFBA: d.sa=c.y
        elif pc==0xFFC0:
            nm=d.name.decode('latin1'); rep=nm.startswith('@0:')
            if rep: nm=nm[3:]
            parts=nm.split(','); base=parts[0]; opts=[x.upper() for x in parts[1:]]
            write=('W' in opts) or d.sa==1
            if write:
                if base in d.files and not rep: d.errs.append('DOS 63 FILE EXISTS (%s, sa=%d)'%(base,d.sa)); d.ch=None
                else: d.ch=dict(name=base,mode='w',buf=bytearray())
            elif base in d.files: d.ch=dict(name=base,mode='r',pos=0)
            else: d.errs.append('DOS 62 FILE NOT FOUND (%s)'%base); d.ch=None
            c.p&=0xFE
        elif pc==0xFFC6: d.inp=True; c.p&=0xFE
        elif pc==0xFFC9: d.outp=True; c.p&=0xFE
        elif pc==0xFFCC:                            # CLRCHN: la ROM esce con A=0 (lo STOP ci conta: STA $C6)
            d.inp=d.outp=False; c.a=0; c.p=(c.p&~0x80)|0x02
        elif pc==0xFFC3:
            if d.ch and d.ch['mode']=='w': d.files[d.ch['name']]=bytes(d.ch['buf'])
            d.ch=None
        elif pc==0xFFD2:   # CHROUT verso il disco
            if d.ch and d.ch['mode']=='w': d.ch['buf'].append(c.a)
            else: d.errs.append('scrittura su canale non valido')
        elif pc==0xFFCF:   # CHRIN dal disco
            ch=d.ch
            if ch and ch['mode']=='r' and ch['pos']<len(d.files[ch['name']]): c.a=d.files[ch['name']][ch['pos']]; ch['pos']+=1
            else: c.a=0x0D; d.errs.append('lettura da canale non valido o oltre la fine')
        s.ret()
    KER={0xFFBD,0xFFBA,0xFFC0,0xFFC3,0xFFC6,0xFFC9,0xFFCC}
    def run_until(s, cond, maxs=3000000):
        c=s.cpu; d=s.disk; n=0
        while n<maxs:
            pc=c.pc
            if pc in s.KER: s.ker(pc); continue
            if pc==0xFFD2 and d.outp: s.ker(pc); continue
            if pc==0xFFCF and d.inp: s.ker(pc); continue
            if cond(): return True
            c.step(); n+=1
        s.steps+=n; return False
    def idle(s): return s.cpu.pc==0xE5CD and s.mem.ram[0xC6]==0
    def boot(s): return s.run_until(s.idle, 3000000)
    def line(s, text, maxs=20000000):
        data=[ord(ch) for ch in text]+[13]
        while True:
            if not s.run_until(s.idle, maxs): raise RuntimeError("timeout in attesa del prompt; pc=%04X"%s.cpu.pc)
            if not data: return
            chunk=data[:9]; del data[:9]
            for i,b in enumerate(chunk): s.mem.ram[0x277+i]=b
            s.mem.ram[0xC6]=len(chunk)
    def screen(s):
        out=[]
        for r in range(25):
            row=''
            for col in range(40):
                v=s.mem.ram[0x400+r*40+col]&0x7F
                row+= '@' if v==0 else chr(v+64) if 1<=v<=26 else chr(0x5B+v-27) if 27<=v<=31 else chr(v)
            out.append(row.rstrip())
        return out
    def show(s, n=10):
        L=s.screen()
        while L and not L[-1]: L.pop()
        return "\n".join(L[-n:])

if __name__=='__main__':
    prg=open(sys.argv[1],'rb').read() if len(sys.argv)>1 else None
    c=C64(prg[2:] if prg and prg[:2]==b'\x00\xc0' else prg)
    ok=c.boot(); print("boot:",ok,"steps",c.steps,"pc %04X"%c.cpu.pc); print(c.show(8))

# --- aggiunte per la regressione ---
def _call(s, addr, maxs=2000000, a=None, restore=True):
    c=s.cpu; ret=0x02F0-1; saved=(c.pc,c.sp,c.a,c.x,c.y,c.p)
    if a is not None: c.a=a
    s.mem.ram[0x100+c.sp]=(ret>>8)&0xFF; c.sp=(c.sp-1)&0xFF
    s.mem.ram[0x100+c.sp]=ret&0xFF; c.sp=(c.sp-1)&0xFF
    c.pc=addr
    s.run_until(lambda: c.pc==0x02F0, maxs)
    if restore: c.pc,c.sp,c.a,c.x,c.y,c.p=saved
C64.call=_call
def _clear(s):
    s.call(0xE544)   # CLRSCR del KERNAL: schermo pulito, cursore in alto
    s.mem.ram[0xC9]=0; s.mem.ram[0xCA]=0   # inizio dell'input = angolo in alto a sinistra
C64.clear=_clear
def _resp(s, cmd, maxs=20000000):
    s.clear(); s.line(cmd, maxs)
    L=[l.strip() for l in s.screen()[1:]]
    return [l for l in L if l and l!='READY.']
C64.resp=_resp

def _reset(s):   # RESET hardware: la RAM resta com'e'
    m=s.mem; m.ddr=0x2F; m.port=0x37; c=s.cpu
    c.pc=m[0xFFFC]|(m[0xFFFD]<<8); c.sp=0xFF
C64.reset=_reset
def _nmi(s):     # tasto RESTORE: come l'NMI hardware (salva PC e P, salta al vettore $FFFA)
    c=s.cpu; m=s.mem; pc=c.pc
    for v in ((pc>>8)&0xFF, pc&0xFF, (c.p&~0x10)|0x20):
        m.ram[0x100+c.sp]=v; c.sp=(c.sp-1)&0xFF
    c.p|=0x04; c.pc=m[0xFFFA]|(m[0xFFFB]<<8)
C64.nmi=_nmi
