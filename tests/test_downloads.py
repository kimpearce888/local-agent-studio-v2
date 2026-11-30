"""Tests for the download manager (ENG-6) with a real local server."""

import hashlib
import http.server
import threading
import unittest
from pathlib import Path

from studio.adapters.errors import ProviderError
from studio.downloads import DownloadManager, DownloadTask


def make_payload(size: int, fill: bytes = b"M") -> bytes:
    body = (fill * size)[:size]
    return body


class RangeServer:
    """A tiny local file server that honours Range (like the real sources)."""

    def __init__(self, payload: bytes, range_ok: bool = True):
        self.payload = payload
        self.range_ok = range_ok

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):  # silence
                pass

            def do_HEAD(self2):
                self2.send_response(200)
                self2.send_header("Content-Length", str(len(self_outer.payload)))
                self2.end_headers()

            def do_GET(self2):
                rng = self2.headers.get("Range")
                if rng and self_outer.range_ok:
                    start = int(rng.split("=")[1].split("-")[0])
                    data = self_outer.payload[start:]
                    self2.send_response(206)
                    self2.send_header("Content-Length", str(len(data)))
                    self2.send_header("Content-Range", f"bytes {start}-/{len(self_outer.payload)}")
                else:
                    data = self_outer.payload
                    self2.send_response(200)
                    self2.send_header("Content-Length", str(len(data)))
                self2.end_headers()
                self2.wfile.write(data)

        self_outer = self
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


class TestDownload(unittest.TestCase):
    def setUp(self):
        import tempfile

        self.tmp = Path(tempfile.mkdtemp())
        self.payload = make_payload(300_000)  # ~300 KB
        self.server = RangeServer(self.payload)
        RangeServer.url_holder = [self.server.base_url]
        self.task = DownloadTask(
            entry_id="test-model",
            url=f"{self.server.base_url}/model.gguf",
            dest=self.tmp / "model.gguf",
            expected_sha256=hashlib.sha256(self.payload).hexdigest(),
            expected_size=len(self.payload),
        )
        self.manager = DownloadManager(self.tmp)

    def tearDown(self):
        self.server.stop()

    def test_full_download_verifies(self):
        result = self.manager.download(self.task)
        self.assertTrue(result["ok"], result.get("message"))
        self.assertTrue(self.task.dest.exists())
        self.assertFalse(self.task.part_path().exists())
        self.assertEqual(hashlib.sha256(self.payload).hexdigest(),
                         hashlib.sha256(self.task.dest.read_bytes()).hexdigest())
        self.assertIn("ready", result["message"]["title"])
        self.assertEqual("DL-DONE", result["message"]["details"]["code"])

    def test_progress_reported(self):
        seen = []
        self.manager.download(self.task)
        done, total = self.manager.progress_last
        self.assertEqual(len(self.payload), done)
        self.assertEqual(len(self.payload), total)

    def test_size_mismatch_refused(self):
        task = DownloadTask(
            entry_id="test-model",
            url=self.task.url,
            dest=self.task.dest,
            expected_sha256=self.task.expected_sha256,
            expected_size=len(self.payload) + 1,
        )
        result = self.manager.download(task)
        self.assertFalse(result["ok"])
        self.assertEqual("DL-SIZE-MISMATCH", result["message"]["details"]["code"])
        self.assertFalse(self.task.dest.exists())

    def test_checksum_mismatch_deletes_the_file(self):
        task = DownloadTask(
            entry_id="test-model",
            url=self.task.url,
            dest=self.task.dest,
            expected_sha256="0" * 64,
            expected_size=len(self.payload),
        )
        result = self.manager.download(task)
        self.assertFalse(result["ok"])
        self.assertEqual("DL-CHECKSUM", result["message"]["details"]["code"])
        self.assertFalse(task.dest.exists())
        self.assertFalse(task.part_path().exists())

    def test_no_space_refused_before_anything_starts(self):
        class TinyDisk:
            def __call__(self, path):
                class Usage:
                    free = 1024  # one kilobyte free

                return Usage()

        manager = DownloadManager(self.tmp, disk_usage=TinyDisk())
        result = manager.download(self.task)
        self.assertFalse(result["ok"])
        self.assertEqual("DL-NO-SPACE", result["message"]["details"]["code"])
        self.assertFalse(self.task.dest.exists())
        self.assertFalse(self.task.part_path().exists())

    def test_immediate_pause_keeps_part_file(self):
        self.manager.pause()  # stops before the first chunk read
        paused = self.manager.download(self.task, chunk_size=50_000)
        self.assertTrue(paused.get("paused"), paused)
        self.assertEqual(0, paused["bytes_done"])
        self.assertTrue(self.task.part_path().exists())

    def test_midstream_pause_then_resume_finishes(self):
        """Pause mid-stream, resume with a Range request, verify the hash."""
        self.manager.pause_when = lambda done, total: done >= 100_000
        paused = self.manager.download(self.task, chunk_size=50_000)
        self.assertTrue(paused.get("paused"), paused)
        part_size = self.task.part_path().stat().st_size
        self.assertGreaterEqual(part_size, 100_000)
        self.assertLess(part_size, len(self.payload))

        self.manager.pause_when = None
        resumed = self.manager.download(self.task, chunk_size=50_000)
        self.assertTrue(resumed["ok"], resumed.get("message"))
        self.assertEqual(len(self.payload), self.task.dest.stat().st_size)
        self.assertEqual(hashlib.sha256(self.payload).hexdigest(),
                         hashlib.sha256(self.task.dest.read_bytes()).hexdigest())
        self.assertFalse(self.task.part_path().exists())

    def test_resume_without_range_support_restarts(self):
        """A server that ignores Range must not corrupt the file."""
        self.manager.pause()
        self.manager.download(self.task, chunk_size=50_000)
        self.assertTrue(self.task.part_path().exists())

        self.server.range_ok = False  # pretend the source forgot ranges
        result = self.manager.download(self.task, chunk_size=50_000)
        self.assertTrue(result["ok"], result.get("message"))
        self.assertEqual(len(self.payload), self.task.dest.stat().st_size)

    def test_unreachable_network_message(self):
        task = DownloadTask(
            entry_id="test-model",
            url="http://127.0.0.1:1/model.gguf",
            dest=self.task.dest,
            expected_sha256=self.task.expected_sha256,
            expected_size=len(self.payload),
        )
        result = self.manager.download(task)
        self.assertFalse(result["ok"])
        self.assertEqual("UNREACHABLE", result["message"]["details"]["code"])


if __name__ == "__main__":
    unittest.main()
