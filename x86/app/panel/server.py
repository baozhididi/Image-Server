#!/usr/bin/env python3
import hashlib
import hmac
import html
import json
import mimetypes
import os
import re
import secrets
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
    "auth_file": "",
    "access_password": "",
}

for key, env in (("bind", "IMG_PANEL_BIND"), ("gallery_port", "IMG_GALLERY_PORT"),
                 ("panel_port", "IMG_PANEL_PORT"), ("gallery", "GALLERY_DIR"),
                 ("trash", "TRASH_DIR"), ("public_domain", "IMG_PUBLIC_DOMAIN"),
                 ("socket", "IMG_PANEL_SOCKET"), ("prefix", "IMG_GATEWAY_PREFIX"),
                 ("app_version", "APP_VERSION"), ("auth_file", "IMG_AUTH_FILE"),
                 ("access_password", "IMG_ACCESS_PASSWORD")):
    if os.environ.get(env):
        CONF[key] = os.environ[env]

CONF["gallery_port"] = int(CONF["gallery_port"])
CONF["panel_port"] = int(CONF["panel_port"])
if not CONF["gallery"]:
    CONF["gallery"] = os.path.join(BASE_DIR, "Image")
if not CONF["trash"]:
    CONF["trash"] = os.path.join(os.path.dirname(CONF["gallery"].rstrip("/")), "trash")

IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico", ".heic", ".avif"}
PBKDF2_ITER = 200000
COOKIE_NAME = "img_session"
AUTH = {}
AUTH_LOCK = threading.Lock()


def _auth_path():
    return CONF.get("auth_file") or os.path.join(BASE_DIR, "auth.json")


def _password_hash(password, salt, iterations):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations).hex()


