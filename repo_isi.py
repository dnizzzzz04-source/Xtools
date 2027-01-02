#!/usr/bin/env python3
"""Tampilkan seluruh isi repositori GitHub publik.

python repo_isi.py pemilik/nama                 daftar semua folder dan file
python repo_isi.py pemilik/nama --kode          daftar + isi semua file teks
python repo_isi.py pemilik/nama --baca README.md
python repo_isi.py pemilik/nama --kode --simpan isi.txt
python repo_isi.py pemilik/nama --unduh folder  ekstrak semua file
python repo_isi.py pemilik/nama --zip repo.zip  simpan ZIP-nya
Tambahkan --cabang NAMA untuk cabang selain bawaan.
"""
import argparse
import io
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

MAX_SHOW = 300_000  # file teks di atas ukuran ini tidak dicetak


def repo_name(text):
    match = re.search(r"(?:github\.com[/:])?([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", text.strip())
    if not match:
        raise SystemExit("Tulis repo sebagai pemilik/nama atau tautan GitHub-nya.")
    return f"{match[1]}/{match[2]}"


def download(repo, branch, target):
    ref = f"refs/heads/{urllib.parse.quote(branch)}" if branch else "HEAD"
    request = urllib.request.Request(f"https://github.com/{repo}/archive/{ref}.zip", headers={"User-Agent": "XTools"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            shutil.copyfileobj(response, target)
    except urllib.error.HTTPError as error:
        reason = "Repo atau cabang tidak ditemukan (atau privat/kosong)." if error.code == 404 else f"GitHub HTTP {error.code}"
        raise SystemExit(reason)
    except urllib.error.URLError as error:
        raise SystemExit(f"Gagal terhubung: {error.reason}")


def entries(archive):
    """(path tanpa folder pembungkus ZIP, info) untuk setiap folder dan file."""
    result = []
    for info in archive.infolist():
        path = info.filename.split("/", 1)[1] if "/" in info.filename else ""
        if path:
            result.append((path.rstrip("/"), info))
    return sorted(result, key=lambda item: item[0].lower().split("/"))


def text_of(archive, info):
    if info.file_size > MAX_SHOW:
        return None
    data = archive.read(info)
    return None if b"\0" in data[:4000] else data.decode("utf-8", errors="replace")


def size(n):
    return f"{n / 1_048_576:.1f} MB" if n >= 1_048_576 else f"{(n + 1023) // 1024} KB"


def show(archive, out, with_code):
    items = entries(archive)
    files = [i for _, i in items if not i.is_dir()]
    for path, info in items:
        depth = path.count("/")
        name = path.rsplit("/", 1)[-1]
        print("    " * depth + (f"[{name}/]" if info.is_dir() else f"{name}  ({size(info.file_size)})"), file=out)
    print(f"\n{len(items) - len(files)} folder, {len(files)} file, total {size(sum(i.file_size for i in files))}", file=out)
    if with_code:
        for path, info in items:
            if info.is_dir():
                continue
            content = text_of(archive, info)
            print(f"\n===== {path} =====", file=out)
            print("(file biner atau terlalu besar)" if content is None else content, file=out)


def extract(archive, folder):
    root = os.path.realpath(folder)
    count = 0
    for path, info in entries(archive):
        target = os.path.realpath(os.path.join(root, path))
        if not target.startswith(root + os.sep):  # tolak path yang keluar dari folder tujuan
            continue
        if info.is_dir():
            os.makedirs(target, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with archive.open(info) as source, open(target, "wb") as file:
                shutil.copyfileobj(source, file)
            count += 1
    print(f"{count} file diekstrak ke {root}")


def main():
    parser = argparse.ArgumentParser(description="Tampilkan seluruh isi repositori GitHub")
    parser.add_argument("repo")
    parser.add_argument("--cabang", default="")
    parser.add_argument("--kode", action="store_true", help="cetak isi semua file teks")
    parser.add_argument("--baca", help="cetak satu file")
    parser.add_argument("--simpan", help="tulis tampilan ke file teks")
    parser.add_argument("--unduh", help="ekstrak semua file ke folder ini")
    parser.add_argument("--zip", help="simpan ZIP repo")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    with tempfile.TemporaryFile() as temp:
        download(repo_name(args.repo), args.cabang, temp)
        if args.zip:
            temp.seek(0)
            with open(args.zip, "wb") as file:
                shutil.copyfileobj(temp, file)
        with zipfile.ZipFile(temp) as archive:
            if args.unduh:
                extract(archive, args.unduh)
            elif args.baca:
                found = [i for p, i in entries(archive) if p == args.baca.strip("/") and not i.is_dir()]
                if not found:
                    raise SystemExit("File tidak ada di repo ini.")
                content = text_of(archive, found[0])
                print("(file biner atau terlalu besar)" if content is None else content)
            else:
                out = open(args.simpan, "w", encoding="utf-8") if args.simpan else sys.stdout
                try:
                    show(archive, out, args.kode)
                finally:
                    if args.simpan:
                        out.close()
                        print(f"Tersimpan di {args.simpan}")


if __name__ == "__main__":
    main()
