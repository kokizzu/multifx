from __future__ import annotations

from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import tempfile
import threading
from pathlib import Path
import unittest
import wave

from deformer_practice import STEM_IDS
from deformer_web_server import make_handler


class QuietHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, _format: str, *_args: object) -> None:
        return


class FakeRunner:
    max_input_bytes = 16
    max_duration_seconds = 60.0
    device = "cpu"
    checkpoint_sha256 = "a" * 64
    model_load_seconds = 0.25

    def __init__(self) -> None:
        self.calls = 0
        self.fail = False

    def separate_file(self, input_path: Path, output_root: Path) -> dict[str, object]:
        if self.fail:
            raise RuntimeError("injected local inference failure")
        self.calls += 1
        session_dir = output_root / f"deformer-{self.calls:032x}"
        session_dir.mkdir(mode=0o700)
        stems: list[dict[str, object]] = []
        frames = 4410
        for stem_id in STEM_IDS:
            filename = f"{stem_id}.wav"
            path = session_dir / filename
            with wave.open(str(path), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(44_100)
                output.writeframes(b"\0\0" * frames)
            stems.append({"id": stem_id, "filename": filename, "path": str(path), "frames": frames})
        return {
            "session_directory": str(session_dir),
            "sample_rate": 44_100,
            "channels": 1,
            "source_channels": 1,
            "frames": frames,
            "duration_seconds": frames / 44_100,
            "model_load_seconds": self.model_load_seconds,
            "separation_seconds": 0.125,
            "processing_seconds": 0.2,
            "cpu_seconds": 0.05,
            "checkpoint_sha256": self.checkpoint_sha256,
            "device": self.device,
            "peak_host_rss_bytes": 100_000,
            "host_rss_growth_bytes_since_model_load": 0,
            "model_accelerator_memory_bytes": None,
            "peak_accelerator_memory_bytes": None,
            "stems": stems,
        }


class DeFormerWebServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="multifx-deformer-web-test-")
        self.addCleanup(self.temporary.cleanup)
        self.sessions_root = Path(self.temporary.name)
        self.runner = FakeRunner()
        handler = make_handler(QuietHandler, self.runner, self.sessions_root)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)
        self.origin = f"http://127.0.0.1:{self.server.server_port}"

    def stop_server(self) -> None:
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=5)
            self.server = None

    def request(self, method: str, path: str, body: bytes | None = None,
                headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], bytes]:
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            response_headers = {name.lower(): value for name, value in response.getheaders()}
            return response.status, response_headers, response.read()
        finally:
            connection.close()

    def upload(self, filename: str = "practice.wav", body: bytes = b"local audio") -> tuple[int, dict[str, object]]:
        from urllib.parse import quote

        status, _headers, response = self.request(
            "POST",
            "/api/deformer/separate",
            body,
            {
                "Content-Type": "application/octet-stream",
                "Content-Length": str(len(body)),
                "Origin": self.origin,
                "X-Audio-Filename": quote(filename, safe=""),
            },
        )
        return status, json.loads(response)

    def test_status_upload_isolation_and_clear_use_private_ordered_session(self) -> None:
        status, _headers, response = self.request("GET", "/api/deformer/status")
        payload = json.loads(response)
        self.assertEqual(status, 200, json.loads(response))
        self.assertTrue(payload["available"])
        self.assertIsNone(payload["session"])

        upload_status, uploaded = self.upload("Practice Melody.wav")
        session = uploaded["session"]
        self.assertEqual(upload_status, 201)
        self.assertEqual(session["source_name"], "Practice Melody.wav")
        self.assertEqual([stem["id"] for stem in session["stems"]], list(STEM_IDS))
        self.assertEqual(session["device"], "cpu")
        self.assertEqual(session["checkpoint_sha256"], "a" * 64)
        self.assertEqual(session["processing_seconds"], 0.2)
        self.assertEqual(session["cpu_core_percent"], 25.0)

        status, _headers, response = self.request(
            "GET", f"/api/deformer/sessions/{session['id']}/stems/e_guitar.wav"
        )
        self.assertEqual(status, 200)
        self.assertEqual(_headers["content-type"], "audio/wav")
        self.assertTrue(response.startswith(b"RIFF"))

        status, _headers, response = self.request(
            "DELETE", f"/api/deformer/sessions/{session['id']}",
            headers={"Origin": self.origin},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(response), {"cleared": True})
        self.assertFalse((self.sessions_root / session["id"]).exists())
        status, _headers, response = self.request("GET", "/api/deformer/status")
        self.assertIsNone(json.loads(response)["session"])

    def test_new_session_replaces_and_removes_only_the_previous_session(self) -> None:
        first_status, first = self.upload()
        second_status, second = self.upload("another.wav")
        self.assertEqual(first_status, 201)
        self.assertEqual(second_status, 201)
        self.assertFalse((self.sessions_root / first["session"]["id"]).exists(),
                         f"first session remained: {first!r}; active={self.server.RequestHandlerClass._active_session!r}")
        self.assertTrue((self.sessions_root / second["session"]["id"]).is_dir())
        status, _headers, response = self.request("GET", "/api/deformer/status")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(response)["session"]["id"], second["session"]["id"])

    def test_rejects_wrong_host_origin_size_content_type_and_extension(self) -> None:
        body = b"audio"
        common = {
            "Content-Type": "application/octet-stream",
            "Content-Length": str(len(body)),
            "Origin": self.origin,
            "X-Audio-Filename": "practice.wav",
        }
        status, _headers, _response = self.request(
            "POST", "/api/deformer/separate", body,
            {**common, "Host": f"evil.example:{self.server.server_port}"},
        )
        self.assertEqual(status, 403)
        status, _headers, _response = self.request(
            "POST", "/api/deformer/separate", body,
            {**common, "Origin": "http://evil.example"},
        )
        self.assertEqual(status, 403)
        status, _payload = self.upload(body=b"x" * (self.runner.max_input_bytes + 1))
        self.assertEqual(status, 413)
        status, _headers, _response = self.request(
            "POST", "/api/deformer/separate", body,
            {**common, "Content-Type": "text/plain"},
        )
        self.assertEqual(status, 415)
        status, _payload = self.upload("practice.mp3", body)
        self.assertEqual(status, 415)
        self.assertEqual(self.runner.calls, 0)

    def test_rejects_encoded_path_filename_and_failed_inference_without_session_leak(self) -> None:
        from urllib.parse import quote

        bad_name = quote("../escape.wav", safe="")
        body = b"audio"
        status, _headers, response = self.request(
            "POST", "/api/deformer/separate", body,
            {
                "Content-Type": "application/octet-stream",
                "Content-Length": str(len(body)),
                "Origin": self.origin,
                "X-Audio-Filename": bad_name,
            },
        )
        self.assertEqual(status, 400)
        self.runner.fail = True
        status, payload = self.upload()
        self.assertEqual(status, 422)
        self.assertEqual(payload["kind"], "RuntimeError")
        self.assertEqual(list(self.sessions_root.iterdir()), [])

    def test_rejects_unknown_stem_and_missing_session(self) -> None:
        status, _headers, response = self.request(
            "GET", "/api/deformer/sessions/deformer-00000000000000000000000000000000/stems/other.wav"
        )
        self.assertEqual(status, 404)
        self.assertIn("error", json.loads(response))


if __name__ == "__main__":
    unittest.main()
