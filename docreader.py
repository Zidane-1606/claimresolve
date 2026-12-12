import pdfplumber


def extract_text(uploaded_file):
    """Return the text of an uploaded PDF or TXT file. Scanned PDFs return an empty string."""
    name = uploaded_file.name.lower()
    uploaded_file.seek(0)
    if name.endswith(".pdf"):
        with pdfplumber.open(uploaded_file) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
        return "\n".join(pages).strip()
    return uploaded_file.read().decode("utf-8", errors="ignore").strip()