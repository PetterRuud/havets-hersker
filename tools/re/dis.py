import sys, capstone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
data = open(ROOT/'.shots/hdm-fixed.bin','rb').read()
a = int(sys.argv[1],16); b = int(sys.argv[2],16)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for i in md.disasm(data[a-0x10000:b-0x10000], a):
    print(f"{i.address:06x}  {i.mnemonic} {i.op_str}")