def _check_stored_password(password, data):
    try:
        salt = bytes.fromhex(str(data.get("salt") or ""))
        iterations = int(data.get("iterations") or PBKDF2_ITER)
        if not salt or iterations < 10000:
            return False
        expected = str(data.get("hash") or "")
        actual = _password_hash(password, salt, iterations)
        return bool(expected) and hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _write_auth_file(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def init_auth():
    path = _auth_path()
    data = {}
    try:
        with open(path, encoding="utf-8") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            data = loaded
    except (OSError, ValueError):
        data = {}
    changed = False
    pw = CONF.get("access_password") or ""
    if pw:
        try:
            os.remove(os.path.join(os.path.dirname(path), "access_password.txt"))
        except OSError:
            pass
        # 向导值未变化时不重设密码，保留用户在设置页修改的密码
        wizard_check = hashlib.sha256(pw.encode("utf-8")).hexdigest()
        if data.get("wizard_check") != wizard_check:
            salt = secrets.token_bytes(16)
            data["salt"] = salt.hex()
            data["iterations"] = PBKDF2_ITER
            data["hash"] = _password_hash(pw, salt, PBKDF2_ITER)
            data["session_secret"] = secrets.token_hex(32)
            data["pw_source"] = "wizard"
            data["wizard_check"] = wizard_check
            changed = True
    if not data.get("hash") or not data.get("salt"):
        generated = secrets.token_urlsafe(12)
        salt = secrets.token_bytes(16)
        data["salt"] = salt.hex()
        data["iterations"] = PBKDF2_ITER
        data["hash"] = _password_hash(generated, salt, PBKDF2_ITER)
        data["session_secret"] = secrets.token_hex(32)
        data["pw_source"] = "generated"
        changed = True
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            pw_path = os.path.join(os.path.dirname(path), "access_password.txt")
            with open(pw_path, "w", encoding="utf-8") as f:
                f.write(generated + "\n")
            os.chmod(pw_path, 0o600)
            print("access password generated at " + pw_path, flush=True)
        except OSError:
            pass
    if not data.get("session_secret"):
        data["session_secret"] = secrets.token_hex(32)
        changed = True
    if not data.get("share_token"):
        data["share_token"] = secrets.token_urlsafe(24)
        changed = True
    if changed:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _write_auth_file(path, data)
        except OSError as e:
            print("auth file write failed: " + str(e), flush=True)
    AUTH.clear()
    AUTH.update(data)
    AUTH["token"] = hmac.new(str(data["session_secret"]).encode(), b"image-panel-session",
                             hashlib.sha256).hexdigest()


def session_token():
    return str(AUTH.get("token") or "")


def share_token():
    return str(AUTH.get("share_token") or "")


def verify_password(password):
    with AUTH_LOCK:
        data = dict(AUTH)
    return bool(password) and _check_stored_password(password, data)


def change_password(current, new):
    with AUTH_LOCK:
        data = dict(AUTH)
    if not _check_stored_password(current or "", data):
        return False, "当前密码不对"
    new = str(new or "")
    if len(new) < 6:
        return False, "新密码至少 6 位"
    salt = secrets.token_bytes(16)
    data["salt"] = salt.hex()
    data["iterations"] = PBKDF2_ITER
    data["hash"] = _password_hash(new, salt, PBKDF2_ITER)
    data["session_secret"] = secrets.token_hex(32)
    data["pw_source"] = "settings"
    try:
        os.remove(os.path.join(os.path.dirname(_auth_path()), "access_password.txt"))
    except OSError:
        pass
    _write_auth_file(_auth_path(), data)
    with AUTH_LOCK:
        AUTH.clear()
        AUTH.update(data)
        AUTH["token"] = hmac.new(data["session_secret"].encode(), b"image-panel-session",
                                 hashlib.sha256).hexdigest()
    return True, ""


def revoke_sessions():
    with AUTH_LOCK:
        data = {k: v for k, v in AUTH.items() if k != "token"}
        data["session_secret"] = secrets.token_hex(32)
        AUTH["session_secret"] = data["session_secret"]
        AUTH["token"] = hmac.new(data["session_secret"].encode(), b"image-panel-session",
                                 hashlib.sha256).hexdigest()
    try:
        _write_auth_file(_auth_path(), data)
    except OSError:
        pass


def _cookie_map(header):
    out = {}
    for part in (header or "").split(";"):
        k, sep, v = part.strip().partition("=")
        if sep:
            out[k.strip()] = v.strip()
    return out


def is_panel_authed(headers):
    tok = session_token()
    if not tok:
        return False
    cookie = _cookie_map(headers.get("Cookie", ""))
    if hmac.compare_digest(cookie.get(COOKIE_NAME, ""), tok):
        return True
    header_tok = headers.get("X-Panel-Token", "")
    if header_tok and hmac.compare_digest(header_tok, tok):
        return True
    auth = headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return hmac.compare_digest(auth[7:].strip(), tok)
    return False


def valid_share_token(token):
    tok = share_token()
    return bool(tok and token) and hmac.compare_digest(token, tok)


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
    parts = []
    for p in name.split("/"):
        if p in ("", "."):
            continue
        if p == ".." or p.startswith("."):
            return ""
        parts.append(p)
    return "/".join(parts)


def _real_under(root, rel):
    if "\x00" in (rel or ""):
        return None
    root_real = os.path.realpath(root)
    if not rel:
        return root_real
    try:
        full = os.path.realpath(os.path.join(root_real, rel))
    except (OSError, ValueError):
        return None
    if not (full == root_real or full.startswith(root_real + os.sep)):
        return None
    return full


def resolve_gallery_file(name, must_exist=True):
    rel = safe_name(name)
    if not rel:
        return None
    full = _real_under(CONF["gallery"], rel)
    if not full:
        return None
    if must_exist and not os.path.isfile(full):
        return None
    return full


def resolve_trash_file(name, must_exist=True):
    if not name or "/" in name or "\\" in name:
        return None
    rel = safe_name(name)
    if not rel or "/" in rel:
        return None
    full = _real_under(CONF["trash"], rel)
    if not full:
        return None
    if must_exist and not os.path.isfile(full):
        return None
    return full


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
    root_real = os.path.realpath(root)
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        kept = []
        for d in sorted(dirnames):
            if d.startswith("."):
                continue
            rp = os.path.realpath(os.path.join(dirpath, d))
            if rp == root_real or rp.startswith(root_real + os.sep):
                kept.append(d)
        dirnames[:] = kept
        for fn in filenames:
            if fn.startswith("."):
                continue
            full = os.path.join(dirpath, fn)
            real = os.path.realpath(full)
            if not (real == root_real or real.startswith(root_real + os.sep)):
                continue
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
    root_real = os.path.realpath(root)
    out = []
    try:
        names = os.listdir(root)
    except OSError:
        return out
    for fn in names:
        if fn.startswith("."):
            continue
        full = os.path.join(root, fn)
        real = os.path.realpath(full)
        if not (real == root_real or real.startswith(root_real + os.sep)):
            continue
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
    base = os.path.basename((base or "").replace("\\", "/"))
    if not base:
        base = "file"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = os.path.join(CONF["trash"], f"{stamp}__{base}")
    i = 1
    while os.path.lexists(dst):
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
    server_version = "image-server/1.1"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        raw = body.encode() if isinstance(body, str) else body
        headers = headers or {}
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        if "Cache-Control" not in headers:
            self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def _json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            data = json.loads(self.rfile.read(n) or b"{}")
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}


