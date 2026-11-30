"""HTTP streaming for model downloads (ENG-6).

Lives in the adapters layer because it speaks HTTP, like everything that
reaches outside the app. The orchestration (resume bookkeeping, hash
checking, disk space) stays in `studio/downloads.py`; this module only
moves bytes to a part file and reports progress.
"""

from __future__ import annotations

import urllib.error
import urllib.request

from .errors import ProviderError

CHUNK_SIZE = 256 * 1024


def content_length(url: str, timeout: float = 5.0) -> int | None:
    """The advertised size of the download, when the server says one."""
    req = urllib.request.Request(url, method="HEAD")
    req.timeout = timeout
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.headers.get("Content-Length")
            return int(raw) if raw else None
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as exc:
        raise ProviderError("UNREACHABLE", str(exc)[:120]) from exc


def stream_to_file(
    url: str,
    part_path,
    start_byte: int = 0,
    chunk_size: int = CHUNK_SIZE,
    progress=None,          # callable(bytes_done, total_or_None)
    should_stop=None,       # callable() -> True pauses the download
    timeout: float = 10.0,
    opener=urllib.request.urlopen,
) -> dict:
    """Stream the file into ``part_path``, resuming from ``start_byte``.

    Returns {"bytes_done", "total", "resumed"}; raises ProviderError for
    network trouble. A pause simply stops the stream - the part file keeps
    what arrived, and the next call resumes from there.
    """
    headers = {"Range": f"bytes={start_byte}-"} if start_byte > 0 else {}
    req = urllib.request.Request(url, headers=headers)
    req.timeout = timeout
    try:
        resp = opener(req)
    except urllib.error.HTTPError as exc:
        code = "AUTH" if exc.code in (401, 403) else "SERVER_ERROR"
        raise ProviderError(code, f"HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise ProviderError("UNREACHABLE", str(exc)[:120]) from exc

    with resp:
        resumed = start_byte > 0 and getattr(resp, "status", 200) == 206
        total_raw = resp.headers.get("Content-Length")
        total = int(total_raw) + start_byte if (resumed and total_raw) else (
            int(total_raw) if total_raw else None
        )
        mode = "ab" if resumed else "wb"
        done = start_byte if resumed else 0
        with open(part_path, mode) as out:
            while True:
                if should_stop is not None and should_stop():
                    return {"bytes_done": done, "total": total, "resumed": resumed,
                            "paused": True}
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if progress is not None:
                    progress(done, total)
    return {"bytes_done": done, "total": total, "resumed": resumed, "paused": False}
