"""Authenticated loopback ASR sidecar server and client."""

from __future__ import annotations

import hmac
import json
import os
import secrets
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .transcription import QwenAsrEngine

API_VERSION = 1
MAX_AUDIO_BYTES = 200 * 1024 * 1024
DISCOVERY_PATH = Path(tempfile.gettempdir()) / "dots-tts-T8" / "asr-sidecar.json"


def _validate_endpoint(endpoint: str) -> str:
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme != "http" or parsed.hostname not in {
        "127.0.0.1",
        "::1",
        "localhost",
    }:
        raise ValueError("ASR sidecar endpoint must be loopback HTTP.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("ASR sidecar endpoint contains unsupported URL components.")
    return endpoint.rstrip("/")


def read_discovery(path: str | Path = DISCOVERY_PATH) -> dict[str, Any]:
    source = Path(path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    if int(payload.get("api_version", 0)) != API_VERSION:
        raise RuntimeError("ASR sidecar API version mismatch.")
    if float(payload.get("expires_at", 0)) <= time.time():
        raise RuntimeError("ASR sidecar discovery has expired.")
    payload["endpoint"] = _validate_endpoint(str(payload.get("endpoint", "")))
    token = str(payload.get("token", ""))
    if len(token) < 32:
        raise RuntimeError("ASR sidecar discovery token is invalid.")
    return payload


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url, code, "redirect refused", headers, fp
        )


def _request(
    discovery: dict[str, Any],
    method: str,
    route: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 1800,
) -> dict[str, Any]:
    endpoint = _validate_endpoint(str(discovery["endpoint"]))
    request_headers = {
        "X-T8-ASR-Token": str(discovery["token"]),
        **(headers or {}),
    }
    request = urllib.request.Request(
        endpoint + route,
        data=data,
        headers=request_headers,
        method=method,
    )
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"ASR sidecar HTTP {exc.code}: {detail}") from exc


def sidecar_health(path: str | Path = DISCOVERY_PATH) -> dict[str, Any]:
    return _request(read_discovery(path), "GET", "/v1/health", timeout=5)


def sidecar_transcribe(
    audio_path: str | Path,
    *,
    language: str | None = None,
    discovery_path: str | Path = DISCOVERY_PATH,
) -> dict[str, Any]:
    source = Path(audio_path)
    if not source.is_file():
        raise FileNotFoundError(source)
    size = source.stat().st_size
    if size <= 0 or size > MAX_AUDIO_BYTES:
        raise ValueError("ASR sidecar audio size is outside the supported range.")
    return _request(
        read_discovery(discovery_path),
        "POST",
        "/v1/transcribe",
        data=source.read_bytes(),
        headers={
            "Content-Type": "audio/wav",
            "Content-Length": str(size),
            "X-T8-ASR-Language": language or "",
        },
    )


def sidecar_release(path: str | Path = DISCOVERY_PATH) -> bool:
    return bool(
        _request(read_discovery(path), "POST", "/v1/release", data=b"").get("released")
    )


class AsrSidecar:
    def __init__(self, *, device: str = "cuda:0") -> None:
        self.device = device
        self.engine: QwenAsrEngine | None = None
        self.lock = threading.RLock()

    def transcribe(self, audio_path: Path, language: str | None) -> dict[str, Any]:
        with self.lock:
            if self.engine is None:
                self.engine = QwenAsrEngine(device=self.device)
            return self.engine.transcribe(audio_path, language=language).as_dict()

    def release(self) -> bool:
        with self.lock:
            engine = self.engine
            self.engine = None
            if engine is not None:
                engine.release()
                return True
            return False


def serve(
    *,
    host: str = "127.0.0.1",
    port: int = 0,
    device: str = "cuda:0",
    discovery_path: str | Path = DISCOVERY_PATH,
) -> None:
    if host not in {"127.0.0.1", "::1", "localhost"}:
        raise ValueError("ASR sidecar only binds to loopback.")
    service = AsrSidecar(device=device)
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        server_version = "T8ASR/1"

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _authorized(self) -> bool:
            return hmac.compare_digest(self.headers.get("X-T8-ASR-Token", ""), token)

        def _json(self, status: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if not self._authorized():
                self._json(401, {"error": "unauthorized"})
                return
            if self.path != "/v1/health":
                self._json(404, {"error": "not found"})
                return
            self._json(
                200,
                {
                    "api_version": API_VERSION,
                    "loaded": service.engine is not None,
                    "device": service.device,
                    "pid": os.getpid(),
                },
            )

        def do_POST(self) -> None:
            if not self._authorized():
                self._json(401, {"error": "unauthorized"})
                return
            if self.path == "/v1/release":
                self._json(200, {"released": service.release()})
                return
            if self.path != "/v1/transcribe":
                self._json(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            if length <= 0 or length > MAX_AUDIO_BYTES:
                self._json(413, {"error": "invalid audio size"})
                return
            language = self.headers.get("X-T8-ASR-Language", "").strip() or None
            temporary: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    prefix="dots-tts-t8-asr-", suffix=".wav", delete=False
                ) as stream:
                    temporary = Path(stream.name)
                    remaining = length
                    while remaining:
                        chunk = self.rfile.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise ValueError("truncated request body")
                        stream.write(chunk)
                        remaining -= len(chunk)
                self._json(200, service.transcribe(temporary, language))
            except Exception as exc:
                self._json(500, {"error": f"{type(exc).__name__}: {exc}"})
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

    server = ThreadingHTTPServer((host, int(port)), Handler)
    address = server.server_address
    endpoint_host = "127.0.0.1" if address[0] in {"0.0.0.0", "::"} else address[0]
    discovery = Path(discovery_path)
    discovery.parent.mkdir(parents=True, exist_ok=True)
    temporary = discovery.with_name(f".{discovery.name}.tmp")
    temporary.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "api_version": API_VERSION,
                "pid": os.getpid(),
                "endpoint": f"http://{endpoint_host}:{address[1]}",
                "token": token,
                "expires_at": time.time() + 7 * 24 * 3600,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    temporary.replace(discovery)
    try:
        server.serve_forever(poll_interval=0.5)
    finally:
        service.release()
        server.server_close()
        discovery.unlink(missing_ok=True)


__all__ = [
    "API_VERSION",
    "DISCOVERY_PATH",
    "MAX_AUDIO_BYTES",
    "read_discovery",
    "serve",
    "sidecar_health",
    "sidecar_release",
    "sidecar_transcribe",
]
