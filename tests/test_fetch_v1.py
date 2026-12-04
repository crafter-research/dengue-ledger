from __future__ import annotations

import json
from pathlib import Path

import pytest

from dengue_ledger.fetch import (
    ValidationError,
    check_retrograde_cut,
    extract_cut_ts,
    fetch_sala_diaria,
    validate_sala_html,
)


def _make_valid_html(cut_label: str = "03-12-2026 08:00", extra_tag: str = "") -> bytes:
    widgets = "\n".join(
        f'<script type="application/json" data-for="htmlwidget-{i}">{{"x": {{}}}}</script>'
        for i in range(38)
    )
    padding = "<!-- pad -->" * 450_000
    body = (
        "<!DOCTYPE html><html><head><title>SALA SITUACIONAL DIARIA DE DENGUE</title></head>"
        f"<body><h1>SALA SITUACIONAL DIARIA DE DENGUE</h1><p>Actualizado al {cut_label}</p>"
        f"{extra_tag}{widgets}{padding}</body></html>"
    )
    return body.encode("utf-8")


def test_truncated_html_rejected() -> None:
    short = b"<html><body>SALA SITUACIONAL DIARIA DE DENGUE"
    with pytest.raises(ValidationError, match="truncado"):
        validate_sala_html(short)


def test_missing_closing_html_tag_rejected() -> None:
    raw = _make_valid_html()[:-20]
    with pytest.raises(ValidationError, match="</html>"):
        validate_sala_html(raw)


def test_extract_cut_ts_formats_pet_iso() -> None:
    html = "<p>Actualizado al 03-12-2026 08:00 horas</p>"
    assert extract_cut_ts(html) == "2026-12-03T08:00:00-05:00"


def test_extract_cut_ts_after_large_head_bold_date() -> None:
    html = "<head>" + ("x" * 200_000) + "</head><body><div><b>03-12-2026</b></div></body>"
    assert extract_cut_ts(html) == "2026-12-03"


def test_dedupe_same_sha256_returns_unchanged(tmp_path: Path) -> None:
    (tmp_path / "PREREG.md").write_text("# prereg\n", encoding="utf-8")
    seed = tmp_path / "seed.html"
    seed.write_bytes(_make_valid_html("03-12-2026 08:00"))

    r1 = fetch_sala_diaria(tmp_path, local_seed=seed, stamp_ots=False)
    assert r1.status == "captured"
    assert r1.widgets_count == 38
    assert r1.cut_ts == "2026-12-03T08:00:00-05:00"
    assert (tmp_path / "raw" / f"{r1.sha256}.html.gz").exists()

    r2 = fetch_sala_diaria(tmp_path, local_seed=seed, stamp_ots=False)
    assert r2.status == "unchanged"
    lines = (tmp_path / "data" / "hashes.jsonl").read_text("utf-8").splitlines()
    assert len(lines) == 1

    status = json.loads(
        (tmp_path / "data" / "public_bundle" / "status.json").read_text("utf-8")
    )
    assert status["state"] == "fresh"
    assert status["versions_captured"] == 1


def test_retrograde_cut_ts_flags_anomaly(tmp_path: Path) -> None:
    assert (
        check_retrograde_cut(
            "2026-12-03T08:00:00-05:00",
            "2026-12-02T08:00:00-05:00",
        )
        is not None
    )
    (tmp_path / "PREREG.md").write_text("# prereg\n", encoding="utf-8")
    s1 = tmp_path / "s1.html"
    s2 = tmp_path / "s2.html"
    s1.write_bytes(_make_valid_html("03-12-2026 08:00", "<!-- v1 -->"))
    s2.write_bytes(_make_valid_html("02-12-2026 08:00", "<!-- v2 -->"))

    fetch_sala_diaria(tmp_path, local_seed=s1, stamp_ots=False)
    r2 = fetch_sala_diaria(tmp_path, local_seed=s2, stamp_ots=False)
    assert r2.status == "captured"
    assert r2.anomaly is not None and r2.anomaly.startswith("retrograde_cut_ts:")
