import re
import pdfplumber


class PDFParseError(Exception):
    pass


def extract_cv_text(file) -> str:
    """Extract text from an uploaded CV PDF.

    `file` is whatever Streamlit's file_uploader hands us — a file-like
    object with a .read() method. pdfplumber accepts that directly.
    """
    try:
        with pdfplumber.open(file) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
    except Exception as e:
        raise PDFParseError(f"Could not read the PDF: {e}") from e

    text = "\n".join(pages).strip()
    if not text:
        raise PDFParseError(
            "No text could be extracted. The CV might be a scanned image — "
            "try a PDF with selectable text."
        )

    # Collapse runs of whitespace. CVs often have weird spacing from
    # multi-column layouts, and the LLM doesn't need to see that.
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text
