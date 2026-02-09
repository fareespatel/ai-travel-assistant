"""Service for extracting text from uploaded PDF and TXT files.

Provides raw text extraction that downstream components (e.g. the policy engine)
can feed into an LLM for structured rule parsing.
"""

import io
import re

import pdfplumber


async def extract_text_from_pdf(file_bytes: bytes, filename: str) -> str:
    """Extract text content from a PDF or TXT file.

    Args:
        file_bytes: Raw bytes of the uploaded file.
        filename: Original filename, used to determine file type.

    Returns:
        Extracted text with normalized whitespace.

    Raises:
        ValueError: If the file is empty, unreadable, or yields no text.
    """
    if not file_bytes:
        raise ValueError(f"Uploaded file '{filename}' is empty.")

    lower_name = filename.lower()

    if lower_name.endswith(".txt"):
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Failed to decode '{filename}' as UTF-8: {exc}"
            ) from exc

    elif lower_name.endswith(".pdf"):
        try:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                pages = []
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        pages.append(page_text)
        except Exception as exc:
            raise ValueError(
                f"Failed to parse '{filename}' as PDF: {exc}"
            ) from exc

        if not pages:
            raise ValueError(
                f"No extractable text found in '{filename}'. "
                "The PDF may be image-based or empty."
            )
        text = "\n\n".join(pages)

    else:
        raise ValueError(
            f"Unsupported file type for '{filename}'. "
            "Only .pdf and .txt files are accepted."
        )

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    if not text:
        raise ValueError(f"Uploaded file '{filename}' contains no readable text.")

    return text
