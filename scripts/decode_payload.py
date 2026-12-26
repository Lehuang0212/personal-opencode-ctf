#!/usr/bin/env python3
import argparse
import hashlib
import json
from pathlib import Path
from Crypto.Cipher import AES

parser = argparse.ArgumentParser(description="恢复被 Windows 防护拦截、经 AES-GCM 封装的 CTF payload")
parser.add_argument("payload", help=".enc 文件")
parser.add_argument("output", help="恢复后的文件路径")
args = parser.parse_args()
payload = Path(args.payload)
metadata = json.loads(Path(str(payload) + ".json").read_text(encoding="utf-8"))
raw = payload.read_bytes()
cipher = AES.new(bytes.fromhex(metadata["key_hex"]), AES.MODE_GCM, nonce=raw[:12])
plain = cipher.decrypt_and_verify(raw[28:], raw[12:28])
assert metadata["algorithm"] == "AES-256-GCM"
assert hashlib.sha256(plain).hexdigest() == metadata["sha256"]
output = Path(args.output)
output.write_bytes(plain)
print(f"restored {output} ({len(plain)} bytes), sha256 verified")
