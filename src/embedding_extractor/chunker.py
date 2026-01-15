"""
Paragraph-based document chunking.

Splits documents on double newlines to create chunks for embedding.
"""


def split_paragraphs(text: str) -> list[str]:
    """
    Split document text into paragraphs.

    Args:
        text: Full document text

    Returns:
        List of non-empty paragraph strings, stripped of whitespace

    Example:
        >>> text = "First para.\\n\\nSecond para.\\n\\n\\nThird para."
        >>> split_paragraphs(text)
        ['First para.', 'Second para.', 'Third para.']
    """
    if not text:
        return []

    paragraphs = text.split("\n\n")
    return [p.strip() for p in paragraphs if p.strip()]