class PanelHandler(Base):
    def _base(self):
        return (CONF.get("prefix") or "").rstrip("/")

    def _path(self):
        path = urlparse(self.path).path
        pre = self._base()
        if pre and path.startswith(pre):
            path = path[len(pre):] or "/"
        return path

    def _file(self, name):
        with open(os.path.join(BASE_DIR, name), "rb") as f:
            raw = f.read()
        raw = raw.replace(b"__BASE__", self._base().encode())
        return self._send(200, raw, "text/html; charset=utf-8")

    def _login_redirect(self):
        return self._redirect(self._base() + "/login")

    def do_GET(self):
        u = urlparse(self.path)
        path = self._path()
        q = parse_qs(u.query)
        if path == "/login":
            if is_panel_authed(self.headers):
                return self._redirect(self._base() + "/")
            return self._file("login.html")
        if path in ("/logo.png", "/favicon.ico", "/apple-touch-icon.png"):
            with open(os.path.join(BASE_DIR, "logo.png"), "rb") as f:
                return self._send(200, f.read(), "image/png",
                                  headers={"Cache-Control": "public, max-age=604800"})
        if not is_panel_authed(self.headers):
            if path.startswith("/api/"):
                return self._send(401, {"error": "unauthorized"})
            return self._login_redirect()
        if path == "/":
            return self._file("index.html")
        if path in ("/trash", "/trash/"):
            return self._file("trash.html")
        if path in ("/settings", "/settings/"):
            return self._file("settings.html")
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
                                    "gallery": CONF["gallery"],
                                    "share_token": share_token()})
        if path == "/api/img":
            name = safe_name((q.get("name") or [""])[0])
            full = resolve_gallery_file(name) if name else None
            if not full:
                return self._send(404, {"error": "not found"})
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            with open(full, "rb") as f:
                data = f.read()
            return self._send(200, data, ctype, headers={"Cache-Control": "private, max-age=600"})
        if path == "/api/trash/list":
            items = list_trash()
            total = sum(x["size"] for x in items)
            return self._send(200, {"items": items, "count": len(items), "total": total})
        if path == "/api/trash/img":
            fn = safe_name((q.get("name") or [""])[0])
            full = resolve_trash_file(fn) if fn else None
            if not full:
                return self._send(404, {"error": "not found"})
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            with open(full, "rb") as f:
                data = f.read()
            return self._send(200, data, ctype, headers={"Cache-Control": "private, max-age=600"})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        path = self._path()
        if path == "/api/login":
            body = self._json()
            if verify_password(str(body.get("password") or "")):
                tok = session_token()
                return self._send(200, {"ok": True}, headers={
                    "Set-Cookie": f"{COOKIE_NAME}={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"})
            time.sleep(0.4)
            return self._send(403, {"ok": False, "error": "密码不对"})
        if path == "/api/logout":
            revoke_sessions()
            return self._send(200, {"ok": True}, headers={
                "Set-Cookie": f"{COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"})
        if not is_panel_authed(self.headers):
            return self._send(401, {"error": "unauthorized"})
        if path == "/api/upload":
            ctype = self.headers.get("Content-Type", "")
            m = re.search(r"boundary=([^;]+)", ctype)
            if not m:
                return self._send(400, {"error": "缺少 multipart boundary"})
            boundary = m.group(1).strip('"').encode()
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n)
            root_real = os.path.realpath(CONF["gallery"])
            saved, skipped = [], []
            for name, data in parse_multipart(body, boundary):
                base = os.path.basename(name.replace("\\", "/"))
                if (not base or base.startswith(".") or "\x00" in base or
                        os.path.splitext(base)[1].lower() not in IMG_EXT):
                    skipped.append(name)
                    continue
                dest = os.path.join(root_real, base)
                stem, ext = os.path.splitext(base)
                i = 1
                while os.path.lexists(dest):
                    dest = os.path.join(root_real, f"{stem}-{i}{ext}")
                    i += 1
                try:
                    with open(dest, "wb") as f:
                        f.write(data)
                except OSError:
                    skipped.append(name)
                    continue
                keep_owner(dest)
                saved.append(os.path.basename(dest))
            return self._send(200, {"saved": saved, "skipped": skipped})
        body = self._json()
        if path == "/api/password":
            ok, err = change_password(str(body.get("current") or ""),
                                      str(body.get("new_password") or ""))
            if not ok:
                time.sleep(0.3)
                return self._send(403, {"error": err})
            return self._send(200, {"ok": True}, headers={
                "Set-Cookie": f"{COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"})
        if path == "/api/rename":
            old = safe_name(body.get("old"))
            new = safe_name(body.get("new"))
            if not old or not new:
                return self._send(400, {"error": "名字不合法"})
            src = resolve_gallery_file(old)
            if not src:
                return self._send(404, {"error": "原文件不存在"})
            dst = _real_under(CONF["gallery"], new)
            if not dst:
                return self._send(400, {"error": "名字不合法"})
            parent = os.path.dirname(dst)
            try:
                os.makedirs(parent, exist_ok=True)
            except OSError:
                return self._send(500, {"error": "保存失败"})
            root_real = os.path.realpath(CONF["gallery"])
            parent_real = os.path.realpath(parent)
            if not (parent_real == root_real or parent_real.startswith(root_real + os.sep)):
                return self._send(403, {"error": "forbidden"})
            if os.path.lexists(dst):
                return self._send(409, {"error": "目标已存在"})
            try:
                os.rename(src, dst)
            except OSError:
                return self._send(500, {"error": "改名失败"})
            return self._send(200, {"ok": True, "name": new})
        if path == "/api/delete":
            name = safe_name(body.get("name"))
            src = resolve_gallery_file(name) if name else None
            if not src:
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
                src = resolve_gallery_file(name) if name else None
                if not src:
                    if name:
                        missing.append(name)
                    continue
                moved.append(trash_move(src, os.path.basename(name)))
            return self._send(200, {"ok": True, "moved": moved, "missing": missing})
        if path == "/api/trash/clear":
            names = body.get("names")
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
                full = resolve_trash_file(fn)
                if not full:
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
    def _listing(self, rel, full, link_prefix, link_suffix):
        entries = []
        root_real = os.path.realpath(CONF["gallery"])
        try:
            names = sorted(os.listdir(full))
        except OSError:
            return None
        for n in names:
            if n.startswith("."):
                continue
            p = os.path.join(full, n)
            rp = os.path.realpath(p)
            if not (rp == root_real or rp.startswith(root_real + os.sep)):
                continue
            try:
                st = os.stat(p)
            except OSError:
                continue
            entries.append((n, os.path.isdir(p), st.st_size, st.st_mtime))
        rows = []
        if rel:
            parent = "/".join(rel.split("/")[:-1])
            rows.append(f'<tr><td><a href="{link_prefix + urllib.parse.quote(parent) + link_suffix}">../</a></td><td></td><td></td></tr>')
        for n, isdir, size, mtime in entries:
            href = link_prefix + urllib.parse.quote("/".join([p for p in [rel, n] if p])) + link_suffix
            label = html.escape(n + ("/" if isdir else ""))
            stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(mtime))
            rows.append(f'<tr><td><a href="{href}">{label}</a></td>'
                        f'<td>{stamp}</td>'
                        f'<td>{"-" if isdir else size}</td></tr>')
        title = html.escape(rel or "")
        body = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>Image Server</title>"
                "<style>body{font:14px -apple-system,sans-serif;padding:20px;background:#0d1116;color:#e9eef4}"
                "a{color:#38bdf8;text-decoration:none}a:hover{text-decoration:underline}"
                "table{border-collapse:collapse}td{padding:6px 14px 6px 0}</style></head><body>"
                f"<h3>Index of /{title}</h3><table>{''.join(rows)}</table></body></html>")
        return body

    def do_GET(self):
        parsed = urlparse(self.path)
        raw_path = urllib.parse.unquote(parsed.path)
        q = parse_qs(parsed.query)
        query_token = (q.get("token") or [""])[0]
        path_token = ""
        if raw_path == "/s" or raw_path.startswith("/s/"):
            rest = raw_path[2:].lstrip("/")
            seg, _, tail = rest.partition("/")
            path_token = seg
            rel_path = tail
        else:
            rel_path = raw_path.lstrip("/")
        authed = is_panel_authed(self.headers)
        if path_token:
            if valid_share_token(path_token):
                authed = True
            elif not authed:
                return self._send(401, {"error": "unauthorized"})
        if query_token:
            if valid_share_token(query_token):
                authed = True
            elif not authed:
                return self._send(401, {"error": "unauthorized"})
        if not authed:
            return self._send(401, {"error": "unauthorized"})
        rel = safe_name(rel_path)
        if rel_path.strip("/") and not rel:
            return self._send(404, {"error": "not found"})
        full = _real_under(CONF["gallery"], rel)
        if not full:
            return self._send(403, {"error": "forbidden"})
        if os.path.isdir(full):
            link_prefix = "/"
            link_suffix = ""
            if path_token:
                link_prefix = "/s/" + urllib.parse.quote(path_token) + "/"
            if query_token and valid_share_token(query_token):
                link_suffix = "?token=" + urllib.parse.quote(query_token)
            page = self._listing(rel, full, link_prefix, link_suffix)
            if page is None:
                return self._send(403, {"error": "forbidden"})
            return self._send(200, page, "text/html; charset=utf-8")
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
    init_auth()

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
