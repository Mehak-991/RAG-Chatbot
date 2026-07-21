"""Document processing pipeline for PDF, DOCX, TXT, and OCR for scanned documents."""

import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Any, Tuple
from langchain_core.documents import Document

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    try:
        from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
    except ImportError:
        class RecursiveCharacterTextSplitter:
            def __init__(self, chunk_size=800, chunk_overlap=150):
                self.chunk_size = chunk_size
                self.chunk_overlap = chunk_overlap

            def split_documents(self, docs: List[Document]) -> List[Document]:
                chunks = []
                for doc in docs:
                    text = doc.page_content
                    start = 0
                    while start < len(text):
                        end = min(start + self.chunk_size, len(text))
                        chunk_text = text[start:end]
                        metadata = dict(doc.metadata)
                        metadata["chunk_id"] = len(chunks)
                        chunks.append(Document(page_content=chunk_text, metadata=metadata))
                        start += (self.chunk_size - self.chunk_overlap)
                        if start >= len(text):
                            break
                return chunks

def sanitize_text(text: str) -> str:
    """Remove non-printable control characters, raw binary stream noise, and corrupted font glyphs."""
    if not text:
        return ""
    # Remove control characters
    clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", " ", text)
    # Remove replacement character \ufffd, Private Use Area (\ue000-\uf8ff), and obscure symbol ranges
    clean = re.sub(r"[\ufffd\uE000-\uF8FF\U00013000-\U0001342F\U000E0000-\U000E07FF]", " ", clean)
    # Remove repetitive identical non-alphanumeric noise symbols (e.g. +++++ or **** or 𓈀𓈀𓈀)
    clean = re.sub(r"([^\w\s])\1{3,}", r"\1", clean)
    # Collapse multiple spaces and excessive newlines
    clean = re.sub(r"[ \t]+", " ", clean)
    clean = re.sub(r"\n{3,}", "\n\n", clean)
    return clean.strip()

def is_meaningful_text(text: str) -> bool:
    """Validate if extracted text contains readable human text rather than garbled font glyphs."""
    if not text or len(text.strip()) < 30:
        return False
    # Check word characters (alphanumeric & letters across languages)
    words = re.findall(r"\w+", text)
    total_words = len(words)
    if total_words < 5:
        return False
    # Check ratio of letter/number chars vs total chars
    alphanumeric_chars = sum(len(w) for w in words)
    total_chars = len(text.strip())
    if total_chars == 0:
        return False
    ratio = alphanumeric_chars / total_chars
    return ratio >= 0.35

def extract_text_from_pdf(file_path: Path) -> Tuple[List[Tuple[int, str]], bool]:
    """Extract clean text from PDF page by page using PyMuPDF / PyPDF. Return ([(page_num, text)], is_scanned)."""
    pages_text: List[Tuple[int, str]] = []
    is_scanned = False

    def get_full_text(pages: List[Tuple[int, str]]) -> str:
        return " ".join(txt for _, txt in pages).strip()

    # 1. Try fitz (PyMuPDF - most reliable text & layout extractor)
    try:
        import fitz
        doc = fitz.open(str(file_path))
        temp_pages = []
        for idx, page in enumerate(doc):
            raw_txt = page.get_text() or ""
            clean_txt = sanitize_text(raw_txt)
            temp_pages.append((idx + 1, clean_txt))
        if is_meaningful_text(get_full_text(temp_pages)):
            pages_text = temp_pages
    except Exception:
        pass

    # 2. Try PyPDF (pypdf) if PyMuPDF failed or returned garbage
    if not pages_text:
        try:
            import pypdf
            reader = pypdf.PdfReader(str(file_path))
            temp_pages = []
            for idx, page in enumerate(reader.pages):
                raw_txt = page.extract_text() or ""
                clean_txt = sanitize_text(raw_txt)
                temp_pages.append((idx + 1, clean_txt))
            if is_meaningful_text(get_full_text(temp_pages)):
                pages_text = temp_pages
        except Exception:
            pass

    # 3. Try pdfplumber if fitz & pypdf failed
    if not pages_text:
        try:
            import pdfplumber
            with pdfplumber.open(str(file_path)) as pdf:
                temp_pages = []
                for idx, page in enumerate(pdf.pages):
                    clean_txt = sanitize_text(page.extract_text() or "")
                    temp_pages.append((idx + 1, clean_txt))
                if is_meaningful_text(get_full_text(temp_pages)):
                    pages_text = temp_pages
        except Exception:
            pass

    # If no text extractor yielded meaningful text, mark as scanned for OCR
    full_extracted = get_full_text(pages_text)
    if not pages_text or not is_meaningful_text(full_extracted):
        is_scanned = True

    return pages_text, is_scanned

