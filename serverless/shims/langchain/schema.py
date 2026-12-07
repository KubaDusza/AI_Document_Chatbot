class Document:
    """langchain.schema.Document"""

    def __init__(self, page_content, metadata=None):
        self.page_content = page_content
        self.metadata = metadata or {}

    def __repr__(self):
        return f"Document(page_content={self.page_content[:40]!r}, metadata={self.metadata!r})"
