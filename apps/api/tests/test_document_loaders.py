"""Document loader helpers (no unstructured dependency)."""

import tempfile
from pathlib import Path

from app.services.document_processor import _document_loader_for_path, _load_langchain_documents


class TestDocumentLoaders:
    def test_load_markdown_as_utf8_text(self):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".md",
            delete=False,
            encoding="utf-8",
        ) as handle:
            handle.write("# Title\n\nBody paragraph for RAG.\n")
            temp_path = handle.name

        try:
            documents = _load_langchain_documents(temp_path, ".md")
            assert len(documents) == 1
            assert "Title" in documents[0].page_content
            assert "Body paragraph" in documents[0].page_content
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_text_loader_used_for_txt_extension(self):
        loader = _document_loader_for_path("/tmp/sample.txt", ".txt")
        assert loader.__class__.__name__ == "TextLoader"
