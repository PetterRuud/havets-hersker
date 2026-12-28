import re,struct,capstone,collections,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
d=open(ROOT/'.shots/hdm-fixed.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
idx=json.load(open(ROOT/'.shots/decomp/decompile-index.json'))['functions']
rng=[(int(r['start'],16),int(r['end'],16),f['address']) for f in idx for r in (f.get('body') or {}).get('ranges') or []]
def owner(a):
    for s,e,n in rng:
        if s<=a<=e: return n
    return '?'
import sys
T=int(sys.argv[1],16)
for m in re.finditer(rb'\xe8',d):
    i=m.start()
    if i+5>len(d): break
    if i+0x10000+5+struct.unpack_from('<i',d,i+1)[0]!=T: continue
    a=i+0x10000
    for back in range(48,4,-1):
        ins=list(md.disasm(d[i-back:i+5],a-back))
        if ins and ins[-1].address==a: break
    regs={}
    for x in ins[:-1]:
        if x.mnemonic in('mov','xor','lea') :
            dst=x.op_str.split(',')[0]
            if dst in('edx','ebx'):
                src=x.op_str.split(', ')[1] if x.mnemonic!='xor' else '0'
                regs[dst]=src
    print(hex(a), owner(a), 'frame', regs.get('edx','?'), 'chunk', regs.get('ebx','?'))
