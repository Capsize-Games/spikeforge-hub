# spikeforge-hub

[![CI](https://github.com/Capsize-Games/spikeforge-hub/actions/workflows/ci.yml/badge.svg)](https://github.com/Capsize-Games/spikeforge-hub/actions/workflows/ci.yml)
[![Discord](https://img.shields.io/badge/Discord-Join%20the%20community-5865F2?logo=discord&logoColor=white)](https://capsizegames.com/discord)
[![Status: pre-1.0](https://img.shields.io/badge/status-pre--1.0-orange.svg)](https://github.com/Capsize-Games/spikeforge-hub)
[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-blue.svg)](LICENSE)
[![Python 3.11–3.13](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-3776AB.svg)](https://www.python.org/downloads/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/Capsize-Games/spikeforge-hub/blob/main/CONTRIBUTING.md)

Curated spiking-neural-network (SNN) model hub for
[spikeforge](https://github.com/Capsize-Games/spikeforge): the offline catalog
plus the cache, download, verification, and import funnel that turns a hub
entry into a loaded `spikeforge` model.

## Features

- **Curated offline catalog**: a reviewed allow-list of SNN models that loads
  and can be filtered or searched with no network access.
- **Hugging Face access**: isolated `huggingface_hub` integration for
  downloading `hf_repo` snapshots, kept separate so the offline catalog works
  without it.
- **Cache and verified downloads**: on-disk cache with checksum and size
  verification.
- **Inspect/compat/promote funnel**: `inspect` describes an artifact, `compat`
  gates it against a topology, and `import` promotes it into a loaded
  `spikeforge` model. Every CLI command prints JSON, so `import` doubles as a
  CI gate.

`spikeforge-hub` owns the `spikeforge_hub` import root:

- `spikeforge_hub.catalog` / `spikeforge_hub.entry`: the curated catalog and
  its schema. See [`spikeforge_hub/CURATION.md`](spikeforge_hub/CURATION.md)
  for the policy that decides what may be added to it.
- `spikeforge_hub.cache` / `spikeforge_hub.downloads` / `spikeforge_hub.hf_api`:
  on-disk cache and Hugging Face access.
- `spikeforge_hub.inspect` / `spikeforge_hub.compat` / `spikeforge_hub.import_model`:
  the inspect/compat/promote import funnel.
- `spikeforge_hub.cli`: the `spikeforge-hub` console script.

## Installation

```bash
pip install spikeforge-hub
```

`spikeforge-hub` is pre-1.0 and needs Python 3.11–3.13 (matching
`requires-python >=3.11` in `pyproject.toml`). The canonical release
publisher is the
[`spikeforge` monorepo](https://github.com/Capsize-Games/spikeforge):
PyPI `spikeforge-hub` builds from `packages/spikeforge-hub` there. See
[`docs/RELEASE.md`](docs/RELEASE.md) for the full ownership and release
policy and the supported dependency matrix (canonical authority:
`compatibility.json` in the monorepo).

This repository is a source mirror of that path, intentionally frozen at
`0.1.0` while the monorepo-published distribution has moved on. Install the
matrix core first:

```bash
pip install "spikeforge~=0.6.3"
pip install "git+https://github.com/Capsize-Games/spikeforge-hub.git@main"
```

If the PyPI window is paused, fall back to the monorepo source for core:

```bash
pip install "git+https://github.com/Capsize-Games/spikeforge.git@main#subdirectory=packages/spikeforge"
```

### Release policy

This mirror has no release workflow and publishes nothing itself: no PyPI
artifacts and no GitHub releases. Install released versions from PyPI
`spikeforge-hub` (built from the monorepo) or from source here. The empty
Releases tab on this repository is intentional, not abandonment.

## Usage

List the curated catalog (works offline):

```bash
spikeforge-hub list
```

Trimmed real output (captured on a dev install with `spikeforge` core 0.5.0;
10 entries, no validation issues; full cards also carry availability and
cache state):

```json
{
  "entries": [
    {"id": "nir/fc_legacy", "name": "Legacy FC LIF (fc_legacy)"},
    {"id": "nir/fc_small", "name": "Small FC LIF (fc_small)"},
    {"id": "nir/conv_net", "name": "Convolutional LIF (conv_net)"}
  ],
  "issues": []
}
```

Filter it, search it, inspect an artifact, and import a compatible model:

```bash
spikeforge-hub list --framework nir
spikeforge-hub search fc_small --limit 3
spikeforge-hub inspect nir/fc_small
spikeforge-hub import nir/fc_small --topology fc_small
```

Trimmed `inspect` output for `nir/fc_small` (a bundled NIR graph rendered
from the shipped preset; the full JSON also includes `path`, `keys`, and the
`nodes` (13 items) and `edges` (14 items) lists):

```json
{
  "kind": "nir_graph",
  "notes": ["NIR graph with 13 nodes and 14 edges"]
}
```

Real `import` verdict (same core): `exact` on topology `fc_small`,
`promoted: true`, weights `loaded 4 tensors`, drift check
`within_tolerance: true`.

Every command prints JSON on success. `import` exits non-zero when the
verdict is `incompatible`, while still printing the JSON report with named
mismatches.

The same funnel from Python (top-level API, no submodule import needed):

```python
import spikeforge_hub

cards = spikeforge_hub.catalog()          # 10 entry cards, offline
print(len(cards), cards[1]["id"])         # 10 nir/fc_small

report = spikeforge_hub.inspect("nir/fc_small")
print(report["kind"], len(report["nodes"]))  # nir_graph 13

result = spikeforge_hub.import_model(
    "nir/fc_small", topology="fc_small", promote=False
)
print(result["verdict"]["verdict"])  # exact
```

## Community and support

- Chat: [Discord](https://capsizegames.com/discord).
- Bugs, feature requests, and catalog proposals: use the
  [issue templates](.github/ISSUE_TEMPLATE/). There is a dedicated
  catalog-entry form spelling out the verification
  [`CURATION.md`](spikeforge_hub/CURATION.md) requires.
- Security reports: see [SECURITY.md](SECURITY.md) (private, not public
  issues).

## Contributing

Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the curation policy in
[`spikeforge_hub/CURATION.md`](spikeforge_hub/CURATION.md). The natural
first contribution here is catalog curation. Good first issues are labelled
`good first issue` / `help wanted`.

```bash
pip install "spikeforge~=0.6.3"
pip install -e ".[dev,nir]"
ruff check .
pytest
```

Changes to the release-relevant files are guarded by
`tests/test_release_policy.py` (core pin, Python floor, CI matrix).

## License

BSD-3-Clause. See [`LICENSE`](LICENSE). `spikeforge-hub` is an extracted
component of the `spikeforge` toolkit rather than an independent research
artifact, so it has no `CITATION.cff` of its own. To cite the project, use
the [`spikeforge` repository](https://github.com/Capsize-Games/spikeforge).
See [CHANGELOG.md](CHANGELOG.md) for notable changes.
