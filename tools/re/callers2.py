import sys,struct,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
data=open(ROOT/'.shots/hdm-fixed.bin','rb').read()
ts={int(t,16) for t in sys.argv[1:]}
for m in re.finditer(rb'\xe8',data):
    i=m.start()
    if i+5>len(data): break
    t=i+0x10000+5+struct.unpack_from('<i',data,i+1)[0]
    if t in ts: print(hex(t),'called at',hex(i+0x10000))
