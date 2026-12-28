# Reverse-engineering helpers

Small scripts for reading `.shots/hdm-fixed.bin` (HDM.EXE, file offset 0 is address `0x10000`). They need capstone; make a venv outside the repo and run them with `-I`:

```bash
python3 -m venv /tmp/hdm-venv && /tmp/hdm-venv/bin/pip install capstone
```

| Script | Use |
| --- | --- |
| `load_le.py EXE OUT` | Write the flat image with fixups applied. It rebuilds `.shots/hdm-fixed.bin` and made `.shots/hdm-no.bin` from the Norwegian 1.3 `HDM.EXE`. |
| `dis.py START END` | Disassemble an address range. Start on an instruction boundary, or capstone stops early. |
| `find.py DISP` | Every instruction with that 4-byte displacement, such as `0x15d`. One-byte displacements (under 0x80) need `sweep.py`. |
| `sweep.py START END REGEX` | Disassemble a range and print instructions that match a regex. |
| `refs.py ADDR[,ADDR] [REGEX]` | Instructions that use an absolute address. |
| `callers2.py ADDR...` | Direct `call` sites of a function. |
| `curcalls.py ADDR` | Call sites of a function with the EDX and EBX values set just before. |
| `pushes.py FILE` | Stack pushes before each call listed in FILE (the output of `callers2.py`). |
| `owner.py INDEX ADDR...` | The Ghidra function that contains each address, from `.shots/decomp/decompile-index.json`. |

`.shots/decomp/functions/0x*.c` is Ghidra's pseudocode for every function, written by `rea decompile-all`. To redo it:

```bash
GHIDRA_INSTALL_DIR=$HOME/Applications/ghidra_12.1.2_PUBLIC JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home npx -y rea-agents@6.8.0 decompile-all .shots/hdm-fixed.bin --output .shots/decomp --target-format raw-binary --architecture x86 --entry-point 0x10000 --provider ghidra
```

Ghidra does not mark every function; many addresses fall outside its list, so read those with `dis.py`.
