"""Tests for the PDF / TXT text-extraction service."""

import pytest

from app.services.pdf_parser import extract_text_from_pdf


@pytest.mark.asyncio
async def test_extract_text_from_txt():
    """Plain-text .txt bytes are decoded and returned."""
    content = b"This is a sample travel policy document."
    result = await extract_text_from_pdf(content, "policy.txt")
    assert "sample travel policy" in result
    assert isinstance(result, str)


@pytest.mark.asyncio
async def test_extract_text_empty_file():
    """Empty bytes raise ValueError."""
    with pytest.raises(ValueError, match="empty"):
        await extract_text_from_pdf(b"", "empty.txt")


@pytest.mark.asyncio
async def test_extract_text_from_txt_encoding():
    """UTF-8 text with special characters is handled correctly."""
    content = "Reisekostenrichtlinie — Geschaftsreise: Fluge bis 500 EUR erlaubt."
    result = await extract_text_from_pdf(content.encode("utf-8"), "policy_de.txt")
    assert "Reisekostenrichtlinie" in result
    assert "\u2014" in result  # em-dash preserved


@pytest.mark.asyncio
async def test_extract_text_unsupported_extension():
    """Non-.pdf / .txt file raises ValueError."""
    with pytest.raises(ValueError, match="Unsupported file type"):
        await extract_text_from_pdf(b"fake image data", "photo.jpg")


@pytest.mark.asyncio
async def test_extract_text_whitespace_normalized():
    """Excess whitespace is collapsed to single spaces / double newlines."""
    content = b"Line one   \t\t  extra spaces.\n\n\n\n\nLine two."
    result = await extract_text_from_pdf(content, "messy.txt")
    # Multiple spaces/tabs should be collapsed
    assert "   " not in result
    # Three-or-more newlines should be collapsed to at most two
    assert "\n\n\n" not in result
    assert "Line one" in result
    assert "Line two" in result
