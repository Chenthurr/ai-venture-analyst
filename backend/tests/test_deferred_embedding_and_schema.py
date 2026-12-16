"""Regression tests: deferred embedding of pending documents, and risk_scores in AnalysisOut."""
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app import schemas
from app.services import ai_analysis


def _doc(status="parsed", text="Some pitch deck text about the market."):
    return SimpleNamespace(id="d1", status=status, extracted_text=text, error_message="old")


def _db(pending, already_chunked=False):
    db = MagicMock()
    docs_q = MagicMock()
    docs_q.filter.return_value.all.return_value = pending
    chunk_q = MagicMock()
    chunk_q.filter.return_value.first.return_value = (1,) if already_chunked else None

    def query(*args):
        return docs_q if args and args[0] is ai_analysis.models.Document else chunk_q

    db.query.side_effect = query
    return db


def test_embed_pending_documents_noop_without_api_key():
    with patch.object(ai_analysis.settings, "openai_api_key", ""):
        db = MagicMock()
        assert ai_analysis.embed_pending_documents(db, "p1") == 0
        db.query.assert_not_called()


def test_embed_pending_documents_embeds_parsed_document():
    doc = _doc()
    db = _db([doc])
    with patch.object(ai_analysis.settings, "openai_api_key", "sk-test"), \
         patch.object(ai_analysis, "embed_texts", side_effect=lambda t: [[0.1, 0.2]] * len(t)):
        assert ai_analysis.embed_pending_documents(db, "p1") == 1
    assert doc.status == "embedded"
    assert doc.error_message is None
    assert db.add.called and db.commit.called


def test_embed_pending_documents_skips_already_chunked():
    doc = _doc()
    db = _db([doc], already_chunked=True)
    with patch.object(ai_analysis.settings, "openai_api_key", "sk-test"), \
         patch.object(ai_analysis, "embed_texts") as embed:
        assert ai_analysis.embed_pending_documents(db, "p1") == 0
    embed.assert_not_called()


def test_embed_pending_documents_failure_does_not_raise():
    doc = _doc(status="failed")
    db = _db([doc])
    with patch.object(ai_analysis.settings, "openai_api_key", "sk-test"), \
         patch.object(ai_analysis, "embed_texts", side_effect=RuntimeError("boom")):
        assert ai_analysis.embed_pending_documents(db, "p1") == 0
    db.rollback.assert_called_once()
    assert doc.status == "failed"


def test_analysis_out_exposes_risk_scores():
    report = SimpleNamespace(
        id="a", project_id="p", executive_summary="s", swot={}, scores={},
        risk_scores={"management_risk": {"score": 60, "reasoning": "ok"}},
        investment_memo="m", citations=[], financial_metrics={}, valuation={},
        model_used="gpt-4.1", created_at=datetime.utcnow(),
    )
    out = schemas.AnalysisOut.model_validate(report)
    assert out.risk_scores["management_risk"]["score"] == 60
