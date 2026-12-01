"""Receive code updates over the radio, checked and reversible.

Files arrive in small numbered pieces into /ota/<n>.new while the car drives in limp.
Nothing running is touched until commit: the motor is braked first, every file's
SHA-256 and syntax are checked, the old files are kept, then the car restarts.
main.py (the launcher, never updated by radio) puts the old files back if the new
code fails.
"""

import binascii
import hashlib
import json
import os

CHUNK = 96
MAX_FILE = 32768
MAX_FILES = 12
DIR = "/ota"
PENDING = DIR + "/pending.json"


def allowed(path):
    if path == "/app.py":
        return True
    if not (path.startswith("/Common/") and path.endswith(".py")):
        return False
    name = path[8:-3]
    return 0 < len(name) < 32 and all(c.isalpha() or c.isdigit() or c == "_" for c in name)


def _exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def _space(root):
    if not hasattr(os, "statvfs"):
        return 1 << 30                 # host tests
    st = os.statvfs(root + "/")
    return st[0] * st[3]


class Updater:
    def __init__(self, root=""):
        self.root = root
        self.active = False
        self._files = []
        self._f = None
        self._next = 0
        self._got = 0
        self._hash = None
        if not _exists(root + DIR):
            os.mkdir(root + DIR)

    def _new(self, n):
        return "%s%s/%d.new" % (self.root, DIR, n)

    def abort(self):
        if self._f:
            self._f.close()
            self._f = None
        for n in range(MAX_FILES):
            _remove(self._new(n))
        self._files = []
        self._next = self._got = 0
        self.active = False

    def handle(self, data):
        """One packet: B, F+json, C+file+seq(2)+data, E or Z. Returns a reply dict."""
        op = chr(data[0]) if data else "?"
        try:
            if op == "B":
                if _exists(self.root + PENDING):
                    raise ValueError("last update still on trial")
                self.abort()
                self.active = True
                return {"op": op, "ok": 1}
            if not self.active:
                return {"op": op, "ok": 0, "err": "no update open"}
            if op == "Z":
                self.abort()
                return {"op": op, "ok": 1}
            if op == "F":
                return self._begin_file(json.loads(bytes(data[1:]).decode()))
            if op == "C":
                return self._piece(data[1], data[2] | data[3] << 8, data[4:])
            if op == "E":
                if self._f or not self._files:
                    raise ValueError("incomplete")
                return {"op": op, "ok": 1, "commit": 1}
            raise ValueError("unknown packet")
        except Exception as error:
            if op != "B":
                self.abort()
            return {"op": op, "ok": 0, "err": str(error)[:40]}

    def _begin_file(self, info):
        n = len(self._files)
        path, size, sha = info["p"], int(info["s"]), info["h"]
        if self._f:
            if self._next == 0 and self._files[-1]["path"] == path:
                return {"op": "F", "ok": 1, "n": n - 1}      # repeated packet
            raise ValueError("file still open")
        if n >= MAX_FILES or not allowed(path):
            raise ValueError("path not allowed")
        if any(x["path"] == path for x in self._files):
            raise ValueError("file sent twice")
        if not 0 < size <= MAX_FILE or _space(self.root) < size * 3 + 16384:
            raise ValueError("size or space")
        self._files.append({"path": path, "size": size, "sha": sha})
        self._f = open(self._new(n), "wb")
        self._hash = hashlib.sha256()
        self._got = self._next = 0
        return {"op": "F", "ok": 1, "n": n}

    def _piece(self, n, seq, part):
        if n != len(self._files) - 1:
            raise ValueError("wrong file")
        if seq == self._next and self._f:
            info = self._files[-1]
            if len(part) != min(CHUNK, info["size"] - self._got):
                raise ValueError("bad piece size")
            self._f.write(part)
            self._hash.update(part)
            self._got += len(part)
            self._next += 1
            if self._got == info["size"]:
                self._f.close()
                self._f = None
                if binascii.hexlify(self._hash.digest()).decode() != info["sha"]:
                    raise ValueError("checksum")
        return {"op": "C", "ok": 1, "n": n, "next": self._next}

    def check(self, feed=lambda: None):
        """Motor must be braked first: re-read every file, check SHA-256 and syntax."""
        for n, info in enumerate(self._files):
            feed()
            with open(self._new(n), "rb") as f:
                src = f.read()
            if binascii.hexlify(hashlib.sha256(src).digest()).decode() != info["sha"]:
                raise ValueError("checksum " + info["path"])
            compile(src.decode(), info["path"], "exec")

    def install(self, resume_mode, feed=lambda: None):
        """Swap the files in. The journal is written first, so a half swap can be undone."""
        files = []
        for n, info in enumerate(self._files):
            files.append({"path": info["path"], "n": n, "had": _exists(self.root + info["path"])})
        for item in files:
            feed()
            bak = "%s%s/%d.bak" % (self.root, DIR, item["n"])
            _remove(bak)
            if item["had"]:
                with open(self.root + item["path"], "rb") as a, open(bak, "wb") as b:
                    while True:
                        d = a.read(512)
                        if not d:
                            break
                        b.write(d)
        with open(self.root + PENDING + ".t", "w") as f:
            json.dump({"tries": 0, "mode": resume_mode, "files": files}, f)
        os.rename(self.root + PENDING + ".t", self.root + PENDING)
        for item in files:
            feed()
            _remove(self.root + item["path"])
            os.rename(self._new(item["n"]), self.root + item["path"])
        self._files = []
        self.active = False


def confirm(root=""):
    """Call after the new code has run well: keep it."""
    if not _exists(root + PENDING):
        return False
    os.remove(root + PENDING)
    for n in range(MAX_FILES):
        _remove("%s%s/%d.bak" % (root, DIR, n))
    return True
