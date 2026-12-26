#!/usr/bin/env bash
CTF_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export CTF_ROOT CTF_WORKSPACE="$CTF_ROOT"
export CTF_RAG_PYTHON="$CTF_ROOT/.venv/bin/python"
export CTF_RAG_ROOT="$CTF_ROOT"
export CTF_RAG_KB_ROOT="$CTF_ROOT/knowledge"
export PATH="$CTF_ROOT/tools/bin:$CTF_ROOT/tools/root/usr/bin:$CTF_ROOT/tools/root/usr/sbin:$CTF_ROOT/tools/root/bin:$CTF_ROOT/.venv/bin:$PATH"
export LD_LIBRARY_PATH="$CTF_ROOT/tools/root/usr/lib/x86_64-linux-gnu:$CTF_ROOT/tools/root/usr/lib/x86_64-linux-gnu/pulseaudio:$CTF_ROOT/tools/root/usr/lib/x86_64-linux-gnu/blas:$CTF_ROOT/tools/root/usr/lib/x86_64-linux-gnu/lapack:$CTF_ROOT/tools/root/usr/lib:$CTF_ROOT/tools/root/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PERL5LIB="$CTF_ROOT/tools/root/usr/share/perl5${PERL5LIB:+:$PERL5LIB}"
export RUBYLIB="$CTF_ROOT/tools/root/usr/lib/ruby/vendor_ruby:$CTF_ROOT/tools/root/usr/lib/ruby/3.3.0:$CTF_ROOT/tools/root/usr/lib/x86_64-linux-gnu/ruby/3.3.0"
export GEM_HOME="$CTF_ROOT/tools/gems" GEM_PATH="$CTF_ROOT/tools/gems:$CTF_ROOT/tools/root/var/lib/gems/3.3.0"
export MAGIC="$CTF_ROOT/tools/root/usr/share/misc/magic.mgc"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
