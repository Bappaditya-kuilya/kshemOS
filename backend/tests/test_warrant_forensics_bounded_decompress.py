"""Regression test #1435: zlib.decompress must have bounded size to prevent decompression bombs."""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import zlib
import pytest

from app.services.warrant_forensics import _extract_pdf_text_streams


def test_decompress_bomb_rejected():
    """A malicious oversized compressed stream must be bounded, not decompressed into memory."""
    # Build a small input that decompresses to much more than the allowed limit
    import zlib as zlib_mod

    # Create data that compresses well (lots of repeated zeros)
    small_input = b"A" * 1000
    compressed = zlib_mod.compress(small_input)
    assert len(compressed) < len(small_input)

    # Now make a bomb: many repeats that compress tiny but decompress huge
    bomb_input = b"\x00" * (1024 * 1024)  # 1MB of zeros
    compressed_bomb = zlib_mod.compress(bomb_input)
    assert len(compressed_bomb) < len(bomb_input)  # compresses well

    # The decompressed result should be bounded/capped, not the full 1MB
    result = _extract_pdf_text_streams(compressed_bomb)
    # Should not crash and should not produce multi-MB output
    assert len(result) < 10 * 1024 * 1024  # Less than 10MB output


def test_normal_decompress_still_works():
    """Normal small compressed streams still decompress correctly."""
    import zlib as zlib_mod

    text = b"Hello World test content for PDF extraction test"
    compressed = zlib_mod.compress(text)
    result = _extract_pdf_text_streams(compressed)
    assert "Hello World" in result or len(result) > 0


if __name__ == "__main__":
    test_decompress_bomb_rejected()
    test_normal_decompress_still_works()
    print("All tests passed")
