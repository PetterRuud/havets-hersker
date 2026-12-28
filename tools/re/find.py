import sys, re, capstone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
data = open(ROOT/'.shots/hdm-fixed.bin','rb').read()
disp = int(sys.argv[1],16).to_bytes(4,'little')
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
seen=set()
for m in re.finditer(re.escape(disp), data):
    for back in range(1,4):
        s = m.start()-back
        for ins in md.disasm(data[s:s+12], s+0x10000, count=1):
            if ins.size >= back+4 and ins.address not in seen and ('0x%x]'%int(sys.argv[1],16)) in ins.op_str:
                seen.add(ins.address); print(f"{ins.address:06x}  {ins.mnemonic} {ins.op_str}")
