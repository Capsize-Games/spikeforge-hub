# Contributing to spikeforge-hub

Thanks for helping curate the SpikeForge model hub. This repo owns the
`spikeforge_hub` import root: the curated offline catalog, the on-disk cache,
Hugging Face access, verification, and the inspect/compat/promote import
funnel that turns a hub entry into a loaded `spikeforge` model.

## Ground rules

- The canonical publisher is the
  [`Capsize-Games/spikeforge`](https://github.com/Capsize-Games/spikeforge)
  monorepo: PyPI `spikeforge-hub` builds from `packages/spikeforge-hub`
  there. This repository is a source mirror: it has no release workflow
  and publishes nothing itself. See [`docs/RELEASE.md`](docs/RELEASE.md).
- Keep hub-to-core dependency direction: the hub may depend on `spikeforge`
  core, core never depends on the hub.
- Preserve offline-first behavior: the catalog must load with no network.
- Be kind. The [code of conduct](CODE_OF_CONDUCT.md) applies everywhere.

## Setup

```bash
pip install "spikeforge~=0.6.3"
pip install -e ".[dev,nir]"
```

Python 3.11–3.13. If the PyPI window for core is paused, install core from
the monorepo source as shown in the [README](README.md#installation).

## Checks before you push

```bash
ruff check .
ruff format --check .
pytest
```

`tests/test_release_policy.py` guards the core pin, the Python floor, and
the CI matrix. If you touch `pyproject.toml` or `.github/workflows/ci.yml`,
it will tell you.

## Submitting a catalog entry (the main contributor path)

The catalog (`spikeforge_hub/models.json`) is a **curated allow-list**, not
a directory of everything that exists. The binding policy is
[`spikeforge_hub/CURATION.md`](spikeforge_hub/CURATION.md); read it first.

Short version:

1. **Bundled entry** (a preset authored by this project): add an object with
   `"source": "bundled"`, the concrete SPDX id of your artifact, the shipped
   `"topology"` preset, `"input_shape"`, and provenance in `"notes"`.
2. **Remote entry** (`"source": "url"` or `"hf_repo"`): you must verify the
   source first. Name the exact, resolvable locator and state the upstream
   license you actually read. Invented repository ids and placeholder or
   free-text licenses (such as `"see upstream"` or `"unknown"`) are rejected.
3. Run `pytest`. Catalog validation failures surface through
   `catalog.issues()` and drop the entry instead of accepting it.

Open a pull request with the entry and its verification notes; the
[PR template](.github/pull_request_template.md) asks for both.

## Filing issues

Use the [issue templates](.github/ISSUE_TEMPLATE/): bug report, feature
request, or catalog entry proposal. One problem per issue, with reproduction
steps or the candidate locator/license spelled out.

## Security

Do not file public issues for vulnerabilities; see [SECURITY.md](SECURITY.md).
