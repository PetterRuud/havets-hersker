import sys,capstone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
d=open(ROOT/'.shots/hdm-fixed.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for line in open(sys.argv[1]):
    a=int(line.split()[-1],16)
    best=None
    for back in range(70,4,-1):
        ins=list(md.disasm(d[a-0x10000-back:a-0x10000+5],a-back))
        if ins and ins[-1].address==a: best=ins; break
    pushes=[x.op_str for x in best if x.mnemonic=='push'][-7:]
    regs={x.op_str.split(',')[0]:x.op_str.split(', ')[1] for x in best if x.mnemonic=='mov' and x.op_str.split(',')[0] in ('ecx','edx','ebx')}
    print(hex(a), pushes, regs)
