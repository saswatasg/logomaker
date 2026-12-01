"""Shared helpers for the library builder: polite HTTP with throttling and back-off, JSONL files, slugs.

The builder is not part of the skill. It rebuilds `skills/noun-to-mark/assets/library/` from the open sources listed
in `tools/library/README.md`.
"""
import http.client
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Wikimedia's User-Agent policy asks bulk clients for contact details; anonymous clients are throttled hard.
# Set WIKIMEDIA_CONTACT (an email or URL) in your environment when running the builder. It's never stored in the repo.
_CONTACT = os.environ.get("WIKIMEDIA_CONTACT", "").strip()
USER_AGENT = "NounToMarkLibraryBuilder/1.0 (open-licence logo reference library%s)" % (
    "; " + _CONTACT if _CONTACT else "")
COMMONS_API = "https://commons.wikimedia.org/w/api.php"


class Throttle:
    """Minimum interval between requests that adapts: slower after a 429, gradually back to the base pace."""

    def __init__(self, interval, max_interval=15.0):
        self.base = self.interval = interval
        self.max = max_interval
        self.last = 0.0

    def wait(self):
        delta = time.time() - self.last
        if delta < self.interval:
            time.sleep(self.interval - delta)
        self.last = time.time()

    def penalize(self):
        self.interval = min(self.max, max(self.interval * 1.6, self.base + 0.5))

    def reward(self):
        self.interval = max(self.base, self.interval * 0.97)


def http_get(url, throttle=None, timeout=60, tries=8, binary=False):
    """GET with retries; honours Retry-After on 429/503 and backs off exponentially."""
    delay = 5.0
    for attempt in range(tries):
        if throttle:
            throttle.wait()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if throttle:
                throttle.reward()
            return data if binary else data.decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                if throttle:
                    throttle.penalize()
                retry = e.headers.get("Retry-After")
                wait = float(retry) if retry and retry.isdigit() else delay
                print("  HTTP %d, waiting %.0fs" % (e.code, wait), flush=True)
                time.sleep(min(wait, 300))
                delay = min(delay * 2, 300)
                continue
            if e.code == 404:
                return None
            raise
        except (urllib.error.URLError, OSError, http.client.HTTPException) as e:  # incl. socket.timeout, resets
            print("  network error (%s), retrying in %.0fs" % (e, delay), flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 300)
    raise RuntimeError("giving up on %s" % url)


def commons_api(params, throttle):
    """One Commons API call (JSON), retrying on maxlag."""
    params = dict(params, format="json", formatversion="2", maxlag="5")
    url = COMMONS_API + "?" + urllib.parse.urlencode(params)
    for _ in range(20):
        data = json.loads(http_get(url, throttle))
        err = data.get("error")
        if err and err.get("code") == "maxlag":
            time.sleep(10)
            continue
        if err:
            raise RuntimeError("API error: %s" % err)
        return data
    raise RuntimeError("maxlag never cleared")


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    out = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def append_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def slugify(text, max_len=80):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return (text[:max_len].rstrip("-")) or "logo"
