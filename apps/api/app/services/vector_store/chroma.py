import logging
import time
from typing import Any, List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from .base import BaseVectorStore
from .chroma_client import (
    create_chroma_client,
    invalidate_chroma_client_cache,
    is_transient_chroma_error,
)

logger = logging.getLogger(__name__)

CHROMA_INIT_MAX_ATTEMPTS = 5
CHROMA_INIT_BASE_DELAY_SECONDS = 0.5
CHROMA_INIT_MAX_DELAY_SECONDS = 8.0


class ChromaVectorStore(BaseVectorStore):
    """Chroma vector store implementation"""

    def __init__(self, collection_name: str, embedding_function: Embeddings, **kwargs):
        """Initialize Chroma vector store with retries for transient HTTP errors."""
        delay = CHROMA_INIT_BASE_DELAY_SECONDS
        last_error: BaseException | None = None

        for attempt in range(1, CHROMA_INIT_MAX_ATTEMPTS + 1):
            try:
                chroma_client = create_chroma_client()
                self._store = Chroma(
                    client=chroma_client,
                    collection_name=collection_name,
                    embedding_function=embedding_function,
                )
                return
            except Exception as exc:
                last_error = exc
                if attempt >= CHROMA_INIT_MAX_ATTEMPTS or not is_transient_chroma_error(exc):
                    break
                logger.warning(
                    "Chroma collection %r init failed (attempt %s/%s), retry in %.1fs: %s",
                    collection_name,
                    attempt,
                    CHROMA_INIT_MAX_ATTEMPTS,
                    delay,
                    exc,
                )
                invalidate_chroma_client_cache()
                time.sleep(delay)
                delay = min(delay * 2, CHROMA_INIT_MAX_DELAY_SECONDS)

        assert last_error is not None
        raise last_error

    def add_documents(self, documents: List[Document]) -> None:
        """Add documents to Chroma"""
        self._store.add_documents(documents)

    def delete(self, ids: List[str]) -> None:
        """Delete documents from Chroma"""
        self._store.delete(ids)

    def as_retriever(self, **kwargs: Any):
        """Return a retriever interface"""
        return self._store.as_retriever(**kwargs)

    def similarity_search(self, query: str, k: int = 4, **kwargs: Any) -> List[Document]:
        """Search for similar documents in Chroma"""
        return self._store.similarity_search(query, k=k, **kwargs)

    def similarity_search_with_score(
        self, query: str, k: int = 4, **kwargs: Any
    ) -> List[Document]:
        """Search for similar documents in Chroma with score"""
        return self._store.similarity_search_with_score(query, k=k, **kwargs)

    def delete_collection(self) -> None:
        """Delete the entire collection"""
        self._store._client.delete_collection(self._store._collection.name)