def extract_text_from_docx(file_path: Path) -> List[Tuple[int, str]]:
    """Extract text from DOCX file using python-docx or fallback zipfile XML parser."""
    pages_text: List[Tuple[int, str]] = []
    
    # 1. Try python-docx
    try:
        import docx
        doc = docx.Document(str(file_path))
        full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
        clean_txt = sanitize_text(full_text)
        pages_text.append((1, clean_txt))
        return pages_text
    except Exception:
        pass
        
    # 2. Fallback XML parsing directly from docx zip
    try:
        with zipfile.ZipFile(file_path) as z:
            xml_content = z.read("word/document.xml")
            tree = ET.fromstring(xml_content)
            texts = []
            for elem in tree.iter():
                if elem.tag.endswith("t") and elem.text:
                    texts.append(elem.text)
            clean_txt = sanitize_text(" ".join(texts))
            pages_text.append((1, clean_txt))
            return pages_text
    except Exception:
        pass

    return [(1, "Failed to parse DOCX file.")]

def perform_ocr(file_path: Path) -> List[Tuple[int, str]]:
    """Perform OCR on scanned PDF or image file using pytesseract, PIL, or PyMuPDF pixmaps."""
    try:
        from PIL import Image
        import pytesseract
        
        if file_path.suffix.lower() in [".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"]:
            img = Image.open(file_path)
            ocr_text = pytesseract.image_to_string(img)
            clean_ocr = sanitize_text(ocr_text)
            return [(1, clean_ocr if clean_ocr else "[OCR: No readable text found in image]")]
        
        # 1. Try PyMuPDF page rendering to image + Tesseract OCR
        try:
            import fitz
            doc = fitz.open(str(file_path))
            pages = []
            for idx, page in enumerate(doc):
                pix = page.get_pixmap(dpi=150)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                txt = pytesseract.image_to_string(img)
                clean_txt = sanitize_text(txt)
                if clean_txt:
                    pages.append((idx + 1, clean_txt))
            if pages:
                return pages
        except Exception:
            pass

        # 2. Try pdf2image + Tesseract OCR
        try:
            from pdf2image import convert_from_path
            images = convert_from_path(str(file_path))
            pages = []
            for idx, img in enumerate(images):
                txt = pytesseract.image_to_string(img)
                pages.append((idx + 1, sanitize_text(txt)))
            if pages:
                return pages
        except Exception:
            pass
            
    except Exception:
        pass

    return [(1, f"[OCR Note: Document {file_path.name} could not be processed via OCR engine.]")]

def process_file_to_chunks(
    file_path: Path,
    file_id: str,
    user_id: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150
) -> Tuple[List[Document], Dict[str, Any]]:
    """Parse file, run OCR if needed, chunk text, and return LangChain Document list and summary metadata."""
    filename = file_path.name
    ext = file_path.suffix.lower()
    pages_text: List[Tuple[int, str]] = []
    ocr_applied = False

    if ext == ".pdf":
        extracted_pages, is_scanned = extract_text_from_pdf(file_path)
        full_extracted = " ".join(txt for _, txt in extracted_pages).strip()

        if is_scanned and not is_meaningful_text(full_extracted):
            ocr_pages = perform_ocr(file_path)
            full_ocr = " ".join(txt for _, txt in ocr_pages).strip()
            if is_meaningful_text(full_ocr):
                pages_text = ocr_pages
                ocr_applied = True
            elif extracted_pages and len(full_extracted) > 20:
                # Preserve extracted text if OCR failed or engine missing
                pages_text = extracted_pages
            else:
                pages_text = ocr_pages
        else:
            pages_text = extracted_pages
    elif ext in [".docx", ".doc"]:
        pages_text = extract_text_from_docx(file_path)
    elif ext in [".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"]:
        pages_text = perform_ocr(file_path)
        ocr_applied = True
    else:  # Plain text / markdown / code
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                pages_text = [(1, sanitize_text(f.read()))]
        except Exception:
            pages_text = [(1, "")]

    # Build initial LangChain Document objects
    raw_documents = []
    total_length = 0
    for page_num, content in pages_text:
        clean_content = sanitize_text(content)
        if clean_content:
            total_length += len(clean_content)
            doc = Document(
                page_content=clean_content,
                metadata={
                    "source": filename,
                    "page": page_num,
                    "file_id": file_id,
                    "user_id": user_id,
                    "ocr_applied": ocr_applied
                }
            )
            raw_documents.append(doc)

    if not raw_documents:
        raw_documents = [
            Document(
                page_content=f"Document '{filename}' could not be parsed as text.",
                metadata={
                    "source": filename,
                    "page": 1,
                    "file_id": file_id,
                    "user_id": user_id,
                    "ocr_applied": ocr_applied
                }
            )
        ]

    # Chunking using RecursiveCharacterTextSplitter
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )
    chunked_documents = text_splitter.split_documents(raw_documents)
    
    # Filter out empty or pure punctuation chunks
    filtered_chunks = []
    for idx, chunk in enumerate(chunked_documents):
        clean_text = chunk.page_content.strip()
        if len(clean_text) > 10:
            chunk.metadata["chunk_id"] = len(filtered_chunks)
            chunk.page_content = clean_text
            filtered_chunks.append(chunk)

    if not filtered_chunks:
        filtered_chunks = raw_documents

    doc_info = {
        "file_id": file_id,
        "filename": filename,
        "total_pages": len(pages_text),
        "total_chunks": len(filtered_chunks),
        "total_characters": total_length,
        "ocr_applied": ocr_applied
    }

    return filtered_chunks, doc_info
