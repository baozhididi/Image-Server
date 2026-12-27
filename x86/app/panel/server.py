#!/usr/bin/env python3
import json
import mimetypes
import os
import re
import shutil
import socket
import socketserver
import struct
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONF = {
    "bind": "0.0.0.0",
    "gallery_port": 28577,
    "panel_port": 28578,
    "gallery": "",
    "trash": "",
    "public_domain": "",
    "socket": "",
    "prefix": "",
    "app_version": "",
}

for key, env in (("bind", "IMG_PANEL_BIND"), ("gallery_port", "IMG_GALLERY_PORT"),
                 ("panel_port", "IMG_PANEL_PORT"), ("gallery", "GALLERY_DIR"),
                 ("trash", "TRASH_DIR"), ("public_domain", "IMG_PUBLIC_DOMAIN"),
                 ("socket", "IMG_PANEL_SOCKET"), ("prefix", "IMG_GATEWAY_PREFIX"),
                 ("app_version", "APP_VERSION")):
    if os.environ.get(env):
        CONF[key] = os.environ[env]

CONF["gallery_port"] = int(CONF["gallery_port"])
CONF["panel_port"] = int(CONF["panel_port"])
if not CONF["gallery"]:
    CONF["gallery"] = os.path.join(BASE_DIR, "Image")
if not CONF["trash"]:
    CONF["trash"] = os.path.join(os.path.dirname(CONF["gallery"].rstrip("/")), "trash")

IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico", ".heic", ".avif"}


