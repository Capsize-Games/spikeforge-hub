# Security policy

## Supported versions

`spikeforge-hub` is pre-1.0. Only the latest `main` (and the latest
monorepo-published PyPI release, built from `packages/spikeforge-hub` in
[`Capsize-Games/spikeforge`](https://github.com/Capsize-Games/spikeforge))
receives security fixes.

## Reporting a vulnerability

Email `contact@capsizegames.com` with a description of the issue, the
affected version or commit, and reproduction steps if you have them.

- Do **not** open a public issue for a suspected vulnerability.
- Expect an acknowledgement within 5 business days.
- We will coordinate a fix and disclosure timeline with you before any
  public mention.

## Scope notes

The hub downloads and verifies third-party model bytes (see
`spikeforge_hub/verify.py` and `spikeforge_hub/CURATION.md`). Reports about
verification bypasses, cache-path handling, or malicious catalog entries are
particularly welcome. Upstream model weights themselves should be reported to
their own publishers as well.
