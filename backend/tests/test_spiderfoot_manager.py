import json
import sys
from pathlib import Path
from types import SimpleNamespace

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import spiderfoot_manager as manager


def test_decode_events_accepts_complete_and_partial_json_stream():
    complete = '[{"type":"IP_ADDRESS","data":"8.8.8.8"},{"type":"DOMAIN_NAME","data":"example.com"}]'
    partial = '[{"type":"IP_ADDRESS","data":"8.8.8.8"}, {"type":"DOMAIN_NAME"'
    assert len(manager._decode_events(complete)) == 2
    assert manager._decode_events(partial) == [{"type": "IP_ADDRESS", "data": "8.8.8.8"}]


def test_normalise_event_keeps_source_and_module_fields():
    event = {
        "type": "IP_ADDRESS",
        "data": "8.8.8.8",
        "source": "example.com",
        "module": "sfp_dnsresolve",
        "sourceData": "A record",
        "generated": 123,
    }
    result = manager._normalise_event(event)
    assert result["type"] == "IP_ADDRESS"
    assert result["data"] == "8.8.8.8"
    assert result["source"] == "example.com"
    assert result["module"] == "sfp_dnsresolve"
    assert result["source_data"] == "A record"


def test_summary_counts_event_types_and_modules():
    events = [
        {"type": "IP_ADDRESS", "module": "sfp_dnsresolve"},
        {"type": "IP_ADDRESS", "module": "sfp_dnsresolve"},
        {"type": "DOMAIN_NAME", "module": "sfp_dns"},
    ]
    summary = manager._summary(events)
    assert summary["events"] == 3
    assert summary["unique_types"] == 2
    assert summary["unique_modules"] == 2
    assert summary["by_type"]["IP_ADDRESS"] == 2


def test_job_file_rejects_path_traversal():
    try:
        manager._job_file("../outside")
    except ValueError:
        pass
    else:
        raise AssertionError("unsafe scan id was accepted")


def test_catalog_parses_module_and_event_type_lists(monkeypatch):
    calls = iter([
        SimpleNamespace(returncode=0, stdout="sfp_dnsresolve          DNS Resolver\n", stderr=""),
        SimpleNamespace(returncode=0, stdout="IP_ADDRESS               IP Address\n", stderr=""),
    ])
    monkeypatch.setattr(manager, "_run_cli", lambda args, timeout=90: next(calls))
    monkeypatch.setattr(manager, "_CATALOG", None)
    result = manager.get_spiderfoot_catalog(force=True)
    assert result["success"] is True
    assert result["modules"] == [{"id": "sfp_dnsresolve", "description": "DNS Resolver"}]
    assert result["event_types"] == [{"id": "IP_ADDRESS", "description": "IP Address"}]
