"""Catalog schema validation, availability gating, and the hub probe."""

import json
import sys
from pathlib import Path
from typing import Any, Dict

import pytest

from spikeforge_hub import probe
from spikeforge_hub.catalog import (
    SCHEMA_VERSION,
    availability,
    entries,
    get,
    issues,
    list_entries,
    load_catalog,
    search,
)
from spikeforge_hub.catalog import catalog as entry_cards
from spikeforge_hub.entry import (
    FRAMEWORKS,
    UNVERIFIED_CANDIDATE,
    HubEntry,
)
from spikeforge_hub.errors import HubCatalogError

_EXPECTED_KEYS = {"huggingface_hub_available", "huggingface_hub_version"}


def _valid_entry(**overrides: Any) -> Dict[str, Any]:
    """Return a minimal schema-valid entry, with optional overrides."""
    data: Dict[str, Any] = {
        "id": "nir/example",
        "name": "Example",
        "framework": "nir",
        "kind": "nir_graph",
        "source": "bundled",
        "license": "BSD-3-Clause",
        "notes": "unit-test entry",
    }
    data.update(overrides)
    return data


def test_catalog_has_at_least_ten_entries_across_frameworks() -> None:
    """The bundled catalog meets the honest baseline: verified entries only."""
    found = entries()
    frameworks = {entry.framework for entry in found}
    assert len(found) >= 10
    assert len(frameworks) >= 5
    assert frameworks <= set(FRAMEWORKS)


def test_bundled_catalog_has_no_validation_issues() -> None:
    """Every bundled entry passes schema validation."""
    assert issues() == []


def test_bundled_catalog_ships_only_verified_licenses() -> None:
    """No shipped entry presents an unverified or placeholder license."""
    assert entries()
    for entry in entries():
        assert entry.license != UNVERIFIED_CANDIDATE
        assert entry.license != "see upstream"
        assert " " not in entry.license


def test_entry_cards_carry_availability_and_cache_state() -> None:
    """Each card exposes the additive availability, reason, and cache keys."""
    for card in entry_cards():
        assert isinstance(card["available"], bool)
        assert isinstance(card["cached"], bool)
        assert card["reason"] is None or isinstance(card["reason"], str)
        assert {"id", "framework", "kind"} <= set(card)


def test_catalog_is_json_serialisable() -> None:
    """The catalog survives ``json.dumps`` for the WebSocket payload."""
    assert isinstance(json.dumps(entry_cards()), str)


def test_list_entries_filters_by_framework() -> None:
    """A framework filter returns only that framework's cards."""
    cards = list_entries(framework="nir")
    assert cards
    assert all(card["framework"] == "nir" for card in cards)


def test_get_returns_entry_or_none() -> None:
    """``get`` resolves a known id and reports an unknown one as ``None``."""
    first = entries()[0]
    assert get(first.id) is first
    assert get("does/not-exist") is None


def test_search_matches_id_and_rejects_empty() -> None:
    """Search matches catalog text and an empty query yields nothing."""
    assert search("conv")
    assert search("   ") == []


def test_malformed_entry_is_reported_not_dropped(tmp_path: Path) -> None:
    """A bad entry is reported while the good entries still load."""
    payload = {
        "version": SCHEMA_VERSION,
        "entries": [
            _valid_entry(),
            _valid_entry(id="nir/bad", framework="unknown-framework"),
        ],
    }
    path = tmp_path / "models.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    found, problems = load_catalog(path)
    assert [entry.id for entry in found] == ["nir/example"]
    assert len(problems) == 1
    assert "unknown-framework" in problems[0]


def test_non_object_entry_is_reported(tmp_path: Path) -> None:
    """A non-object list item is reported instead of crashing the loader."""
    payload = {"version": SCHEMA_VERSION, "entries": ["nope"]}
    path = tmp_path / "models.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    found, problems = load_catalog(path)
    assert found == []
    assert len(problems) == 1
    assert problems[0].startswith("entry #0: not a JSON object")
    assert "CURATION.md" in problems[0]


def test_unknown_framework_is_named_in_the_error() -> None:
    """An unknown framework is rejected by name (honesty rule)."""
    with pytest.raises(HubCatalogError) as ctx:
        HubEntry.from_dict(_valid_entry(framework="pytorch"))
    assert "framework" in str(ctx.value)
    assert "CURATION.md" in str(ctx.value)


def test_bad_causes_name_curation_rule_and_fix() -> None:
    """Every contributor-hit rejection cites CURATION.md plus the fix."""
    cases = [
        ({"license": None}, "missing required fields"),
        ({"id": "bad id!"}, "must match"),
        ({"id": "a/../b"}, "must not contain '..'"),
        ({"framework": "pytorch"}, "unknown framework"),
        ({"kind": "nope"}, "unknown kind"),
        ({"source": "nope"}, "unknown source"),
        ({"license": "see upstream"}, "license"),
        ({"source": "url", "url": None}, "needs a 'url'"),
        ({"source": "hf_repo", "hf_repo": None}, "needs an 'hf_repo'"),
        ({"size_bytes": "big"}, "size_bytes"),
        ({"sha256": "   "}, "sha256"),
    ]
    for overrides, fragment in cases:
        data = _valid_entry()
        for key, value in overrides.items():
            if value is None:
                data.pop(key, None)
            else:
                data[key] = value
        with pytest.raises(HubCatalogError) as ctx:
            HubEntry.from_dict(data)
        message = str(ctx.value)
        assert fragment in message, f"{overrides}: {message}"
        assert "CURATION.md" in message, f"{overrides}: {message}"


