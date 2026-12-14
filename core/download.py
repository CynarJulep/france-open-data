"""HTTP download helper with atomic writes and HTML error-page rejection."""

from __future__ import annotations

from pathlib import Path
import time

import httpx

from core.manifest import sha256_file

USER_AGENT = "france-open-data/0.1 (+https://github.com/CynarJulep/france-open-data)"


def download_file(
    url: str,
    dest: Path,
    *,
    timeout: float = 60.0,
    max_retries: int = 2,
) -> tuple[str, int, str]:
    """Download a data file atomically, returning (final_url, size_bytes, sha256).

    Rejects HTML responses (e.g. error pages or CAPTCHA walls) instead of writing
    corrupt data files to disk.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest.with_suffix(dest.suffix + ".part")
    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            with httpx.Client(
                follow_redirects=True,
                timeout=timeout,
                headers={"User-Agent": USER_AGENT},
            ) as client:
                with client.stream("GET", url) as response:
                    response.raise_for_status()
                    content_type = response.headers.get("content-type", "").lower()
                    if "text/html" in content_type:
                        raise ValueError(
                            f"Unexpected text/html response for {url} (final: {response.url})"
                        )
                    with part_path.open("wb") as handle:
                        for chunk in response.iter_bytes():
                            handle.write(chunk)
                    final_url = str(response.url)

            part_path.replace(dest)
            size_bytes = dest.stat().st_size
            return final_url, size_bytes, sha256_file(dest)
        except (httpx.HTTPError, ValueError) as exc:
            last_exc = exc
            if part_path.exists():
                part_path.unlink()
            if attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    assert last_exc is not None
    raise last_exc
