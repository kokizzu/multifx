"""Loopback-only HTTP bridge for the optional local DeFormer practice UI."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import re
import shutil
import stat
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from deformer_practice import STEM_IDS


SUPPORTED_AUDIO_EXTENSIONS = frozenset({".wav", ".flac", ".ogg", ".aif", ".aiff"})
MAX_OUTPUT_BYTES = 384 * 1024 * 1024
_SESSION_NAME = re.compile(r"deformer-[0-9a-f]{32}\Z")
_STEM_ROUTE = re.compile(
    r"/api/deformer/sessions/(deformer-[0-9a-f]{32})/stems/([a-z_]+)\.wav\Z"
)


def _positive_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"DeFormer returned an invalid {name}")
    return value


def _nonnegative_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"DeFormer returned an invalid {name}")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"DeFormer returned an invalid {name}")
    return result


def _safe_session_path(raw: Any, sessions_root: Path) -> Path:
    if not isinstance(raw, str):
        raise ValueError("DeFormer returned an invalid session path")
    path = Path(raw)
    if not path.is_absolute() or not _SESSION_NAME.fullmatch(path.name):
        raise ValueError("DeFormer returned an invalid session path")
    try:
        info = path.lstat()
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise ValueError("DeFormer session output is unavailable") from error
    if path.is_symlink() or not stat.S_ISDIR(info.st_mode):
        raise ValueError("DeFormer session output is not a regular directory")
    if resolved.parent != sessions_root or resolved.name != path.name:
        raise ValueError("DeFormer session output escaped the private session root")
    return resolved


def _validate_result(result: Any, sessions_root: Path) -> tuple[Path, dict[str, Any]]:
    if not isinstance(result, dict):
        raise ValueError("DeFormer did not return session metadata")
    session_dir = _safe_session_path(result.get("session_directory"), sessions_root)
    sample_rate = _positive_int(result.get("sample_rate"), "sample rate")
    channels = _positive_int(result.get("channels"), "channel count")
    source_channels = _positive_int(result.get("source_channels"), "source channel count")
    frames = _positive_int(result.get("frames"), "sample count")
    duration = _nonnegative_float(result.get("duration_seconds"), "duration")
    if channels not in (1, 2) or source_channels not in (1, 2) or channels != source_channels:
        raise ValueError("DeFormer returned an unsupported channel layout")
    if abs(duration - frames / sample_rate) > 1 / sample_rate:
        raise ValueError("DeFormer duration does not match its sample count")
    stem_entries = result.get("stems")
    if not isinstance(stem_entries, list) or [
        entry.get("id") if isinstance(entry, dict) else None for entry in stem_entries
    ] != list(STEM_IDS):
        raise ValueError("DeFormer did not return the ordered 12-stem set")

    stems: list[dict[str, Any]] = []
    output_bytes = 0
    for stem_id, entry in zip(STEM_IDS, stem_entries, strict=True):
        expected_name = f"{stem_id}.wav"
        raw_path = entry.get("path")
        if not isinstance(raw_path, str) or entry.get("filename") != expected_name:
            raise ValueError(f"DeFormer returned an invalid {stem_id} stem path")
        path = Path(raw_path)
        expected_path = session_dir / expected_name
        try:
            info = path.lstat()
            resolved_path = path.resolve(strict=True)
        except OSError as error:
            raise ValueError(f"DeFormer stem {stem_id} is unavailable") from error
        if (not path.is_absolute() or path.is_symlink() or not stat.S_ISREG(info.st_mode) or
                resolved_path != expected_path or info.st_size <= 44):
            raise ValueError(f"DeFormer stem {stem_id} is not a regular session WAV")
        with path.open("rb") as audio_file:
            if audio_file.read(4) != b"RIFF":
                raise ValueError(f"DeFormer stem {stem_id} is not a RIFF WAV")
            audio_file.seek(8)
            if audio_file.read(4) != b"WAVE":
                raise ValueError(f"DeFormer stem {stem_id} has an invalid WAV header")
        if frames != _positive_int(entry.get("frames", frames), "stem sample count"):
            raise ValueError(f"DeFormer stem {stem_id} is not aligned to the source")
        output_bytes += info.st_size
        if output_bytes > MAX_OUTPUT_BYTES:
            raise ValueError("DeFormer output exceeds the local session size limit")
        stems.append({"id": stem_id, "filename": expected_name, "path": resolved_path})

    model_load_seconds = _nonnegative_float(result.get("model_load_seconds", 0), "model load time")
    separation_seconds = _nonnegative_float(result.get("separation_seconds"), "separation time")
    processing_seconds = _nonnegative_float(result.get("processing_seconds"), "processing time")
    cpu_seconds = _nonnegative_float(result.get("cpu_seconds"), "CPU time")
    if processing_seconds < separation_seconds:
        raise ValueError("DeFormer processing time is shorter than its inference time")
    checkpoint_sha256 = result.get("checkpoint_sha256")
    if (not isinstance(checkpoint_sha256, str) or
            not re.fullmatch(r"[0-9a-f]{64}", checkpoint_sha256)):
        raise ValueError("DeFormer returned an invalid checkpoint hash")
    device = result.get("device")
    if not isinstance(device, str) or len(device) > 32:
        raise ValueError("DeFormer returned an invalid device label")
    memory_metrics: dict[str, int | None] = {}
    for name in (
        "peak_host_rss_bytes",
        "host_rss_growth_bytes_since_model_load",
        "model_accelerator_memory_bytes",
        "peak_accelerator_memory_bytes",
    ):
        value = result.get(name)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
            raise ValueError(f"DeFormer returned an invalid {name}")
        memory_metrics[name] = value

    return session_dir, {
        "sample_rate": sample_rate,
        "channels": channels,
        "source_channels": source_channels,
        "frames": frames,
        "duration_seconds": duration,
        "model_load_seconds": model_load_seconds,
        "separation_seconds": separation_seconds,
        "processing_seconds": processing_seconds,
        "cpu_seconds": cpu_seconds,
        "cpu_core_percent": (100 * cpu_seconds / processing_seconds
                             if processing_seconds > 0 else 0.0),
        "output_bytes": output_bytes,
        "checkpoint_sha256": checkpoint_sha256,
        "device": device,
        **memory_metrics,
        "stems": stems,
    }


def make_handler(base_handler: type[BaseHTTPRequestHandler], runner: Any,
                 sessions_root: str | Path) -> type[BaseHTTPRequestHandler]:
    """Create a static-file handler with a bounded local DeFormer API."""
    root = Path(sessions_root)
    if not root.is_absolute() or not root.is_dir() or root.is_symlink():
        raise ValueError("DeFormer sessions root must be an existing absolute non-symlink directory")
    sessions_root = root.resolve(strict=True)
    max_input_bytes = _positive_int(getattr(runner, "max_input_bytes", 0), "input limit")
    max_duration_seconds = _nonnegative_float(
        getattr(runner, "max_duration_seconds", 0), "duration limit"
    )
    if max_duration_seconds <= 0:
        raise ValueError("DeFormer duration limit must be positive")

    class DeFormerWebHandler(base_handler):
        _runner = runner
        _sessions_root = sessions_root
        _max_input_bytes = max_input_bytes
        _max_duration_seconds = max_duration_seconds
        _active_session: dict[str, Any] | None = None
        _state_lock = threading.Lock()
        _separation_lock = threading.Lock()

        def _is_local_request(self) -> bool:
            expected_host = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host", "") != expected_host:
                return False
            origin = self.headers.get("Origin")
            return origin is None or origin == f"http://{expected_host}"

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _session_json(self, session: dict[str, Any] | None) -> dict[str, Any] | None:
            if session is None:
                return None
            metadata = session["metadata"]
            session_id = session["id"]
            return {
                "id": session_id,
                "source_name": session["source_name"],
                "sample_rate": metadata["sample_rate"],
                "channels": metadata["channels"],
                "source_channels": metadata["source_channels"],
                "frames": metadata["frames"],
                "duration_seconds": metadata["duration_seconds"],
                "model_load_seconds": metadata["model_load_seconds"],
                "separation_seconds": metadata["separation_seconds"],
                "processing_seconds": metadata["processing_seconds"],
                "cpu_seconds": metadata["cpu_seconds"],
                "cpu_core_percent": metadata["cpu_core_percent"],
                "output_bytes": metadata["output_bytes"],
                "checkpoint_sha256": metadata["checkpoint_sha256"],
                "device": metadata["device"],
                "peak_host_rss_bytes": metadata["peak_host_rss_bytes"],
                "host_rss_growth_bytes_since_model_load": (
                    metadata["host_rss_growth_bytes_since_model_load"]
                ),
                "model_accelerator_memory_bytes": metadata["model_accelerator_memory_bytes"],
                "peak_accelerator_memory_bytes": metadata["peak_accelerator_memory_bytes"],
                "stems": [
                    {
                        "id": stem["id"],
                        "filename": stem["filename"],
                        "url": (
                            f"/api/deformer/sessions/{session_id}/stems/"
                            f"{stem['id']}.wav"
                        ),
                    }
                    for stem in metadata["stems"]
                ],
            }

        @classmethod
        def _remove_session_path(cls, path: Path) -> None:
            try:
                info = path.lstat()
                resolved = path.resolve(strict=True)
            except OSError:
                return
            if (path.is_symlink() or not stat.S_ISDIR(info.st_mode) or
                    not _SESSION_NAME.fullmatch(path.name) or resolved.parent != cls._sessions_root):
                return
            shutil.rmtree(path)

        def _discard_unpublished_result(self, result: Any) -> None:
            if isinstance(result, dict):
                raw = result.get("session_directory")
                if isinstance(raw, str):
                    self._remove_session_path(Path(raw))

        def do_GET(self) -> None:
            request_path = urlsplit(self.path).path
            if not request_path.startswith("/api/deformer/"):
                return super().do_GET()
            if not self._is_local_request():
                return self._send_json(403, {"error": "DeFormer API is restricted to its loopback origin."})
            if request_path == "/api/deformer/status":
                handler_type = type(self)
                with handler_type._state_lock:
                    session = handler_type._active_session
                return self._send_json(200, {
                    "available": True,
                    "device": getattr(self._runner, "device", "unknown"),
                    "checkpoint_sha256": getattr(self._runner, "checkpoint_sha256", None),
                    "model_load_seconds": getattr(self._runner, "model_load_seconds", None),
                    "max_input_bytes": self._max_input_bytes,
                    "max_duration_seconds": self._max_duration_seconds,
                    "supported_extensions": sorted(SUPPORTED_AUDIO_EXTENSIONS),
                    "session": self._session_json(session),
                })
            stem_route = _STEM_ROUTE.fullmatch(request_path)
            if stem_route is not None:
                session_id, stem_id = stem_route.groups()
                handler_type = type(self)
                with handler_type._state_lock:
                    session = handler_type._active_session
                    if session is None or session["id"] != session_id:
                        return self._send_json(404, {"error": "Separated practice session is no longer available."})
                    stem = next((
                        entry for entry in session["metadata"]["stems"]
                        if entry["id"] == stem_id
                    ), None)
                    if stem is None:
                        return self._send_json(404, {"error": "Unknown DeFormer stem."})
                    try:
                        audio = stem["path"].read_bytes()
                    except OSError:
                        return self._send_json(404, {"error": "Separated stem file is unavailable."})
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(audio)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(audio)
                return
            return self._send_json(404, {"error": "Unknown DeFormer API route."})

        def do_POST(self) -> None:
            request_path = urlsplit(self.path).path
            if request_path != "/api/deformer/separate":
                return self._send_json(404, {"error": "Unknown DeFormer API route."})
            if not self._is_local_request():
                return self._send_json(403, {"error": "DeFormer API is restricted to its loopback origin."})
            if self.headers.get("Transfer-Encoding"):
                return self._send_json(400, {"error": "Chunked upload is not supported."})
            if self.headers.get_content_type() not in {"application/octet-stream"} and not (
                self.headers.get_content_type().startswith("audio/")
            ):
                return self._send_json(415, {"error": "Upload one supported audio file."})
            try:
                content_length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self._send_json(411, {"error": "A bounded Content-Length is required."})
            if content_length <= 0:
                return self._send_json(400, {"error": "The audio upload is empty."})
            if content_length > self._max_input_bytes:
                return self._send_json(413, {"error": "Audio file exceeds the local input limit."})
            try:
                source_name = unquote(
                    self.headers.get("X-Audio-Filename", ""), errors="strict"
                )
            except UnicodeDecodeError:
                return self._send_json(400, {"error": "Invalid local audio filename."})
            if (not source_name or len(source_name) > 255 or
                    any(ord(character) < 32 for character in source_name) or
                    "/" in source_name or "\\" in source_name or source_name in {".", ".."}):
                return self._send_json(400, {"error": "Invalid local audio filename."})
            extension = Path(source_name).suffix.lower()
            if extension not in SUPPORTED_AUDIO_EXTENSIONS:
                return self._send_json(415, {"error": "Use WAV, FLAC, OGG, AIFF, or AIF audio."})
            if not self._separation_lock.acquire(blocking=False):
                return self._send_json(409, {"error": "A DeFormer separation is already running."})

            result: Any = None
            try:
                with tempfile.TemporaryDirectory(
                    prefix="multifx-deformer-upload-", dir=self._sessions_root
                ) as upload_name:
                    input_path = Path(upload_name) / f"input{extension}"
                    remaining = content_length
                    with input_path.open("xb") as destination:
                        while remaining:
                            chunk = self.rfile.read(min(1024 * 1024, remaining))
                            if not chunk:
                                return self._send_json(400, {"error": "Audio upload ended early."})
                            destination.write(chunk)
                            remaining -= len(chunk)
                    result = self._runner.separate_file(input_path, self._sessions_root)
                session_dir, metadata = _validate_result(result, self._sessions_root)
                session = {
                    "id": session_dir.name,
                    "path": session_dir,
                    "source_name": source_name,
                    "metadata": metadata,
                }
                handler_type = type(self)
                with handler_type._state_lock:
                    previous = handler_type._active_session
                    handler_type._active_session = session
                if previous is not None:
                    self._remove_session_path(previous["path"])
                return self._send_json(201, {"session": self._session_json(session)})
            except Exception as error:
                self._discard_unpublished_result(result)
                print(
                    f"DeFormer separation failed ({type(error).__name__}): {error}",
                    file=sys.stderr,
                    flush=True,
                )
                return self._send_json(422, {
                    "error": "Separation failed; see the local server terminal for details.",
                    "kind": type(error).__name__,
                })
            finally:
                self._separation_lock.release()

        def do_DELETE(self) -> None:
            request_path = urlsplit(self.path).path
            prefix = "/api/deformer/sessions/"
            if not request_path.startswith(prefix):
                return self._send_json(404, {"error": "Unknown DeFormer API route."})
            if not self._is_local_request():
                return self._send_json(403, {"error": "DeFormer API is restricted to its loopback origin."})
            session_id = request_path[len(prefix):]
            if not _SESSION_NAME.fullmatch(session_id):
                return self._send_json(404, {"error": "Unknown DeFormer session."})
            handler_type = type(self)
            with handler_type._state_lock:
                session = handler_type._active_session
                if session is None or session["id"] != session_id:
                    return self._send_json(404, {"error": "Separated practice session is no longer available."})
                handler_type._active_session = None
            self._remove_session_path(session["path"])
            return self._send_json(200, {"cleared": True})

    return DeFormerWebHandler


def serve_deformer_web(base_handler: type[BaseHTTPRequestHandler], runner: Any,
                       port: int = 8001) -> None:
    """Serve the local player and optional DeFormer API on loopback only."""
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("DeFormer web port must be between 1 and 65535")
    with tempfile.TemporaryDirectory(prefix="multifx-deformer-sessions-") as temp_name:
        sessions_root = Path(temp_name)
        handler = make_handler(base_handler, runner, sessions_root)
        server = ThreadingHTTPServer(("127.0.0.1", port), handler)
        server.daemon_threads = True
        print(f"Local DeFormer practice UI: http://127.0.0.1:{server.server_port}/web/", flush=True)
        print("Only this machine can connect; audio and stems stay in the private temporary session.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopping local DeFormer practice server.", flush=True)
        finally:
            with handler._state_lock:
                active = handler._active_session
                handler._active_session = None
            if active is not None:
                handler._remove_session_path(active["path"])
            server.server_close()
