from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

from .anchor import append_hash_and_stamp, load_last_entry, write_status_bundle
from .storage import put_raw_private

SALA_URL = "https://app7.dge.gob.pe/maps2/sala_diaria_dengue.html"
MIN_BYTES = 5_000_000
EXPECTED_MARKER = "SALA SITUACIONAL"
WIDGET_PATTERN = re.compile(
    r'<script type="application/json" data-for="htmlwidget-[^"]+">'
)
CUT_TS_PATTERNS = [
    re.compile(
        r"Actualizado\s+al\s+(\d{2}[-/]\d{2}[-/]\d{4})\s*(?:a\s+las\s+)?(\d{2}:\d{2})?",
        re.I,
    ),
    re.compile(r"(\d{2}-\d{2}-\d{4})\s+(\d{2}:\d{2})\s*(?:horas|hrs|PET)?", re.I),
    re.compile(r"<b>(\d{2}-\d{2}-\d{4})</b>", re.I),
]


class ValidationError(RuntimeError):
    """Raised when the downloaded CDC HTML fails structural integrity contracts."""


@dataclass(frozen=True)
class FetchResult:
    status: str  # "captured" | "unchanged" | "not_modified"
    sha256: str | None
    cut_ts: str | None
    last_modified: str | None
    content_bytes: int
    widgets_count: int
    anomaly: str | None = None
    storage_uri: str | None = None


def extract_cut_ts(html: str) -> str | None:
    head_end = html.find("</head>")
    search_space = html[head_end:] if head_end != -1 else html
    for pat in CUT_TS_PATTERNS:
        m = pat.search(search_space)
        if m:
            date_s = m.group(1).replace("/", "-")
            time_s = m.group(2) if m.lastindex and m.lastindex >= 2 and m.group(2) else None
            try:
                if time_s:
                    dt = datetime.strptime(f"{date_s} {time_s}", "%d-%m-%Y %H:%M")
                    return dt.strftime("%Y-%m-%dT%H:%M:00-05:00")
                dt = datetime.strptime(date_s, "%d-%m-%Y")
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                return f"{date_s} {time_s}" if time_s else date_s
    return None


def validate_sala_html(raw_bytes: bytes) -> tuple[str, int, str | None]:
    if len(raw_bytes) < MIN_BYTES:
        raise ValidationError(
            f"HTML truncado: {len(raw_bytes)} bytes (< {MIN_BYTES})"
        )
    tail = raw_bytes[-4096:].decode("utf-8", errors="ignore").lower()
    if "</html>" not in tail:
        raise ValidationError("HTML incompleto: falta etiqueta de cierre </html>")

    html = raw_bytes.decode("utf-8", errors="replace")
    if EXPECTED_MARKER not in html[:150_000].upper():
        raise ValidationError(
            f"Firma esperada ausente en cabecera: {EXPECTED_MARKER}"
        )

    widgets_count = len(WIDGET_PATTERN.findall(html))
    if widgets_count < 30:
        raise ValidationError(
            f"Drift o truncamiento: solo {widgets_count} htmlwidgets (< 30)"
        )

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    cut_ts = extract_cut_ts(html)
    return sha256, widgets_count, cut_ts


def check_retrograde_cut(prev_cut: str | None, new_cut: str | None) -> str | None:
    if not prev_cut or not new_cut:
        return None
    try:
        prev_dt = datetime.fromisoformat(prev_cut)
        new_dt = datetime.fromisoformat(new_cut)
        if new_dt < prev_dt:
            return f"retrograde_cut_ts:{new_cut}<{prev_cut}"
    except ValueError:
        return None
    return None


def fetch_sala_diaria(
    root: Path,
    *,
    url: str = SALA_URL,
    local_seed: Path | None = None,
    stamp_ots: bool = True,
    timeout: float = 60.0,
) -> FetchResult:
    last_entry = load_last_entry(root)
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if local_seed is not None:
        raw_bytes = local_seed.read_bytes()
        last_modified = os.environ.get("SALA_LAST_MODIFIED") or None
    else:
        headers = {
            "User-Agent": "CrafterResearch-DengueLedger/0.1 (+https://crafter.ing/dengue)",
            "Accept-Encoding": "gzip",
        }
        if last_entry and last_entry.get("last_modified"):
            headers["If-Modified-Since"] = str(last_entry["last_modified"])

        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code == 304:
                write_status_bundle(root, last_entry, checked_at=fetched_at)
                return FetchResult(
                    status="not_modified",
                    sha256=last_entry.get("sha256") if last_entry else None,
                    cut_ts=last_entry.get("cut_ts") if last_entry else None,
                    last_modified=last_entry.get("last_modified") if last_entry else None,
                    content_bytes=int(last_entry.get("content_bytes", 0)) if last_entry else 0,
                    widgets_count=int(last_entry.get("widgets_count", 0)) if last_entry else 0,
                )
            resp.raise_for_status()
            raw_bytes = resp.content
            if raw_bytes[:2] == b"\x1f\x8b":
                raw_bytes = gzip.decompress(raw_bytes)
            last_modified = resp.headers.get("Last-Modified")

    sha256, widgets_count, cut_ts = validate_sala_html(raw_bytes)

    if last_entry and last_entry.get("sha256") == sha256:
        write_status_bundle(root, last_entry, checked_at=fetched_at)
        return FetchResult(
            status="unchanged",
            sha256=sha256,
            cut_ts=cut_ts or last_entry.get("cut_ts"),
            last_modified=last_modified or last_entry.get("last_modified"),
            content_bytes=len(raw_bytes),
            widgets_count=widgets_count,
        )

    anomaly = check_retrograde_cut(
        last_entry.get("cut_ts") if last_entry else None,
        cut_ts,
    )
    storage_uri = put_raw_private(root, sha256, raw_bytes)
    entry = {
        "snapshot_id": f"{fetched_at[:10]}-{sha256[:12]}",
        "fetched_at_utc": fetched_at,
        "cut_ts": cut_ts,
        "last_modified": last_modified,
        "content_bytes": len(raw_bytes),
        "sha256": sha256,
        "widgets_count": widgets_count,
        "anomaly": anomaly,
        "source_url": url,
    }
    append_hash_and_stamp(root, entry, stamp_ots=stamp_ots)
    return FetchResult(
        status="captured",
        sha256=sha256,
        cut_ts=cut_ts,
        last_modified=last_modified,
        content_bytes=len(raw_bytes),
        widgets_count=widgets_count,
        anomaly=anomaly,
        storage_uri=storage_uri,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Captura inmutable de sala_diaria_dengue.html (V1)"
    )
    parser.add_argument("--once", action="store_true", help="Ejecuta una captura")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Directorio raíz del repo dengue-ledger",
    )
    parser.add_argument(
        "--seed-file",
        type=Path,
        default=None,
        help="Archivo HTML local ya descargado (para pruebas o ingesta offline)",
    )
    parser.add_argument(
        "--no-ots",
        action="store_true",
        help="Omitir sellado OpenTimestamps",
    )
    args = parser.parse_args()
    res = fetch_sala_diaria(
        args.root,
        local_seed=args.seed_file,
        stamp_ots=not args.no_ots,
    )
    print(json.dumps(res.__dict__, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
