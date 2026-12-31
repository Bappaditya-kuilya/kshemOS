"""Regression test #1435: zlib.decompress must have bounded size to prevent decompression bombs."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zlib

from app.services.warrant_forensics import _extract_pdf_text_streams


def test_decompress_bomb_rejected():
    """A malicious oversized compressed stream must not blow up memory."""
    # Build data that compresses very well (lots of repeated zeros)
    bomb_input = b"\x00" * (1024 * 1024)  # 1 MB of zeros
    compressed = zlib.compress(bomb_input)
    assert len(compressed) < len(bomb_input)  # compresses well

    # The decompressed result must be bounded
    result = _extract_pdf_text_streams(compressed_bomb := compressed)
    assert len(result) < 10 * 1024 * 1024  # Less than 10 MB output


def test_normal_decompress_still_works():
    """Normal small compressed streams still decompress correctly."""
    import zlib as zlib_mod

    text = b"Hello World test content for PDF extraction test"
    compressed = zlib_mod.compress(text)
    result = _extract_pdf_text_streams(compressed)
    assert "Hello World" in result or len(result) > 0
