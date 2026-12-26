"""LlamaIndex reader: one Document per page. Needs llama-index-core."""
from llama_index.core.readers.base import BaseReader
from llama_index.core.schema import Document

from .client import parse


class XtraOCRReader(BaseReader):
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def load_data(self, file, extra_info=None):
        doc = parse(str(file), **self.kwargs)
        return [Document(text=page["markdown"],
                         metadata={**(extra_info or {}), "source": str(file), "page": page["index"]})
                for page in doc["pages"]]
