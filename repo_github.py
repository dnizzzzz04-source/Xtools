#!/usr/bin/env python3
"""Daftar repositori GitHub: populer, terbaru, baru diperbarui, atau hasil pencarian.

Contoh:
  python repo_github.py
  python repo_github.py --urut terbaru
  python repo_github.py --cari telegram --html repo.html --json repo.json
Token (opsional, menaikkan batas permintaan): set variabel GITHUB_TOKEN.
"""
import argparse
import datetime
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request


def days_ago(days):
    return (datetime.date.today() - datetime.timedelta(days=days)).isoformat()


def address(keyword, order, page, count):
    exact = re.match(r"^([\w.-]+)/([\w.-]+)$", keyword)
    word = f"{exact[2]} in:name user:{exact[1]}" if exact else keyword
    if order == "terbaru":
        query = f"{word} created:>{days_ago(365)}" if word else f"created:>{days_ago(3)} stars:>=5"
    else:
        query = word or ("stars:>1000" if order == "populer" else "stars:>100")
    sort = "stars" if order == "populer" else "updated"
    params = {"q": query, "sort": sort, "order": "desc", "per_page": count, "page": page}
    return "https://api.github.com/search/repositories?" + urllib.parse.urlencode(params)


def fetch(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "XTools"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            raise SystemExit("Batas permintaan GitHub tercapai. Tunggu sekitar 1 menit.")
        raise SystemExit(f"GitHub HTTP {error.code}")
    except urllib.error.URLError as error:
        raise SystemExit(f"Gagal terhubung: {error.reason}")


def repositories(keyword="", order="populer", page=1, count=20):
    items = fetch(address(keyword, order, page, count))["items"]
    if order == "terbaru":
        items.sort(key=lambda r: r["created_at"], reverse=True)
    return [{
        "nama": r["full_name"], "deskripsi": r.get("description") or "Tanpa deskripsi",
        "bintang": r["stargazers_count"], "fork": r["forks_count"], "bahasa": r.get("language") or "-",
        "dibuat": r["created_at"][:10], "diperbarui": (r.get("pushed_at") or "")[:10],
        "link": r["html_url"], "avatar": r["owner"]["avatar_url"],
        "zip": f"{r['html_url']}/archive/refs/heads/{r.get('default_branch', 'main')}.zip",
    } for r in items]


def to_html(repos):
    e = html.escape
    cards = "".join(
        f"<div class=card><img src='{e(r['avatar'])}' alt=''><h3>{e(r['nama'])}</h3><p>{e(r['deskripsi'])}</p>"
        f"<small>⭐ {r['bintang']} · 🍴 {r['fork']} · {e(r['bahasa'])} · dibuat {r['dibuat']}</small><br>"
        f"<a href='{e(r['link'])}'>Buka</a> <a href='{e(r['zip'])}'>Unduh ZIP</a></div>" for r in repos)
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>Repositori GitHub</title><style>body{background:#0f0a1c;color:#fff;font-family:sans-serif;padding:12px}"
            ".card{background:#221840;border:1px solid #4c3a80;border-radius:18px;padding:16px;margin:12px auto;max-width:620px}"
            "img{width:44px;height:44px;border-radius:50%}a{color:#c4b5fd;margin-right:14px}</style>" + cards)


def main():
    parser = argparse.ArgumentParser(description="Daftar repositori GitHub")
    parser.add_argument("--urut", choices=["populer", "terbaru", "update"], default="populer")
    parser.add_argument("--cari", default="", help="kata kunci atau pemilik/nama")
    parser.add_argument("--halaman", type=int, default=1)
    parser.add_argument("--jumlah", type=int, default=20)
    parser.add_argument("--json", help="simpan hasil ke file JSON")
    parser.add_argument("--html", help="simpan sebagai halaman kartu")
    args = parser.parse_args()
    repos = repositories(args.cari.strip(), args.urut, args.halaman, args.jumlah)
    if not repos:
        print("Tidak ada hasil.")
    for number, r in enumerate(repos, 1):
        print(f"{number:2}. {r['nama']}  ⭐{r['bintang']}  [{r['bahasa']}]\n    {r['deskripsi'][:90]}\n    {r['link']}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as file:
            json.dump(repos, file, ensure_ascii=False, indent=2)
    if args.html:
        with open(args.html, "w", encoding="utf-8") as file:
            file.write(to_html(repos))


if __name__ == "__main__":
    main()
