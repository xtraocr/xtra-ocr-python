"""Client for the xtra-ocr API (https://xtraocr.com). Standard library only."""
from .client import XtraError, parse

__all__ = ["parse", "XtraError"]
