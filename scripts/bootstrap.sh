#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p runtime tools/archives tools/root
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv --without-pip .venv
fi
if [[ ! -x .venv/bin/pip ]]; then
  curl -fsSL https://bootstrap.pypa.io/get-pip.py -o runtime/get-pip.py
  .venv/bin/python runtime/get-pip.py
fi
.venv/bin/python -m pip install --index-url https://download.pytorch.org/whl/cpu torch
.venv/bin/python -m pip install -r requirements.txt
mkdir -p tools/archives tools/root runtime/apt-cache/archives/partial
apt-get -y -o Debug::NoLocking=1 \
  -o Dir::Cache="$ROOT/runtime/apt-cache" \
  -o Dir::Cache::archives="$ROOT/tools/archives" \
  --download-only install \
  file libmagic1t64 binutils xxd jq unzip zip p7zip-full gdb gdbserver socat \
  binwalk foremost libimage-exiftool-perl tshark upx-ucl nmap ffuf gobuster \
  sqlmap steghide zbar-tools qrencode ffmpeg imagemagick default-jre-headless \
  radare2 ghidra jadx apktool ruby ruby-rubygems ruby-dev build-essential qemu-system-x86 python3.13-dev
for package in tools/archives/*.deb; do
  dpkg-deb -x "$package" tools/root
done
python3 scripts/fix-local-links.py
python3 scripts/fix-local-linker.py
for firmware in tools/root/usr/share/seabios/*; do
  ln -sfn "../seabios/$(basename "$firmware")" "tools/root/usr/share/qemu/$(basename "$firmware")"
done
source scripts/env.sh
mkdir -p tools/gems
ruby tools/root/usr/bin/gem install --env-shebang --no-document --install-dir tools/gems --bindir tools/gems/bin one_gadget seccomp-tools zsteg
chmod +x ctf scripts/*.sh tools/bin/*
./ctf rag build
./ctf doctor --write
