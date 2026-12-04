<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/mark-dark.svg">
  <img alt="Crafter Research" src="brand/mark-light.svg" width="56">
</picture>

# dengue-ledger

Immutable hourly archive of CDC Peru dengue reports and preregistered prospective scoring ledger (`X2`).

[![essay](https://img.shields.io/badge/essay-crafter.ing%2Fdengue-cfe7d2?style=flat-square&labelColor=07100d)](https://crafter.ing/dengue)
[![dashboard](https://img.shields.io/badge/map-573_INEI_districts-cfe7d2?style=flat-square&labelColor=07100d)](https://crafter.ing/dengue/dashboard)
[![ci](https://img.shields.io/github/actions/workflow/status/crafter-research/dengue-ledger/fetch-hourly.yml?branch=main&label=hourly%20capture&style=flat-square&color=cfe7d2&labelColor=07100d)](https://github.com/crafter-research/dengue-ledger/actions/workflows/fetch-hourly.yml)

</div>

Peru's daily dengue dashboard (`sala_diaria_dengue.html`, CDC Peru) overwrites itself every day with no public version history. This repository polls it hourly with conditional HTTP requests, records every changed cut with a `sha256` hash and an OpenTimestamps receipt, and evaluates preregistered delay-correction and forecast models (`B0`, `B1`, `B2`) on out-of-sample counts through epidemiological week 26 of 2027.

- **Research note**: [crafter.ing/dengue](https://crafter.ing/dengue) (alias [dengue.crafter.ing](https://dengue.crafter.ing))
- **Territorial observatory**: [crafter.ing/dengue/dashboard](https://crafter.ing/dengue/dashboard) (573 INEI districts, client-side geolocation, NTS 211 pediatric guidance)
- **Preregistration**: [`PREREG.md`](PREREG.md), sealed in [`proofs/PREREG.md.ots`](proofs/PREREG.md.ots)

## Run

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run pytest -q
uv run python -m dengue_ledger.fetch --once
```

## Layout

- `PREREG.md`: protocol, target (`confirmed + probable`), 25 canonical regions, `B0`/`B1`/`B2` hypotheses, and kill criteria
- `src/dengue_ledger/`: conditional fetcher (`fetch.py`), private R2 uploader (`storage.py`), OpenTimestamps wrapper (`anchor.py`)
- `data/`: public append-only `hashes.jsonl`, `manifest.json`, and `public_bundle/status.json`
- `proofs/`: `.ots` receipts for `PREREG.md` and `data/hashes.jsonl`
- `docs/`: Ley 27806 public information request drafts for CDC Peru and Lima DIRIS
- `.github/workflows/fetch-hourly.yml`: hourly capture workflow

Raw CDC HTML snapshots stay out of git (`.gitignore`) and upload only to a private bucket when `R2_*` secrets are configured, as a precaution while legal review on Ley 29733 is pending.

## License and authorship

Code is MIT; text and public aggregates are CC BY 4.0. Engineering and data methods are signed by Crafter Research, Lima; epidemiological claims await external domain sign-off as specified in `PREREG.md`.
