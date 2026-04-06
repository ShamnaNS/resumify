import re
import unicodedata


def clean_text(text: str) -> str:
    """Normalize and clean extracted resume text."""
    # Normalize unicode (smart quotes, em dashes, etc.)
    text = unicodedata.normalize("NFKD", text)

    # Remove non-printable characters except newlines and tabs
    text = re.sub(r"[^\S\n\t]+", " ", text)

    # Collapse multiple blank lines into single blank line
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Strip leading/trailing whitespace from each line
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(lines)

    return text.strip()
