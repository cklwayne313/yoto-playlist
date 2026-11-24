#!/usr/bin/env python3
"""
Create a Yoto MYO playlist directly via the official API.

Auth: OAuth2 Authorization Code + PKCE over a loopback redirect.
You need a *public* client from https://dashboard.yoto.dev with the redirect
URL http://127.0.0.1:8787/callback registered.

Usage:
    ./yoto_upload.py login                       # sign in once, store tokens
    ./yoto_upload.py                             # upload card/ as "Farm Songs"
    ./yoto_upload.py --dir card --title "Farm Songs" --cover cover.png
    ./yoto_upload.py --dry-run                   # show the payload, no upload

Client id lookup order: --client-id, $YOTO_CLIENT_ID, ./.yoto-client-id
Tokens are stored in ./.yoto-token.json (mode 600), never printed.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOKEN_PATH = HERE / ".yoto-token.json"
CLIENT_PATH = HERE / ".yoto-client-id"

API = "https://api.yotoplay.com"
AUTH_URL = "https://login.yotoplay.com/authorize"
TOKEN_URL = "https://login.yotoplay.com/oauth/token"
REDIRECT = "http://127.0.0.1:8787/callback"
SCOPES = "user:content:manage user:content:view family:library:view offline_access"

# Yoto's default 16x16 playlist icon (same one used in their docs examples).
DEFAULT_ICON = "yoto:#aUm9i3ex3qqAMYBv-i-O-pYMKuMJGICtR3Vhf289u2Q"

EXTS = {".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".aiff", ".aif"}


def die(msg: str) -> None:
    sys.exit(f"error: {msg}")


def request(method: str, url: str, *, body: bytes | None = None,
            headers: dict[str, str] | None = None, timeout: int = 120):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


# ---------------------------------------------------------------- client / auth

def client_id(args) -> str:
    cid = (args.client_id or os.environ.get("YOTO_CLIENT_ID")
           or (CLIENT_PATH.read_text().strip() if CLIENT_PATH.exists() else ""))
    if not cid:
        die("no OAuth client id.\n"
            "  1. Create a *public* client at https://dashboard.yoto.dev\n"
            f"  2. Register the redirect URL {REDIRECT}\n"
            "  3. Run: ./yoto_upload.py login --client-id <ID>\n"
            "     (or put it in .yoto-client-id / $YOTO_CLIENT_ID)")
    return cid


def pkce() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).decode().rstrip("=")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).decode().rstrip("=")
    return verifier, challenge


RESULT: dict[str, str | None] = {}


class _Callback(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if not parsed.path.startswith("/callback"):
            self.send_response(404)
            self.end_headers()
            return

        q = urllib.parse.parse_qs(parsed.query)
        RESULT["code"] = (q.get("code") or [None])[0]
        RESULT["state"] = (q.get("state") or [None])[0]
        RESULT["error"] = (q.get("error_description") or q.get("error") or [None])[0]

        ok = bool(RESULT["code"]) and not RESULT["error"]
        msg = ("Login complete. You can close this tab and go back to the terminal."
               if ok else f"Login failed: {RESULT['error']}")
        self.send_response(200 if ok else 400)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(msg.encode())

    def log_message(self, *a):  # silence
        pass


def login(args) -> None:
    cid = client_id(args)
    CLIENT_PATH.write_text(cid + "\n")
    os.chmod(CLIENT_PATH, 0o600)

    verifier, challenge = pkce()
    state = secrets.token_urlsafe(16)
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "audience": API,
        "scope": SCOPES,
        "response_type": "code",
        "client_id": cid,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "redirect_uri": REDIRECT,
        "state": state,
    })

    try:
        server = HTTPServer(("127.0.0.1", 8787), _Callback)
    except OSError as e:
        die(f"cannot listen on 127.0.0.1:8787 ({e}) — close whatever is using it")

    print("Open this URL in your browser and sign in to Yoto:\n")
    print(f"  {url}\n")
    print("Waiting for the callback on http://127.0.0.1:8787 ...", flush=True)
    try:
        webbrowser.open(url)
    except Exception:
        pass

    server.timeout = 1
    deadline = time.time() + 300
    while not RESULT.get("code") and not RESULT.get("error") and time.time() < deadline:
        server.handle_request()
    server.server_close()

    code = RESULT.get("code")
    if RESULT.get("error"):
        die(f"authorization failed: {RESULT['error']}")
    if not code:
        die("no authorization code received (timed out after 5 minutes)")
    if RESULT.get("state") != state:
        die("state mismatch — aborting")

    status, body = request("POST", TOKEN_URL, body=urllib.parse.urlencode({
        "grant_type": "authorization_code",
        "client_id": cid,
        "code_verifier": verifier,
        "code": code,
        "redirect_uri": REDIRECT,
    }).encode(), headers={"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        die(f"token exchange failed ({status}): {body.decode(errors='replace')}")

    save_tokens(json.loads(body), cid)
    print("Logged in. Tokens stored in .yoto-token.json")


def save_tokens(tok: dict, cid: str) -> None:
    if "access_token" not in tok:
        die(f"no access_token in response: {tok}")
    data = {
        "client_id": cid,
        "access_token": tok["access_token"],
        "refresh_token": tok.get("refresh_token"),
        "expires_at": int(time.time()) + int(tok.get("expires_in", 3600)) - 60,
    }
    TOKEN_PATH.write_text(json.dumps(data, indent=2) + "\n")
    os.chmod(TOKEN_PATH, 0o600)


def access_token(args) -> str:
    cid = client_id(args)
    if not TOKEN_PATH.exists():
        die("not logged in yet — run: ./yoto_upload.py login")
    data = json.loads(TOKEN_PATH.read_text())

    if data.get("expires_at", 0) > time.time():
        return data["access_token"]
    if not data.get("refresh_token"):
        die("access token expired and no refresh token — run login again")

    print("Refreshing access token ...", flush=True)
    status, body = request("POST", TOKEN_URL, body=urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "client_id": cid,
        "refresh_token": data["refresh_token"],
    }).encode(), headers={"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        die(f"token refresh failed ({status}): {body.decode(errors='replace')} "
            "— run login again")
    save_tokens(json.loads(body), cid)
    return json.loads(TOKEN_PATH.read_text())["access_token"]


# ------------------------------------------------------------------------ API

def api(method: str, path: str, token: str, *, payload=None, body=None,
        content_type="application/json", timeout=120):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if payload is not None:
        body = json.dumps(payload).encode()
    if body is not None:
        headers["Content-Type"] = content_type
    status, raw = request(method, API + path, body=body, headers=headers, timeout=timeout)
    if status >= 300:
        die(f"{method} {path} -> {status}: {raw.decode(errors='replace')[:500]}")
    return json.loads(raw) if raw else {}


def upload_audio(path: Path, token: str) -> dict:
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    q = urllib.parse.urlencode({"sha256": sha, "filename": path.name})
    up = api("GET", f"/media/transcode/audio/uploadUrl?{q}", token)["upload"]

    if up.get("uploadUrl"):
        url = up["uploadUrl"]
        if not url.startswith("http"):
            url = "https://" + url
        status, raw = request("PUT", url, body=data,
                              headers={"Content-Type": "audio/mpeg"}, timeout=600)
        if status >= 300:
            die(f"upload failed for {path.name}: {status} {raw[:200].decode(errors='replace')}")
    else:
        print("    (already on Yoto servers, deduplicated by sha256)", flush=True)

    upload_id = up["uploadId"]
    deadline = time.time() + 300
    while time.time() < deadline:
        tr = api("GET", f"/media/upload/{upload_id}/transcoded?loudnorm=false", token)
        t = tr.get("transcode", {})
        if t.get("transcodedSha256"):
            return t
        phase = (t.get("progress") or {}).get("phase") or "processing"
        print(f"    transcode: {phase}", flush=True)
        time.sleep(1)
    die(f"transcoding timed out for {path.name}")


def upload_cover(path: Path, token: str) -> str:
    q = urllib.parse.urlencode({"autoconvert": "true", "coverType": "default"})
    status, raw = request(
        "POST", f"{API}/media/coverImage/user/me/upload?{q}",
        body=path.read_bytes(),
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"},
        timeout=300,
    )
    if status >= 300:
        die(f"cover upload failed ({status}): {raw.decode(errors='replace')[:300]}")
    cover = json.loads(raw)["coverImage"]
    url = cover["mediaUrl"]
    if not url.startswith("http"):
        url = "https://" + url
    return url


def upload_icon(path: Path, token: str) -> str:
    """Upload a PNG/JPEG/GIF as a 16x16 playlist icon; returns `yoto:#mediaId`."""
    boundary = "----yoto" + secrets.token_hex(12)
    ctype = {
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }.get(path.suffix.lower(), "image/jpeg")
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
        f'filename="{path.name}"\r\nContent-Type: {ctype}\r\n\r\n'
    ).encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()

    q = urllib.parse.urlencode({"autoConvert": "true", "filename": path.stem})
    status, raw = request(
        "POST", f"{API}/media/displayIcons/user/me/upload?{q}",
        body=body,
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": f"multipart/form-data; boundary={boundary}"},
        timeout=300,
    )
    if status >= 300:
        die(f"icon upload failed ({status}): {raw.decode(errors='replace')[:300]}")
    media_id = json.loads(raw)["displayIcon"]["mediaId"]
    return f"yoto:#{media_id}"


def build_payload(files: list[Path], transcoded: list[dict], title: str,
                  description: str, cover_url: str | None, artist: str,
                  icon: str = DEFAULT_ICON,
                  icons: dict[str, str] | None = None) -> dict:
    chapters = []
    total_seconds = 0
    total_bytes = 0

    for i, (f, t) in enumerate(zip(files, transcoded), start=1):
        info = t.get("transcodedInfo") or {}
        track_title = re_title(f)
        dur = int(round(float(info.get("duration") or 0)))
        size = int(info.get("fileSize") or 0)
        total_seconds += dur
        total_bytes += size
        key = f"{i:02d}"
        chapter_icon = (icons or {}).get(key) or icon
        chapters.append({
            "key": key,
            "title": track_title,
            "overlayLabel": str(i),
            "tracks": [{
                "key": "01",
                "title": track_title,
                "trackUrl": f"yoto:#{t['transcodedSha256']}",
                "duration": dur,
                "fileSize": size,
                "channels": info.get("channels") or 1,
                "format": info.get("format") or "opus",
                "type": "audio",
                "overlayLabel": str(i),
                "display": {"icon16x16": chapter_icon},
            }],
            "display": {"icon16x16": chapter_icon},
        })

    metadata: dict = {
        "description": description,
        "media": {
            "duration": total_seconds,
            "fileSize": total_bytes,
            "readableFileSize": round(total_bytes / 1024 / 1024, 1),
        },
    }
    if artist:
        metadata["author"] = artist
    if cover_url:
        metadata["cover"] = {"imageL": cover_url}

    return {
        "title": title,
        "metadata": metadata,
        "content": {
            "chapters": chapters,
            "config": {"autoadvance": "next", "onlineOnly": False},
        },
    }


def re_title(path: Path) -> str:
    import re
    stem = re.sub(r"^[\s\-_\.]*\d{1,3}[\s\-_\.\)]*", "", path.stem)
    stem = re.sub(r"[_]+", " ", stem)
    return re.sub(r"\s{2,}", " ", stem).strip(" -_.") or path.stem


def audio_files(folder: Path) -> list[Path]:
    return sorted((p for p in folder.iterdir()
                   if p.suffix.lower() in EXTS and not p.name.startswith(".")),
                  key=lambda p: p.name.lower())


# ----------------------------------------------------------------------- main

def main() -> None:
    # `./yoto_upload.py login` is sugar for `--login-only`.
    if len(sys.argv) > 1 and sys.argv[1] == "login":
        sys.argv[1] = "--login-only"

    ap = argparse.ArgumentParser(description="Upload a playlist to Yoto")
    ap.add_argument("--client-id", help="OAuth public client id")
    ap.add_argument("--dir", type=Path, default=HERE / "card", help="folder of MP3s")
    ap.add_argument("--title", default="Farm Songs")
    ap.add_argument("--artist", default="Super Simple Songs")
    ap.add_argument("--description", default="Farm songs for little ears.")
    ap.add_argument("--cover", type=Path, help="cover image (jpg/png)")
    ap.add_argument("--icon", type=Path, help="16x16 playlist icon (jpg/png/gif)")
    ap.add_argument("--icons", type=Path,
                    help='JSON map of track number -> icon, e.g. {"01": "yoto:#..."}')
    ap.add_argument("--card-id", help="update this existing card instead of creating one")
    ap.add_argument("--verify", metavar="CARD_ID",
                    help="fetch a card and print its chapters/icons (needs user:content:view)")
    ap.add_argument("--dry-run", action="store_true", help="build payload, upload nothing")
    ap.add_argument("--login-only", action="store_true", help="just sign in")
    args = ap.parse_args()

    if args.login_only:
        login(args)
        return

    if args.verify:
        token = access_token(args)
        card = api("GET", f"/content/{args.verify}", token)["card"]
        media = (card.get("metadata") or {}).get("media") or {}
        print(f'title:    {card.get("title")}')
        print(f'chapters: {len(card["content"]["chapters"])}')
        print(f'duration: {media.get("duration")} s')
        print(f'cover:    {(card.get("metadata") or {}).get("cover", {}).get("imageL")}')
        for ch in card["content"]["chapters"]:
            t = ch["tracks"][0]
            icons = ch.get("display", {}).get("icon16x16", "")
            print(f'  {ch["key"]}  {ch["title"]:<32} {t.get("duration")!s:>4}s  {icons[-8:]}')
        return

    folder = args.dir.expanduser().resolve()
    if not folder.is_dir():
        die(f"folder not found: {folder}")
    files = audio_files(folder)
    if not files:
        die(f"no audio files in {folder}")

    cover = args.cover.expanduser().resolve() if args.cover else None
    icon_path = args.icon.expanduser().resolve() if args.icon else None

    if args.dry_run:
        print(f"{len(files)} track(s) from {folder}")
        for i, f in enumerate(files, 1):
            print(f"  {i:02d}  {re_title(f)}  ({f.name})")
        print(f"cover: {cover or '(none)'}")
        print(f"icon:  {icon_path or '(default)'}")
        print(f"target: {args.card_id or 'new card'}")
        print("dry run — nothing uploaded")
        return

    token = access_token(args)

    cover_url = None
    if cover:
        print(f"Uploading cover {cover.name} ...", flush=True)
        cover_url = upload_cover(cover, token)
        print(f"  cover: {cover_url}", flush=True)

    icon = DEFAULT_ICON
    if icon_path:
        print(f"Uploading icon {icon_path.name} ...", flush=True)
        icon = upload_icon(icon_path, token)
        print(f"  icon:  {icon}", flush=True)

    icons: dict[str, str] = {}
    if args.icons:
        raw = json.loads(args.icons.expanduser().resolve().read_text())
        for k, v in raw.items():
            icons[f"{int(k):02d}"] = v if v.startswith("yoto:#") else f"yoto:#{v}"
        print(f"Per-track icons: {len(icons)} entries from {args.icons}", flush=True)

    transcoded = []
    for i, f in enumerate(files, start=1):
        print(f"[{i}/{len(files)}] {re_title(f)} ({f.stat().st_size/1024/1024:.1f} MB)",
              flush=True)
        transcoded.append(upload_audio(f, token))

    payload = build_payload(files, transcoded, args.title, args.description,
                            cover_url, args.artist, icon, icons)
    updating = bool(args.card_id)
    if updating:
        payload["cardId"] = args.card_id
    print(("Updating" if updating else "Creating") + " playlist ...", flush=True)
    result = api("POST", "/content", token, payload=payload)
    card = result.get("card", result)
    card_id = card.get("cardId") or card.get("id") or args.card_id
    (folder / "created.json").write_text(json.dumps(result, indent=2) + "\n")

    print(f"\nDone. Playlist \"{args.title}\" {'updated' if updating else 'created'}.")
    if card_id:
        print(f"cardId: {card_id}")
        print(f"Open:   https://my.yotoplay.com/card/{card_id}")
    print("Link it: Yoto app -> Players -> your player -> Link a card, "
          "then hold the blank MYO card on the player.")


if __name__ == "__main__":
    main()
