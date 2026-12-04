from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

END_DATE_EPIWEEK = "SE 26 de 2027 (oráculo cierra SE 34 de 2027)"


def load_last_entry(root: Path) -> dict[str, Any] | None:
    hashes_path = root / "data" / "hashes.jsonl"
    if not hashes_path.exists():
        return None
    lines = [ln.strip() for ln in hashes_path.read_text("utf-8").splitlines() if ln.strip()]
    if not lines:
        return None
    return json.loads(lines[-1])


def stamp_file_ots(target: Path, out_ots: Path) -> bool:
    """Create an OpenTimestamps receipt (.ots) for target without failing capture on network hiccup."""
    out_ots.parent.mkdir(parents=True, exist_ok=True)
    ots_bin = Path(sys.executable).parent / "ots"
    cmd = [str(ots_bin) if ots_bin.exists() else "ots", "stamp", str(target)]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        generated = Path(f"{target}.ots")
        if res.returncode == 0 and generated.exists():
            out_ots.write_bytes(generated.read_bytes())
            generated.unlink(missing_ok=True)
            return True
    except (OSError, subprocess.SubprocessError):
        return False
    return False


def compute_freshness(fetched_at_utc: str | None) -> str:
    if not fetched_at_utc:
        return "down"
    try:
        dt = datetime.fromisoformat(fetched_at_utc.replace("Z", "+00:00"))
        age_h = (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
        if age_h <= 48.0:
            return "fresh"
        if age_h <= 168.0:
            return "stale"
        return "down"
    except ValueError:
        return "stale"


def write_status_bundle(
    root: Path,
    latest: dict[str, Any] | None,
    *,
    checked_at: str,
) -> Path:
    bundle_dir = root / "data" / "public_bundle"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    prereg_path = root / "PREREG.md"
    prereg_sha = (
        hashlib.sha256(prereg_path.read_bytes()).hexdigest()
        if prereg_path.exists()
        else None
    )
    hashes_path = root / "data" / "hashes.jsonl"
    total_versions = (
        sum(1 for ln in hashes_path.read_text("utf-8").splitlines() if ln.strip())
        if hashes_path.exists()
        else 0
    )
    status_obj = {
        "project": "X2 / dengue-ledger",
        "state": compute_freshness(latest.get("fetched_at_utc") if latest else None),
        "last_checked_utc": checked_at,
        "versions_captured": total_versions,
        "latest": latest,
        "prereg_sha256": prereg_sha,
        "end_date": END_DATE_EPIWEEK,
        "signer_status": "pending_external_epidemiologist",
        "privacy_notice": "Raw HTML retained in private storage only; public artifacts contain hashes and 25-department aggregates (Ley 29733).",
    }
    status_path = bundle_dir / "status.json"
    status_path.write_text(
        json.dumps(status_obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return status_path


def append_hash_and_stamp(
    root: Path,
    entry: dict[str, Any],
    *,
    stamp_ots: bool = True,
) -> None:
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    hashes_path = data_dir / "hashes.jsonl"
    with hashes_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n")

    manifest_path = data_dir / "manifest.json"
    all_entries = [
        json.loads(ln)
        for ln in hashes_path.read_text("utf-8").splitlines()
        if ln.strip()
    ]
    manifest = {
        "schema_version": "1.0",
        "project": "X2 / dengue-ledger",
        "end_date": END_DATE_EPIWEEK,
        "count": len(all_entries),
        "latest": entry,
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if stamp_ots:
        day = entry["fetched_at_utc"][:10]
        stamp_file_ots(hashes_path, root / "proofs" / f"hashes-{day}.ots")
        prereg = root / "PREREG.md"
        prereg_ots = root / "proofs" / "PREREG.md.ots"
        if prereg.exists() and not prereg_ots.exists():
            stamp_file_ots(prereg, prereg_ots)

    write_status_bundle(root, entry, checked_at=entry["fetched_at_utc"])
