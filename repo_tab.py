#!/usr/bin/env python3
"""Releases, Actions, dan Issues sebuah repo GitHub.

python repo_tab.py pemilik/nama releases
python repo_tab.py pemilik/nama actions
python repo_tab.py pemilik/nama issues
python repo_tab.py pemilik/nama unduh ID_RUN [--folder hasil]

Unduh hasil build butuh token di variabel GITHUB_TOKEN. Hanya run yang centang (success) bisa diunduh.
"""
import argparse
import json
import os
import re
import shutil
import urllib.error
import urllib.request

API = "https://api.github.com/repos/"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def headers():
    result = {"Accept": "application/vnd.github+json", "User-Agent": "XTools"}
    if os.environ.get("GITHUB_TOKEN"):
        result["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    return result


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers()), timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise SystemExit({401: "Token salah atau kedaluwarsa.", 403: "Batas permintaan tercapai; pakai token.",
                          404: "Tidak ditemukan.", 410: "Fitur ini dimatikan di repo."}.get(error.code, f"GitHub HTTP {error.code}"))
    except urllib.error.URLError as error:
        raise SystemExit(f"Gagal terhubung: {error.reason}")


def icon(run):
    if run["status"] != "completed":
        return "⏳"
    return {"success": "✅", "failure": "❌"}.get(run["conclusion"], "⚪")


def releases(repo):
    items = get(f"{API}{repo}/releases?per_page=30")
    for r in items:
        print(f"📦 {r['name'] or r['tag_name']}  [{r['tag_name']}]  {(r['published_at'] or '')[:10]}")
        for a in r["assets"]:
            print(f"     {a['name']}  {a['browser_download_url']}")
    if not items:
        print("Belum ada rilis.")


def actions(repo):
    runs = get(f"{API}{repo}/actions/runs?per_page=30")["workflow_runs"]
    for run in runs:
        print(f"{icon(run)} {run['id']}  {run['name']} #{run['run_number']}  {run['display_title']}  {run['created_at'][:10]}")
    if not runs:
        print("Belum ada workflow.")


def issues(repo):
    items = [i for i in get(f"{API}{repo}/issues?state=all&per_page=50") if "pull_request" not in i]
    for i in items:
        print(f"{'🟢' if i['state'] == 'open' else '🟣'} #{i['number']} {i['title']}  ({i['user']['login']}, 💬 {i['comments']})")
    if not items:
        print("Belum ada issue.")


def artifact_location(url):
    """Alamat unduhan sementara. Token tidak diteruskan ke alamat tersebut."""
    try:
        urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url, headers=headers()), timeout=30)
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            return error.headers["Location"]
        raise SystemExit("File sudah kedaluwarsa." if error.code == 410 else f"Token ditolak (HTTP {error.code}).")
    raise SystemExit("GitHub tidak memberi alamat unduhan.")


def download(repo, run_id, folder):
    run = get(f"{API}{repo}/actions/runs/{run_id}")
    if run["status"] != "completed" or run["conclusion"] != "success":
        raise SystemExit(f"{icon(run)} Run ini tidak sukses, jadi tidak bisa diunduh.")
    found = [a for a in get(f"{API}{repo}/actions/runs/{run_id}/artifacts")["artifacts"] if not a["expired"]]
    if not found:
        raise SystemExit("Tidak ada file hasil build. Cek releases.")
    if not os.environ.get("GITHUB_TOKEN"):
        raise SystemExit("Isi GITHUB_TOKEN dulu untuk mengunduh.")
    os.makedirs(folder, exist_ok=True)
    for a in found:
        target = os.path.join(folder, re.sub(r'[\\/:*?"<>|]', "_", a["name"]) + ".zip")
        with urllib.request.urlopen(artifact_location(a["archive_download_url"]), timeout=120) as source, open(target, "wb") as file:
            shutil.copyfileobj(source, file)
        print("Tersimpan:", target)


def main():
    parser = argparse.ArgumentParser(description="Releases, Actions, dan Issues repo GitHub")
    parser.add_argument("repo")
    parser.add_argument("menu", choices=["releases", "actions", "issues", "unduh"])
    parser.add_argument("run_id", nargs="?")
    parser.add_argument("--folder", default="hasil")
    args = parser.parse_args()
    if args.menu == "unduh":
        if not args.run_id:
            parser.error("unduh butuh ID run (lihat menu actions)")
        download(args.repo, args.run_id, args.folder)
    else:
        {"releases": releases, "actions": actions, "issues": issues}[args.menu](args.repo)


if __name__ == "__main__":
    main()
