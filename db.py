"""Riwayat data di server.

Jika GITHUB_TOKEN dan GITHUB_REPO ada di secrets, data disimpan di file riwayat.json pada repo itu.
Jika tidak, data disimpan di riwayat.json di folder aplikasi (untuk komputer atau server sendiri).
Setiap simpan menambah satu data, data lama tidak pernah ditimpa.
"""
import base64
import json
import os
from datetime import datetime, timedelta, timezone

import requests

WIB = timezone(timedelta(hours=7))
FILE = "riwayat.json"


class Riwayat:
    def __init__(self, repo="", token="", path=FILE):
        self.api = "https://api.github.com/repos/" + repo if repo and token else ""
        self.path = path
        self.headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}

    @property
    def online(self):
        return bool(self.api)

    def _baca(self):
        """Kembalikan (daftar data dari yang terlama, sha file di GitHub atau None)."""
        if not self.online:
            if not os.path.exists(self.path):
                return [], None
            with open(self.path, encoding="utf-8") as f:
                return json.load(f), None
        url = self.api + "/contents/" + FILE
        r = requests.get(url, headers=self.headers, timeout=15)
        if r.status_code == 404:   # file belum ada; pastikan repo dan token benar
            requests.get(self.api, headers=self.headers, timeout=15).raise_for_status()
            return [], None
        r.raise_for_status()
        info = r.json()
        if info.get("content"):
            raw = base64.b64decode(info["content"])
        else:                      # file di atas 1 MB diambil sebagai isi mentah
            besar = requests.get(url, headers={**self.headers, "Accept": "application/vnd.github.raw+json"}, timeout=30)
            besar.raise_for_status()
            raw = besar.content
        return json.loads(raw), info["sha"]

    def simpan(self, periode, catatan, isian):
        row = {"periode": periode, "catatan": catatan,
               "waktu": datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S"), "isian": isian}
        for coba in range(3):
            rows, sha = self._baca()
            teks = json.dumps(rows + [row], indent=1)
            if not self.online:
                with open(self.path + ".tmp", "w", encoding="utf-8") as f:
                    f.write(teks)
                os.replace(self.path + ".tmp", self.path)
                return
            body = {"message": "Simpan data " + periode, "content": base64.b64encode(teks.encode()).decode()}
            if sha:
                body["sha"] = sha
            r = requests.put(self.api + "/contents/" + FILE, json=body, headers=self.headers, timeout=30)
            if r.status_code == 409 and coba < 2:   # ada simpanan lain bersamaan: baca ulang
                continue
            r.raise_for_status()
            return

    def semua(self):
        """Semua riwayat, yang terbaru di depan."""
        return self._baca()[0][::-1]
