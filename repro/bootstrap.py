#!/usr/bin/env python3
"""Build a pinned BlocksDS 2.1.0 / Wonderful SDK under this repository (Linux x86_64).
Official archive SHA256 values were read from the official repository indexes
at the time of this release. Does not install system packages or require sudo.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, hashlib, os, platform, shutil, subprocess, tarfile, urllib.request

BASE = Path(__file__).resolve().parent
SDK = BASE/'root/opt/wonderful'
LOCK = BASE/'LOCK.txt'

def digest(path):
    with path.open('rb') as fh:
        return hashlib.file_digest(fh, 'sha256').hexdigest()

def download(row):
    expected, filename, url = row
    dest = BASE/filename
    if not dest.exists() or digest(dest) != expected:
        temporary = dest.with_suffix(dest.suffix+'.tmp')
        with urllib.request.urlopen(url, timeout=90) as fin, temporary.open('wb') as fout:
            shutil.copyfileobj(fin, fout)
        if digest(temporary) != expected:
            temporary.unlink(missing_ok=True)
            raise SystemExit(f'SHA256 mismatch: {filename}')
        temporary.replace(dest)
    print('Verified',filename,flush=True)
    return dest

def valid_member(member):
    # Package metadata is not needed by the compiler.
    if member.name.startswith('.'): return False
    return True

def patch_native(sdk, patchelf):
    loader = sdk/'lib/ld-musl-x86_64.so.1'
    if not loader.exists():
        raise RuntimeError('missing SDK dynamic loader')
    count = 0
    for f in sdk.rglob('*'):
        if f.is_symlink() or not f.is_file() or f.stat().st_mode & 0o111 == 0:
            continue
        with f.open('rb') as fh:
            h=fh.read(20)
        # Native x86_64 ELF only. Never patch ARM libraries or target code.
        if h[:4] != b'\x7fELF' or h[18:20] != b'\x3e\0':
            continue
        interp=subprocess.run([patchelf,'--print-interpreter',str(f)],capture_output=True,text=True)
        if interp.returncode==0 and ('ld-musl-x86_64.so.1' in interp.stdout):
            subprocess.run([patchelf,'--set-interpreter',str(loader),'--set-rpath',str(sdk/'lib'),str(f)],check=True)
            count+=1
    print('Relocated native executables:',count)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--patchelf',default=shutil.which('patchelf') or str(BASE/'patch-bin/bin/patchelf'))
    ap.add_argument('--relocate-only',action='store_true',help='repair paths after moving an extracted SDK')
    args=ap.parse_args()
    if platform.machine() not in ('x86_64','AMD64') or platform.system()!='Linux':
        raise SystemExit('For other hosts, follow the official Wonderful/BlocksDS setup instructions.')
    if not shutil.which(args.patchelf):
        raise SystemExit('patchelf missing: install via your package manager, or use python3 -m pip install --target toolchain/patch-bin patchelf==0.19.3')
    if not args.relocate_only:
        rows=[line.split(maxsplit=2) for line in LOCK.read_text().splitlines() if line and not line.startswith('#')]
        with ThreadPoolExecutor(max_workers=6) as ex:
            archives=list(ex.map(download, rows))
        SDK.mkdir(parents=True,exist_ok=True)
        for archive in archives:
            print('Extracting',archive.name,flush=True)
            with tarfile.open(archive) as t:
                # Python's data filter guards traversal and absolute escaping symlink paths.
                t.extractall(SDK,members=(m for m in t if valid_member(m)),filter='data')
    patch_native(SDK, args.patchelf)
    subprocess.run([str(SDK/'toolchain/gcc-arm-none-eabi/bin/arm-none-eabi-gcc'),'--version'],check=True)
    subprocess.run([str(SDK/'thirdparty/blocksds/core/tools/ndstool/ndstool'),'-V'],check=True)

if __name__=='__main__': main()
