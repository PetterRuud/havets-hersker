import sys, re, capstone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
data=open(ROOT/'.shots/hdm-fixed.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
pat=sys.argv[2] if len(sys.argv)>2 else ''
for t in [int(x,16) for x in sys.argv[1].split(',')]:
    seen=set()
    for m in re.finditer(re.escape(t.to_bytes(4,'little')),data):
        for back in range(1,4):
            s=m.start()-back
            for ins in md.disasm(data[s:s+12], s+0x10000, count=1):
                if hex(t) in ins.op_str and ins.address not in seen and re.search(pat, ins.mnemonic+' '+ins.op_str):
                    seen.add(ins.address); print(f"{ins.address:06x}  {ins.mnemonic} {ins.op_str}")
