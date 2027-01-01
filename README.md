# xtra-ocr for Python: PDF to Markdown, MCP server, LangChain and LlamaIndex

PDFs, scans and photos to Markdown, through the hosted [xtra-ocr](https://xtraocr.com/?utm_source=github&utm_medium=repo&utm_campaign=visiteurs-2612) API. No dependency.

Pricing: $1 per 1,000 pages excl. tax, 1,000 free pages every month. Your documents are sent to the API (hosted in France). There is no self-hosted version.

```bash
pip install git+https://github.com/xtraocr/xtra-ocr-python
export XTRA_KEY=xk_live_...   # create a key at https://xtraocr.com/signup
```

The [examples](examples/) folder has a short Python script that calls the API directly.

## Python

```python
from xtra_ocr import parse
print(parse("report.pdf")["markdown"])
```

One call reads up to 1,000 pages, from a file of up to 99 MB, in 120 seconds at most. If a document needs more time, `parse` tries once more, then raises `XtraError` with the code `time_limit_exceeded`; nothing is billed. Read it in several calls:

```python
parts = [parse("big.pdf", pages=p)["markdown"] for p in ("1-500", "501-1000")]
```

## MCP server (Claude Desktop, Cursor and other MCP clients)

```json
{"mcpServers": {"xtra-ocr": {"command": "xtra-ocr-mcp", "env": {"XTRA_KEY": "xk_live_..."}}}}
```

It gives the assistant one tool, `read_document`. The assistant chooses the path, so only PDF, PNG, JPEG and TIFF files are uploaded.

## LangChain

```python
from xtra_ocr.langchain import XtraOCRLoader      # also: pip install langchain-core
docs = XtraOCRLoader("report.pdf").load()         # one Document per page
```

## LlamaIndex

```python
from xtra_ocr.llamaindex import XtraOCRReader     # also: pip install llama-index-core
docs = XtraOCRReader().load_data("report.pdf")    # one Document per page
```

Documentation: https://xtraocr.com/docs?utm_source=github&utm_medium=repo&utm_campaign=visiteurs-2612