def _load_domain():
    d = CONF.get("public_domain") or ""
    if d:
        return d if re.match(r"^https?://", d) else "https://" + d
    try:
        with open(os.path.join(os.path.dirname(CONF["gallery"].rstrip("/")), "settings.json"),
                  encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st, dict) and st.get("public_url"):
            return str(st["public_url"]).rstrip("/")
    except (OSError, ValueError):
        pass
    return ""


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("223.5.5.5", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def safe_name(name):
    name = (name or "").replace("\\", "/").strip()
    parts = [p for p in name.split("/") if p not in ("", ".", "..")]
    if not parts:
        return ""
    if any(p.startswith(".") for p in parts):
        return ""
    return "/".join(parts)


def image_size(path):
    try:
        with open(path, "rb") as f:
            head = f.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                w, h = struct.unpack(">II", head[16:24])
                return [w, h]
            if head[:6] in (b"GIF87a", b"GIF89a"):
                w, h = struct.unpack("<HH", head[6:10])
                return [w, h]
            if head[:2] == b"BM":
                w, h = struct.unpack("<ii", head[18:26])
                return [abs(w), abs(h)]
            if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
                f.seek(12)
                chunk = f.read(18)
                if chunk[:4] == b"VP8 " and chunk[12:14] == b"\x9d\x01\x2a":
                    w, h = struct.unpack("<HH", chunk[14:18])
                    return [w & 0x3FFF, h & 0x3FFF]
                if chunk[:4] == b"VP8L":
                    b = chunk[13:17]
                    if len(b) == 4:
                        v = int.from_bytes(b, "little")
                        return [(v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1]
                if chunk[:4] == b"VP8X":
                    w = int.from_bytes(chunk[12:15], "little") + 1
                    h = int.from_bytes(chunk[15:18], "little") + 1
                    return [w, h]
                return None
            if head[:2] == b"\xff\xd8":
                f.seek(2)
                while True:
                    b = f.read(1)
                    if not b:
                        return None
                    if b != b"\xff":
                        continue
                    marker = f.read(1)
                    while marker == b"\xff":
                        marker = f.read(1)
                    if marker in (b"\xd8", b"\xd9"):
                        continue
                    seg = f.read(2)
                    if len(seg) < 2:
                        return None
                    n = struct.unpack(">H", seg)[0]
                    if marker[0] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        data = f.read(5)
                        h, w = struct.unpack(">HH", data[1:5])
                        return [w, h]
                    f.seek(n - 2, 1)
    except Exception:
        return None
    return None


def list_files():
    root = CONF["gallery"]
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fn in filenames:
            if fn.startswith("."):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            try:
                st = os.stat(full)
            except OSError:
                continue
            ext = os.path.splitext(fn)[1].lower()
            out.append({
                "name": rel,
                "size": st.st_size,
                "mtime": int(st.st_mtime),
                "ext": ext,
                "is_img": ext in IMG_EXT,
                "dim": image_size(full) if ext in IMG_EXT and ext != ".svg" else None,
            })
    out.sort(key=lambda x: x["mtime"], reverse=True)
    return out


def list_trash():
    root = CONF["trash"]
    out = []
    try:
        names = os.listdir(root)
    except OSError:
        return out
    for fn in names:
        if fn.startswith("."):
            continue
        full = os.path.join(root, fn)
        try:
            st = os.stat(full)
        except OSError:
            continue
        if not os.path.isfile(full):
            continue
        shown = fn.split("__", 1)[1] if "__" in fn else fn
        out.append({"name": fn, "label": shown, "size": st.st_size, "mtime": int(st.st_mtime)})
    out.sort(key=lambda x: x["mtime"], reverse=True)
    return out


def keep_owner(path):
    try:
        st = os.stat(CONF["gallery"])
        os.chown(path, st.st_uid, st.st_gid)
    except OSError:
        pass


def trash_move(src, base):
    os.makedirs(CONF["trash"], exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = os.path.join(CONF["trash"], f"{stamp}__{base}")
    i = 1
    while os.path.exists(dst):
        dst = os.path.join(CONF["trash"], f"{stamp}-{i}__{base}")
        i += 1
    shutil.move(src, dst)
    return os.path.basename(dst)


def parse_multipart(body, boundary):
    out = []
    sep = b"--" + boundary
    for part in body.split(sep):
        if not part or part in (b"--", b"--\r\n", b"\r\n"):
            continue
        if part.startswith(b"\r\n"):
            part = part[2:]
        head, _, data = part.partition(b"\r\n\r\n")
        if not _:
            continue
        if data.endswith(b"\r\n"):
            data = data[:-2]
        m = re.search(rb'filename="([^"]*)"', head)
        if not m:
            continue
        name = m.group(1).decode("utf-8", "replace")
        name = urllib.parse.unquote(name)
        if name:
            out.append((name, data))
    return out


class Base(BaseHTTPRequestHandler):
    server_version = "image-server/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        raw = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(raw)
        except BrokenPipeError:
            pass

    def _json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}


class PanelHandler(Base):
    def _path(self):
        path = urlparse(self.path).path
        pre = (CONF.get("prefix") or "").rstrip("/")
        if pre and path.startswith(pre):
            path = path[len(pre):] or "/"
        return path

    def _file(self, name):
        with open(os.path.join(BASE_DIR, name), "rb") as f:
            raw = f.read()
        base = (CONF.get("prefix") or "").rstrip("/")
        raw = raw.replace(b"__BASE__", base.encode())
        return self._send(200, raw, "text/html; charset=utf-8")

    def do_GET(self):
        u = urlparse(self.path)
        path = self._path()
        q = parse_qs(u.query)
        if path == "/":
            return self._file("index.html")
        if path in ("/trash", "/trash/"):
            return self._file("trash.html")
        if path in ("/settings", "/settings/"):
            return self._file("settings.html")
        if path in ("/logo.png", "/favicon.ico", "/apple-touch-icon.png"):
            with open(os.path.join(BASE_DIR, "logo.png"), "rb") as f:
                return self._send(200, f.read(), "image/png",
                                  headers={"Cache-Control": "public, max-age=604800"})
        if path == "/api/list":
            files = list_files()
            total = sum(f["size"] for f in files)
            trash_items = list_trash()
            trash_total = sum(x["size"] for x in trash_items)
            dom = _load_domain()
            lan = f"http://{lan_ip()}:{CONF['gallery_port']}"
            readable = os.path.isdir(CONF["gallery"]) and os.access(CONF["gallery"], os.R_OK | os.X_OK)
            return self._send(200, {"files": files, "count": len(files), "total": total,
                                    "gallery_readable": readable,
                                    "public_base": dom or lan, "lan_base": lan,
                                    "trash_count": len(trash_items),
                                    "trash_total": trash_total,
                                    "public_configured": bool(dom),
                                    "public_domain": dom,
                                    "gallery_port": CONF["gallery_port"],
                                    "gallery_name": os.path.basename(CONF["gallery"].rstrip("/")),
                                    "app_version": CONF.get("app_version") or "",
                                    "gallery": CONF["gallery"]})
        if path == "/api/img":
            name = safe_name((q.get("name") or [""])[0])
            full = os.path.join(CONF["gallery"], name)
            if not name or not os.path.isfile(full):
                return self._send(404, {"error": "not found"})
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            with open(full, "rb") as f:
                data = f.read()
            return self._send(200, data, ctype, headers={"Cache-Control": "public, max-age=600"})
        if path == "/api/trash/list":
            items = list_trash()
            total = sum(x["size"] for x in items)
            return self._send(200, {"items": items, "count": len(items), "total": total})
        if path == "/api/trash/img":
            fn = safe_name((q.get("name") or [""])[0])
            if not fn or "/" in fn:
                return self._send(404, {"error": "not found"})
            full = os.path.join(CONF["trash"], fn)
            if not os.path.isfile(full):
                return self._send(404, {"error": "not found"})
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            with open(full, "rb") as f:
                data = f.read()
            return self._send(200, data, ctype, headers={"Cache-Control": "public, max-age=600"})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        path = self._path()
        if path == "/api/upload":
            ctype = self.headers.get("Content-Type", "")
            m = re.search(r"boundary=([^;]+)", ctype)
            if not m:
                return self._send(400, {"error": "缺少 multipart boundary"})
            boundary = m.group(1).strip('"').encode()
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n)
            saved, skipped = [], []
            for name, data in parse_multipart(body, boundary):
                base = os.path.basename(name)
                if not base or base.startswith(".") or os.path.splitext(base)[1].lower() not in IMG_EXT:
                    skipped.append(name)
                    continue
                dest = os.path.join(CONF["gallery"], base)
                stem, ext = os.path.splitext(base)
                i = 1
                while os.path.exists(dest):
                    dest = os.path.join(CONF["gallery"], f"{stem}-{i}{ext}")
                    i += 1
                with open(dest, "wb") as f:
                    f.write(data)
                keep_owner(dest)
                saved.append(os.path.basename(dest))
            return self._send(200, {"saved": saved, "skipped": skipped})
        body = self._json()
        if path == "/api/rename":
            old = safe_name(body.get("old"))
            new = safe_name(body.get("new"))
            if not old or not new:
                return self._send(400, {"error": "名字不合法"})
            src = os.path.join(CONF["gallery"], old)
            dst = os.path.join(CONF["gallery"], new)
            if not os.path.isfile(src):
                return self._send(404, {"error": "原文件不存在"})
            if os.path.exists(dst):
                return self._send(409, {"error": "目标已存在"})
            os.makedirs(os.path.dirname(dst) or CONF["gallery"], exist_ok=True)
            os.rename(src, dst)
            return self._send(200, {"ok": True, "name": new})
        if path == "/api/delete":
            name = safe_name(body.get("name"))
            if not name:
                return self._send(400, {"error": "名字不合法"})
            src = os.path.join(CONF["gallery"], name)
            if not os.path.isfile(src):
                return self._send(404, {"error": "文件不存在"})
            dst = trash_move(src, os.path.basename(name))
            return self._send(200, {"ok": True, "trashed": dst})
        if path == "/api/delete_many":
            names = body.get("names") or []
            if not isinstance(names, list):
                return self._send(400, {"error": "参数不合法"})
            moved, missing = [], []
            for raw in names:
                name = safe_name(raw)
                if not name:
                    continue
                src = os.path.join(CONF["gallery"], name)
                if not os.path.isfile(src):
                    missing.append(name)
                    continue
                moved.append(trash_move(src, os.path.basename(name)))
            return self._send(200, {"ok": True, "moved": moved, "missing": missing})
        if path == "/api/trash/clear":
            names = body.get("names")
            root = CONF["trash"]
            removed, missing = [], []
            if names is None:
                targets = [x["name"] for x in list_trash()]
            else:
                if not isinstance(names, list):
                    return self._send(400, {"error": "参数不合法"})
                targets = []
                for raw in names:
                    n = safe_name(raw)
                    if n and "/" not in n:
                        targets.append(n)
            for fn in targets:
                full = os.path.join(root, fn)
                if not os.path.isfile(full):
                    missing.append(fn)
                    continue
                try:
                    os.remove(full)
                    removed.append(fn)
                except OSError:
                    missing.append(fn)
            return self._send(200, {"ok": True, "removed": removed, "missing": missing})
        return self._send(404, {"error": "not found"})


class GalleryHandler(Base):
    def _listing(self, rel):
        root = CONF["gallery"]
        full = os.path.join(root, rel) if rel else root
        entries = []
        try:
            names = sorted(os.listdir(full))
        except OSError:
            return None
        for n in names:
            if n.startswith("."):
                continue
            p = os.path.join(full, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            entries.append((n, os.path.isdir(p), st.st_size, st.st_mtime))
        rows = []
        if rel:
            parent = "/".join(rel.split("/")[:-1])
            rows.append(f'<tr><td><a href="/{urllib.parse.quote(parent)}">../</a></td><td></td><td></td></tr>')
        for n, isdir, size, mtime in entries:
            href = "/" + urllib.parse.quote("/".join([p for p in [rel, n] if p]))
            label = n + ("/" if isdir else "")
            stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(mtime))
            rows.append(f'<tr><td><a href="{href}">{label}</a></td>'
                        f'<td>{stamp}</td>'
                        f'<td>{"-" if isdir else size}</td></tr>')
        html = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>Image Server</title>"
                "<style>body{font:14px -apple-system,sans-serif;padding:20px;background:#0d1116;color:#e9eef4}"
                "a{color:#38bdf8;text-decoration:none}a:hover{text-decoration:underline}"
                "table{border-collapse:collapse}td{padding:6px 14px 6px 0}</style></head><body>"
                f"<h3>Index of /{rel}</h3><table>{''.join(rows)}</table></body></html>")
        return html

    def do_GET(self):
        path = urllib.parse.unquote(urlparse(self.path).path)
        rel = safe_name(path)
        if rel is None or path.strip("/") and not rel:
            return self._send(404, {"error": "not found"})
        root = os.path.realpath(CONF["gallery"])
        full = os.path.realpath(os.path.join(root, rel)) if rel else root
        if not (full == root or full.startswith(root + os.sep)):
            return self._send(403, {"error": "forbidden"})
        if os.path.isdir(full):
            html = self._listing(rel)
            if html is None:
                return self._send(403, {"error": "forbidden"})
            return self._send(200, html, "text/html; charset=utf-8")
        if not os.path.isfile(full):
            return self._send(404, {"error": "not found"})
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        try:
            with open(full, "rb") as f:
                data = f.read()
        except OSError:
            return self._send(403, {"error": "forbidden"})
        return self._send(200, data, ctype, headers={
            "Cache-Control": "public, max-age=86400",
            "Access-Control-Allow-Origin": "*",
        })


class ThreadingUnixHTTPServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def get_request(self):
        request, _ = super().get_request()
        return request, ("local", 0)


def main():
    try:
        os.makedirs(CONF["gallery"], exist_ok=True)
    except OSError:
        pass
    try:
        os.makedirs(CONF["trash"], exist_ok=True)
    except OSError:
        pass

    gallery_srv = ThreadingHTTPServer((CONF["bind"], CONF["gallery_port"]), GalleryHandler)
    threading.Thread(target=gallery_srv.serve_forever, daemon=True).start()
    print(f"gallery listening on http://{CONF['bind']}:{CONF['gallery_port']} root={CONF['gallery']}",
          flush=True)

    sock = CONF.get("socket") or ""
    if sock:
        try:
            os.unlink(sock)
        except OSError:
            pass
        unix_srv = ThreadingUnixHTTPServer(sock, PanelHandler)
        try:
            os.chmod(sock, 0o660)
        except OSError:
            pass
        threading.Thread(target=unix_srv.serve_forever, daemon=True).start()
        print(f"panel listening on {sock}", flush=True)

    panel_srv = ThreadingHTTPServer((CONF["bind"], CONF["panel_port"]), PanelHandler)
    print(f"panel listening on http://{CONF['bind']}:{CONF['panel_port']} "
          f"(gallery={CONF['gallery']})", flush=True)
    panel_srv.serve_forever()


if __name__ == "__main__":
    main()
