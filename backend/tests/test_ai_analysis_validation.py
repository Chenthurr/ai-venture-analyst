import pytest

from app.services.ai_analysis import (
    RISK_CATEGORIES,
    SCORE_CATEGORIES,
    _normalize_score_map,
    _normalize_swot,
)


def make_scores(categories, score=72):
    return {
        category: {"score": score, "reasoning": "Supported by source material"}
        for category in categories
    }


def test_score_map_accepts_complete_bounded_scores():
    normalized = _normalize_score_map(make_scores(SCORE_CATEGORIES, 72.6), SCORE_CATEGORIES, "scores")
    assert normalized["founder_strength"]["score"] == 73
    assert set(normalized) == set(SCORE_CATEGORIES)


@pytest.mark.parametrize("score", [-1, 101, float("nan"), float("inf"), 10**1000, True, "80"])
def test_score_map_rejects_invalid_score_values(score):
    values = make_scores(SCORE_CATEGORIES)
    values["founder_strength"]["score"] = score
    with pytest.raises(ValueError):
        _normalize_score_map(values, SCORE_CATEGORIES, "scores")


def test_score_map_rejects_missing_categories():
    values = make_scores(SCORE_CATEGORIES)
    values.pop("market_size")
    with pytest.raises(ValueError, match="market_size"):
        _normalize_score_map(values, SCORE_CATEGORIES, "scores")


def test_risk_score_map_uses_same_validation():
    normalized = _normalize_score_map(make_scores(RISK_CATEGORIES, 50), RISK_CATEGORIES, "risk_scores")
    assert len(normalized) == len(RISK_CATEGORIES)


def test_swot_rejects_non_text_and_oversized_lists():
    with pytest.raises(ValueError):
        _normalize_swot({"strengths": [123]})
    with pytest.raises(ValueError):
        _normalize_swot({"threats": ["risk"] * 21})


def test_swot_normalizes_missing_categories():
    assert _normalize_swot({"strengths": ["A"]}) == {
        "strengths": ["A"],
        "weaknesses": [],
        "opportunities": [],
        "threats": [],
    }
