"""Tests for embedding factory and Ollama embedding models."""

import os
from unittest.mock import patch

import pytest

from app.services.embedding.ollama_embedding import (
    OLLAMA_EMBEDDING_MODELS,
    create_ollama_embeddings,
    normalize_ollama_embedding_model,
    validate_ollama_embedding_model,
)
from app.services.embedding.embedding_factory import EmbeddingsFactory


class TestOllamaEmbeddingModels:
    def test_supported_models_documented(self):
        assert "bge-m3" in OLLAMA_EMBEDDING_MODELS
        assert "nomic-embed-text" in OLLAMA_EMBEDDING_MODELS
        assert OLLAMA_EMBEDDING_MODELS["bge-m3"]["dimensions"] == 1024
        assert OLLAMA_EMBEDDING_MODELS["nomic-embed-text"]["dimensions"] == 768

    def test_normalize_strips_tag(self):
        assert normalize_ollama_embedding_model("bge-m3:latest") == "bge-m3"
        assert normalize_ollama_embedding_model("nomic-embed-text") == "nomic-embed-text"

    def test_validate_known_models_no_warning(self):
        assert validate_ollama_embedding_model("bge-m3") is None
        assert validate_ollama_embedding_model("nomic-embed-text:latest") is None

    def test_validate_unknown_model_warns(self):
        msg = validate_ollama_embedding_model("unknown-model")
        assert msg is not None
        assert "bge-m3" in msg
        assert "nomic-embed-text" in msg

    @patch("app.services.embedding.ollama_embedding.OllamaEmbeddings")
    def test_create_ollama_embeddings_bge_m3(self, mock_cls):
        create_ollama_embeddings(model="bge-m3:latest", base_url="http://localhost:11434")
        mock_cls.assert_called_once_with(model="bge-m3", base_url="http://localhost:11434")

    @patch("app.services.embedding.ollama_embedding.OllamaEmbeddings")
    def test_create_ollama_embeddings_nomic(self, mock_cls):
        create_ollama_embeddings(
            model="nomic-embed-text", base_url="http://localhost:11434"
        )
        mock_cls.assert_called_once_with(
            model="nomic-embed-text", base_url="http://localhost:11434"
        )


class TestEmbeddingsFactoryOllama:
    @patch("app.services.embedding.embedding_factory.create_ollama_embeddings")
    def test_factory_uses_bge_m3(self, mock_create):
        env = {
            "EMBEDDINGS_PROVIDER": "ollama",
            "EMBEDDINGS_API_BASE": "http://localhost:11434",
            "EMBEDDINGS_MODEL": "bge-m3",
        }
        with patch.dict(os.environ, env, clear=False):
            EmbeddingsFactory.create()
        mock_create.assert_called_once_with(
            model="bge-m3", base_url="http://localhost:11434"
        )

    @patch("app.services.embedding.embedding_factory.create_ollama_embeddings")
    def test_factory_uses_nomic_embed_text(self, mock_create):
        env = {
            "EMBEDDINGS_PROVIDER": "ollama",
            "EMBEDDINGS_API_BASE": "http://localhost:11434",
            "EMBEDDINGS_MODEL": "nomic-embed-text",
        }
        with patch.dict(os.environ, env, clear=False):
            EmbeddingsFactory.create()
        mock_create.assert_called_once_with(
            model="nomic-embed-text", base_url="http://localhost:11434"
        )

    def test_factory_ollama_requires_model(self):
        from app.core.config import Settings

        with patch.dict(
            os.environ,
            {
                "EMBEDDINGS_PROVIDER": "ollama",
                "EMBEDDINGS_API_BASE": "http://localhost:11434",
                "EMBEDDINGS_MODEL": "",
                "OLLAMA_EMBEDDINGS_MODEL": "",
            },
            clear=False,
        ):
            with patch("app.core.embedding_env.settings", Settings()):
                with pytest.raises(ValueError, match="EMBEDDINGS_MODEL"):
                    EmbeddingsFactory.create()

    @patch("app.services.embedding.embedding_factory.create_ollama_embeddings")
    def test_legacy_ollama_env_fallback(self, mock_create):
        from app.core.config import Settings

        with patch.dict(
            os.environ,
            {
                "EMBEDDINGS_PROVIDER": "ollama",
                "EMBEDDINGS_API_KEY": "",
                "EMBEDDINGS_API_BASE": "",
                "EMBEDDINGS_MODEL": "",
                "OLLAMA_API_BASE": "http://localhost:11434",
                "OLLAMA_EMBEDDINGS_MODEL": "bge-m3:latest",
            },
            clear=False,
        ):
            with patch("app.core.embedding_env.settings", Settings()):
                EmbeddingsFactory.create()
        mock_create.assert_called_once_with(
            model="bge-m3:latest", base_url="http://localhost:11434"
        )


class TestEmbeddingsFactoryHuggingface:
    @patch(
        "app.services.embedding.embedding_factory.resolve_embedding_credentials"
    )
    @patch("app.services.embedding.embedding_factory.embeddings_provider_id")
    def test_huggingface_missing_optional_packages(
        self, mock_provider_id, mock_resolve_credentials
    ):
        from app.core.embedding_env import EmbeddingEnvCredentials

        mock_provider_id.return_value = "huggingface"
        mock_resolve_credentials.return_value = EmbeddingEnvCredentials(
            provider="huggingface",
            api_key="",
            api_base="",
            model="sentence-transformers/all-MiniLM-L6-v2",
        )

        with patch(
            "builtins.__import__",
            side_effect=lambda name, *args, **kwargs: (
                (_ for _ in ()).throw(ImportError("optional package not installed"))
                if name == "langchain_huggingface"
                else __import__(name, *args, **kwargs)
            ),
        ):
            with pytest.raises(ValueError, match="requirements-extras-huggingface"):
                EmbeddingsFactory.create()
