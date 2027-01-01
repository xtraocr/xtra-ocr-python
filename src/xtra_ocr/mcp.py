"""MCP server (stdio) with one tool: read_document."""
import json
import sys

from .client import VERSION, XtraError, parse

TOOL = {
    "name": "read_document",
    "description": "Read a local PDF, scan or image (PNG, JPEG, TIFF) and return its text as Markdown. "
                   "The file is sent to the hosted xtra-ocr API.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path of the file to read"},
            "pages": {"type": "string", "description": "Optional page selection, such as 1-3,7"},
        },
        "required": ["path"],
    },
}


def handle(msg):
    """Return the reply to one JSON-RPC message, or None for a notification."""
    method, ident = msg.get("method"), msg.get("id")
    if ident is None:
        return None
    reply = {"jsonrpc": "2.0", "id": ident}
    params = msg.get("params") or {}
    if method == "initialize":
        reply["result"] = {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                           "capabilities": {"tools": {}},
                           "serverInfo": {"name": "xtra-ocr", "version": VERSION}}
    elif method == "ping":
        reply["result"] = {}
    elif method == "tools/list":
        reply["result"] = {"tools": [TOOL]}
    elif method == "tools/call" and params.get("name") == "read_document":
        args = params.get("arguments") or {}
        try:
            doc = parse(args["path"], pages=args.get("pages"))
            text, failed = doc["markdown"], False
        except (XtraError, OSError, KeyError, ValueError) as e:
            text, failed = f"Could not read the document: {e}", True
        reply["result"] = {"content": [{"type": "text", "text": text}], "isError": failed}
    else:
        reply["error"] = {"code": -32601, "message": "unknown method or tool"}
    return reply


def main():
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        reply = handle(msg) if isinstance(msg, dict) else None
        if reply:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
