"""LangChain document loader: one Document per page. Needs langchain-core."""
from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document

from .client import parse


class XtraOCRLoader(BaseLoader):
    def __init__(self, path, **kwargs):
        self.path, self.kwargs = str(path), kwargs

    def lazy_load(self):
        doc = parse(self.path, **self.kwargs)
        for page in doc["pages"]:
            yield Document(page_content=page["markdown"],
                           metadata={"source": self.path, "page": page["index"]})
