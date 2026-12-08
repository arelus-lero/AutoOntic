"""Run metadata, LLM-change warning, cache identity and progress logging (laudo pt_aneel_rag, item 11)."""

import json
import logging
from types import SimpleNamespace

from src.ontodisco.pipeline import _git_state, warn_if_llm_changed
from src.ontodisco.utils.logging_config import progress


def test_git_state_records_commit_and_dirty_flag():
    state = _git_state()
    assert state is None or (len(state["commit"]) == 40 and isinstance(state["dirty"], bool))


def test_resume_with_another_model_warns(tmp_path):
    (tmp_path / "run_metadata.json").write_text(
        json.dumps({"llm": {"provider": "claude_cli", "model": "claude-sonnet-5-5"}}), encoding="utf-8")
    cfg = SimpleNamespace(llm=SimpleNamespace(provider="claude_cli", model="claude-haiku-5-5"))
    assert "claude-sonnet-5-5 -> claude_cli/claude-haiku-5-5" in warn_if_llm_changed(tmp_path, cfg)
    cfg.llm.model = "claude-sonnet-5-5"
    assert warn_if_llm_changed(tmp_path, cfg) is None


def test_progress_logs_lines_instead_of_a_bar_outside_a_terminal(monkeypatch, caplog):
    monkeypatch.delenv("ONTODISCO_PROGRESS", raising=False)
    log = logging.getLogger("test.progress")
    with caplog.at_level("INFO", logger="test.progress"):
        assert list(progress(range(20), desc="band", logger=log)) == list(range(20))
    lines = [r.getMessage() for r in caplog.records]
    assert lines[-1] == "band: 20/20 (100%)" and len(lines) == 10
    assert all(len(line) < 100 for line in lines)


def test_filter_warns_when_cache_is_from_another_judge(tmp_path, caplog):
    from scripts.filter_grounded_triplets import judge_windows

    cache = tmp_path / "c.jsonl"
    cache.write_text(json.dumps({"digest": "x", "verdicts": [], "identity": "old-model"}) + "\n", encoding="utf-8")
    with caplog.at_level("WARNING"):
        judge_windows({}, [], lambda *a: [], cache, salt="new-model")
    assert any("from another judge" in r.getMessage() for r in caplog.records)


def test_resume_after_crash_compares_with_the_start_stamp(tmp_path):
    """No run_metadata.json after a crash: the stamp written at start is used."""
    from src.ontodisco.pipeline import _write_llm_stamp
    cfg = SimpleNamespace(llm=SimpleNamespace(provider="claude_cli", model="claude-sonnet-5-5", effort=None))
    _write_llm_stamp(tmp_path, cfg)
    cfg.llm.model = "claude-haiku-5-5"
    assert "claude-sonnet-5-5 -> claude_cli/claude-haiku-5-5" in warn_if_llm_changed(tmp_path, cfg)


def test_old_metadata_without_provider_does_not_warn(tmp_path):
    (tmp_path / "run_metadata.json").write_text(
        json.dumps({"config": {"llm": {"model": "gpt-4o"}}}), encoding="utf-8")
    cfg = SimpleNamespace(llm=SimpleNamespace(provider="openai", model="gpt-4o"))
    assert warn_if_llm_changed(tmp_path, cfg) is None
