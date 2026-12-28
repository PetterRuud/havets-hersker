import sys,capstone,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
d=open(ROOT/'.shots/hdm-fixed.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.skipdata=True
a,b=int(sys.argv[1],16),int(sys.argv[2],16); pat=re.compile(sys.argv[3])
for i in md.disasm(d[a-0x10000:b-0x10000],a):
    s=f"{i.mnemonic} {i.op_str}"
    if pat.search(s): print(hex(i.address), s)
