import re

import pymupdf


def normalize_text(text: str) -> str:
    """Clean extracted text while preserving paragraph boundaries."""

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_text(
    file_content: bytes,
    file_type: str,
) -> tuple[str, int | None]:
    """Extract text from a PDF or TXT file."""

    if not file_content:
        raise ValueError("Uploaded file is empty.")

    file_type = file_type.lower().lstrip(".")

    if file_type == "pdf":
        try:
            with pymupdf.open(
                stream=file_content,
                filetype="pdf",
            ) as document:

                if document.is_encrypted:
                    raise ValueError(
                        "Password-protected PDFs are not supported."
                    )

                pages = [
                    page.get_text("text", sort=True)
                    for page in document
                ]

                total_pages = document.page_count

        except pymupdf.FileDataError as exc:
            raise ValueError("Invalid or corrupted PDF file.") from exc

        text = normalize_text("\n\n".join(pages))

        if not text:
            raise ValueError(
                "No extractable text found. Scanned PDFs are not supported."
            )

        return text, total_pages

    if file_type == "txt":
        try:
            text = file_content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("TXT file must use UTF-8 encoding.") from exc

        text = normalize_text(text)

        if not text:
            raise ValueError("TXT file contains no readable text.")

        return text, None

    raise ValueError("Unsupported file type. Only PDF and TXT are supported.")