def test_malformed_catalog_names_rule_without_stack_trace(
    tmp_path: Path,
) -> None:
    """Bad catalog roots/versions/entries are typed errors, not tracebacks."""
    bad_payloads = [
        ("[1, 2]", "catalog root must be a JSON object"),
        (
            json.dumps({"version": 999, "entries": []}),
            "unsupported version",
        ),
        (
            json.dumps({"version": SCHEMA_VERSION, "entries": {}}),
            "'entries' must be a list",
        ),
        ("{not json", "malformed JSON"),
    ]
    for raw, fragment in bad_payloads:
        path = tmp_path / "models.json"
        path.write_text(raw, encoding="utf-8")
        with pytest.raises(HubCatalogError) as ctx:
            load_catalog(path)
        message = str(ctx.value)
        assert fragment in message, f"{raw}: {message}"
        assert "CURATION.md" in message, f"{raw}: {message}"
    payload = {
        "version": SCHEMA_VERSION,
        "entries": [_valid_entry(id="bad id!")],
    }
    path = tmp_path / "models.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    _found, problems = load_catalog(path)
    assert len(problems) == 1
    assert "CURATION.md" in problems[0]


def test_valid_entry_passes_without_rule_citation() -> None:
    """Happy path: a schema-valid entry (all sources) loads with no issue."""
    assert HubEntry.from_dict(_valid_entry()).id == "nir/example"
    remote_url = _valid_entry(
        id="url/example",
        name="Example URL",
        source="url",
        url="https://example.test/model.bin",
        sha256="0" * 64,
        size_bytes=8,
    )
    assert HubEntry.from_dict(remote_url).url == (
        "https://example.test/model.bin"
    )
    remote_hf = _valid_entry(
        id="hf/example",
        name="Example HF",
        source="hf_repo",
        hf_repo="org/repo",
        framework="hf",
        kind="framework_weights",
    )
    assert HubEntry.from_dict(remote_hf).hf_repo == "org/repo"


def test_url_source_requires_a_url() -> None:
    """A URL-sourced entry without a ``url`` is rejected."""
    with pytest.raises(HubCatalogError):
        HubEntry.from_dict(_valid_entry(source="url"))


def test_hf_source_requires_a_repo() -> None:
    """An HF-sourced entry without an ``hf_repo`` is rejected."""
    with pytest.raises(HubCatalogError):
        HubEntry.from_dict(_valid_entry(source="hf_repo"))


def test_missing_required_field_is_rejected() -> None:
    """An entry that omits a required field is rejected."""
    data = _valid_entry()
    data.pop("license")
    with pytest.raises(HubCatalogError):
        HubEntry.from_dict(data)


def test_placeholder_license_is_rejected() -> None:
    """A free-text 'see upstream' license is rejected, not silently kept."""
    with pytest.raises(HubCatalogError) as ctx:
        HubEntry.from_dict(_valid_entry(license="see upstream"))
    assert "license" in str(ctx.value)


def test_concrete_spdx_license_is_accepted() -> None:
    """A concrete SPDX-style id (including a compound expression) is valid."""
    single = HubEntry.from_dict(_valid_entry(license="Apache-2.0"))
    assert single.license == "Apache-2.0"
    compound = HubEntry.from_dict(_valid_entry(license="MIT OR Apache-2.0"))
    assert compound.license == "MIT OR Apache-2.0"


def test_unverified_candidate_marker_disables_the_entry() -> None:
    """The marker loads but the entry reports unavailable with a reason."""
    entry = HubEntry.from_dict(_valid_entry(license=UNVERIFIED_CANDIDATE))
    available, reason = availability(entry)
    assert available is False
    assert reason and "unverified" in reason


def test_remote_entry_with_placeholder_license_is_flagged(
    tmp_path: Path,
) -> None:
    """A remote entry with a free-text license is reported, not kept."""
    payload = {
        "version": SCHEMA_VERSION,
        "entries": [
            _valid_entry(),
            _valid_entry(
                id="hf/example",
                source="hf_repo",
                hf_repo="org/repo",
                license="see upstream",
            ),
        ],
    }
    path = tmp_path / "models.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    found, problems = load_catalog(path)
    assert [entry.id for entry in found] == ["nir/example"]
    assert len(problems) == 1
    assert "license" in problems[0]


def test_probe_reports_expected_keys() -> None:
    """The probe reports exactly the documented keys."""
    assert set(probe.capability()) == _EXPECTED_KEYS
    assert set(probe.capability()) == set(probe.REPORT_KEYS)


def test_probe_survives_absent_huggingface_hub(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing dependency must not raise and stays reported absent."""
    monkeypatch.setitem(sys.modules, "huggingface_hub", None)
    report = probe.capability()
    assert report["huggingface_hub_available"] is False
    assert report["huggingface_hub_version"] is None
    assert probe.available() is False
    assert probe.module() is None


def test_hf_entries_are_unavailable_without_the_extra(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An HF entry names the missing extra instead of appearing available."""
    monkeypatch.setitem(sys.modules, "huggingface_hub", None)
    entry = HubEntry.from_dict(
        _valid_entry(source="hf_repo", hf_repo="org/repo")
    )
    available, reason = availability(entry)
    assert available is False
    assert reason and "hub" in reason


def test_installed_huggingface_hub_is_detected() -> None:
    """When the extra is installed the probe reports it available."""
    if not probe.available():
        pytest.skip("huggingface_hub is not installed")
    assert probe.capability()["huggingface_hub_available"] is True
