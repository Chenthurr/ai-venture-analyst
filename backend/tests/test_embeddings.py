from types import SimpleNamespace

import pytest

from app.services import embeddings


def test_validate_vector_rejects_non_finite_and_non_numeric_values():
    with pytest.raises(ValueError, match="non-finite"):
        embeddings._validate_vector([0.1, float("nan")])
    with pytest.raises(ValueError, match="non-numeric"):
        embeddings._validate_vector([0.1, "bad"])


def test_validate_vector_enforces_dimension():
    with pytest.raises(ValueError, match="dimensions"):
        embeddings._validate_vector([0.1, 0.2], expected_dimension=3)


def test_cosine_similarity_rejects_dimension_mismatch():
    with pytest.raises(ValueError, match="dimensions"):
        embeddings.cosine_similarity([1.0, 0.0], [1.0])


def test_embed_texts_restores_provider_order_and_validates_count(monkeypatch):
    class FakeEmbeddings:
        def create(self, model, input):
            return SimpleNamespace(data=[
                SimpleNamespace(index=1, embedding=[0.0, 1.0]),
                SimpleNamespace(index=0, embedding=[1.0, 0.0]),
            ])

    fake_client = SimpleNamespace(embeddings=FakeEmbeddings())
    monkeypatch.setattr(embeddings, "get_openai_client", lambda: fake_client)
    assert embeddings.embed_texts(["first", "second"]) == [[1.0, 0.0], [0.0, 1.0]]


def test_embed_texts_rejects_incomplete_provider_batch(monkeypatch):
    class FakeEmbeddings:
        def create(self, model, input):
            return SimpleNamespace(data=[SimpleNamespace(index=0, embedding=[1.0, 0.0])])

    fake_client = SimpleNamespace(embeddings=FakeEmbeddings())
    monkeypatch.setattr(embeddings, "get_openai_client", lambda: fake_client)
    with pytest.raises(RuntimeError, match="incomplete batch"):
        embeddings.embed_texts(["first", "second"])


def test_hybrid_search_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="top_k"):
        embeddings.hybrid_search("query", [{"content": "text"}], top_k=0)
    with pytest.raises(ValueError, match="dense_weight"):
        embeddings.hybrid_search("query", [{"content": "text"}], dense_weight=1.5)

def test_validate_vector_rejects_integer_overflow():
    with pytest.raises(ValueError, match="out-of-range"):
        embeddings._validate_vector([10**1000])
