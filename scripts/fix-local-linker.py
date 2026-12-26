#!/usr/bin/env python3
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "tools" / "root"
libc = root / "usr" / "lib" / "x86_64-linux-gnu" / "libc.so"
if libc.exists():
    text = libc.read_text(encoding="ascii")
    if "/usr/lib/x86_64-linux-gnu/libc_nonshared.a" in text:
        libc.write_text(
            "/* GNU ld script for the project-local libc. */\n"
            "OUTPUT_FORMAT(elf64-x86-64)\n"
            "GROUP ( libc.so.6 libc_nonshared.a AS_NEEDED ( /lib64/ld-linux-x86-64.so.2 ) )\n",
            encoding="ascii",
        )
        print("fixed_linker=libc.so")
