"""Multi-format academic document extractor, metadata inspector, and entity parser.

Supported formats (zero API keys, CPU-only, temp files cleaned automatically):
- PDF: .pdf (detects corrupted and password-protected/encrypted PDFs)
- Word / Text: .docx, .doc (LibreOffice headless), .txt, .rtf, .odt
- Images: .jpg, .jpeg, .png, .tiff, .bmp
- Presentations: .pptx, .ppt (LibreOffice headless)
- Spreadsheets: .xlsx, .xls (LibreOffice headless), .csv, .ods
"""

import csv
from dataclasses import dataclass, field
from io import BytesIO, StringIO
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from docx import Document as DocxDocument
from odf import opendocument, text as odf_text
from openpyxl import load_workbook
from PIL import Image
from pptx import Presentation
import pymupdf
from pypdf import PdfReader
from striprtf.striprtf import rtf_to_text

from app.services.ocr_service import (
    analyze_visual_cues_pil,
    decode_image_bytes_to_pil,
    find_libreoffice_binary,
    run_ocr_on_pil,
)

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".pdf",
        ".doc",
        ".docx",
        ".txt",
        ".rtf",
        ".odt",
        ".jpg",
        ".jpeg",
        ".png",
        ".tiff",
        ".bmp",
        ".ppt",
        ".pptx",
        ".xls",
        ".xlsx",
        ".csv",
        ".ods",
    }
)

IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".tiff", ".bmp"})


class UnsupportedDocumentError(ValueError):
    """Raised when an uploaded document format is unsupported, encrypted, or corrupted."""


@dataclass
class ExtractionOutput:
    text: str = ""
    extraction_method: str = ""
    ocr_used: bool = False
    ocr_available: bool = True
    ocr_notes: str = ""
    metadata: dict = field(default_factory=dict)
    qr_codes: list[str] = field(default_factory=list)
    visual: dict = field(default_factory=dict)
    has_pdf_embedded_sig: bool = False
    pdf_sig_notes: str = ""
    is_encrypted: bool = False
    entities: dict = field(default_factory=dict)


def _convert_via_libreoffice(content: bytes, ext: str, target_ext: str) -> bytes:
    """Convert legacy Office files (.doc/.ppt/.xls) headlessly using local LibreOffice."""
    soffice = find_libreoffice_binary()
    if not soffice:
        raise UnsupportedDocumentError(
            f"LibreOffice is required to convert legacy {ext} files. Please install LibreOffice or convert to {target_ext}."
        )
    with tempfile.TemporaryDirectory(prefix="campusseal_lo_") as tmp:
        src = Path(tmp) / f"input{ext}"
        src.write_bytes(content)
        proc = subprocess.run(
            [
                soffice,
                "--headless",
                "--norestore",
                "--convert-to",
                target_ext.lstrip("."),
                "--outdir",
                tmp,
                str(src),
            ],
            capture_output=True,
            timeout=45,
            check=False,
        )
        out = Path(tmp) / f"input{target_ext}"
        if proc.returncode != 0 or not out.is_file():
            raise UnsupportedDocumentError(
                f"Could not convert {ext} file via LibreOffice. File may be password-protected or corrupted."
            )
        return out.read_bytes()


def _inspect_pdf_signatures(content: bytes) -> tuple[bool, str]:
    """Detect embedded cryptographic PDF signatures (/Sig /ByteRange) locally."""
    try:
        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted:
            return False, "PDF is encrypted; signature fields cannot be inspected without decryption."
        fields = reader.get_fields() or {}
        sig_fields = [
            name for name, field in fields.items() if str(field.get("/FT")) == "/Sig"
        ]
        if sig_fields or (b"/ByteRange" in content and b"/adbe.pkcs7" in content):
            return (
                True,
                f"Embedded PDF signature field(s) detected ({', '.join(sig_fields) or 'PKCS#7 ByteRange'}). Full X.509 CA chain validation requires the issuing university root certificate.",
            )
    except Exception:
        pass
    return False, "No embedded PDF cryptographic signature found."


def _pixmap_to_pil(pix: pymupdf.Pixmap) -> Image.Image:
    mode = "RGBA" if pix.n == 4 else "RGB"
    return Image.frombytes(mode, (pix.width, pix.height), pix.samples).convert("RGB")


def _extract_pdf(content: bytes) -> ExtractionOutput:
    out = ExtractionOutput(extraction_method="pymupdf+pypdf")
    if not content.startswith(b"%PDF-"):
        raise UnsupportedDocumentError("File is not a valid PDF document (missing %PDF- header).")

    try:
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            if doc.is_encrypted:
                out.is_encrypted = True
                out.metadata = {"page_count": 0, "raw_metadata": {"encrypted": "true"}}
                out.entities = {"document_category": "Encrypted PDF"}
                out.pdf_sig_notes = "Encrypted/password-protected PDF cannot be read without the password."
                return out

            meta = doc.metadata or {}
            page_count = len(doc)
            if page_count < 1:
                raise UnsupportedDocumentError("PDF contains zero pages.")

            texts: list[str] = []
            embedded_images = 0
            for idx, page in enumerate(doc):
                texts.append(page.get_text("text") or "")
                embedded_images += len(page.get_images(full=False))
                if idx == 0:
                    pix = page.get_pixmap(dpi=140)
                    pil_img = _pixmap_to_pil(pix)
                    out.visual = analyze_visual_cues_pil(pil_img)

            out.text = "\n".join(texts).strip()
            out.metadata = {
                "author": meta.get("author") or None,
                "creator_software": meta.get("creator") or None,
                "producer": meta.get("producer") or None,
                "title_meta": meta.get("title") or None,
                "subject_meta": meta.get("subject") or None,
                "creation_date_raw": meta.get("creationDate") or None,
                "modification_date_raw": meta.get("modDate") or None,
                "page_count": page_count,
                "embedded_image_count": embedded_images,
                "raw_metadata": {k: str(v) for k, v in meta.items() if v},
            }

            if len(out.text) < 60:
                ocr_texts: list[str] = []
                notes: list[str] = []
                available = True
                for page_idx in range(min(page_count, 3)):
                    pix = doc[page_idx].get_pixmap(dpi=180)
                    pil_img = _pixmap_to_pil(pix)
                    txt, avail, note = run_ocr_on_pil(pil_img)
                    available = avail
                    if note:
                        notes.append(note)
                    if txt:
                        ocr_texts.append(txt)
                out.ocr_used = True
                out.ocr_available = available
                out.ocr_notes = " | ".join(notes[:2])
                if ocr_texts:
                    out.text = "\n".join(ocr_texts).strip()
                    out.extraction_method = "pymupdf+tesseract_ocr"
    except UnsupportedDocumentError:
        raise
    except Exception as exc:
        raise UnsupportedDocumentError(f"PDF could not be parsed (corrupted or unsupported): {exc}") from exc

    out.has_pdf_embedded_sig, out.pdf_sig_notes = _inspect_pdf_signatures(content)
    return out


def _extract_image(content: bytes, ext: str) -> ExtractionOutput:
    out = ExtractionOutput(extraction_method=f"image+ocr ({ext})")
    pil_img = decode_image_bytes_to_pil(content)
    if pil_img is None:
        raise UnsupportedDocumentError(f"Image file ({ext}) is corrupted or unreadable.")

    out.visual = analyze_visual_cues_pil(pil_img)
    txt, available, note = run_ocr_on_pil(pil_img)
    out.text = txt
    out.ocr_used = True
    out.ocr_available = available
    out.ocr_notes = note
    out.metadata = {
        "page_count": 1,
        "embedded_image_count": 1,
        "raw_metadata": {"dimensions": out.visual.get("dimensions", "unknown")},
    }
    return out


def _extract_docx(content: bytes) -> ExtractionOutput:
    out = ExtractionOutput(extraction_method="python-docx")
    try:
        doc = DocxDocument(BytesIO(content))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
        out.text = "\n".join(parts).strip()

        props = doc.core_properties
        with zipfile.ZipFile(BytesIO(content)) as zf:
            img_count = sum(1 for n in zf.namelist() if n.startswith("word/media/"))

        out.metadata = {
            "author": props.author or None,
            "creator_software": "Microsoft Word / OOXML",
            "title_meta": props.title or None,
            "subject_meta": props.subject or None,
            "creation_date_raw": str(props.created) if props.created else None,
            "modification_date_raw": str(props.modified) if props.modified else None,
            "embedded_image_count": img_count,
            "raw_metadata": {
                k: str(v)
                for k, v in {
                    "author": props.author,
                    "last_modified_by": props.last_modified_by,
                    "category": props.category,
                    "revision": props.revision,
                }.items()
                if v
            },
        }
        out.visual = {"logo_candidate": img_count > 0, "seal_candidate": img_count >= 2}
    except Exception as exc:
        raise UnsupportedDocumentError(f"DOCX file could not be read: {exc}") from exc
    return out


def _extract_pptx(content: bytes) -> ExtractionOutput:
    out = ExtractionOutput(extraction_method="python-pptx")
    try:
        prs = Presentation(BytesIO(content))
        parts: list[str] = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    parts.append(shape.text.strip())
        props = prs.core_properties
        out.text = "\n".join(parts).strip()
        out.metadata = {
            "author": props.author or None,
            "creator_software": "PowerPoint / OOXML",
            "title_meta": props.title or None,
            "creation_date_raw": str(props.created) if props.created else None,
            "modification_date_raw": str(props.modified) if props.modified else None,
            "page_count": len(prs.slides),
            "raw_metadata": {"slides": str(len(prs.slides))},
        }
    except Exception as exc:
        raise UnsupportedDocumentError(f"PPTX file could not be read: {exc}") from exc
    return out


def _extract_xlsx(content: bytes) -> ExtractionOutput:
    out = ExtractionOutput(extraction_method="openpyxl")
    try:
        wb = load_workbook(BytesIO(content), read_only=True, data_only=True)
        parts: list[str] = []
        for sheet_name in wb.sheetnames[:10]:
            ws = wb[sheet_name]
            parts.append(f"[Sheet: {sheet_name}]")
            for idx, row in enumerate(ws.iter_rows(values_only=True)):
                if idx >= 500:
                    break
                line = " | ".join(str(c).strip() for c in row if c is not None and str(c).strip())
                if line:
                    parts.append(line)
        props = wb.properties
        out.text = "\n".join(parts).strip()
        out.metadata = {
            "author": props.creator or None,
            "creator_software": "Spreadsheet / OOXML",
            "title_meta": props.title or None,
            "creation_date_raw": str(props.created) if props.created else None,
            "modification_date_raw": str(props.modified) if props.modified else None,
            "page_count": len(wb.sheetnames),
            "raw_metadata": {"sheets": ", ".join(wb.sheetnames)},
        }
        wb.close()
    except Exception as exc:
        raise UnsupportedDocumentError(f"XLSX file could not be read: {exc}") from exc
    return out


def _extract_odf(content: bytes, ext: str) -> ExtractionOutput:
    out = ExtractionOutput(extraction_method=f"odfpy ({ext})")
    try:
        doc = opendocument.load(BytesIO(content))
        texts = [
            "".join(node.data for node in el.childNodes if hasattr(node, "data"))
            for el in doc.getElementsByType(odf_text.P)
        ]
        out.text = "\n".join(t.strip() for t in texts if t.strip())
        out.metadata = {"creator_software": f"OpenDocument ({ext})", "raw_metadata": {}}
    except Exception as exc:
        raise UnsupportedDocumentError(f"OpenDocument file ({ext}) could not be parsed: {exc}") from exc
    return out


def _extract_plain_text(content: bytes, ext: str) -> ExtractionOutput:
    out = ExtractionOutput(extraction_method=f"text ({ext})")
    try:
        raw = content.decode("utf-8", errors="replace")
    except Exception as exc:
        raise UnsupportedDocumentError(f"Text file could not be decoded: {exc}") from exc
    if ext == ".rtf":
        raw = rtf_to_text(raw)
        out.extraction_method = "striprtf"
    elif ext == ".csv":
        reader = csv.reader(StringIO(raw))
        raw = "\n".join(" | ".join(row) for row in list(reader)[:500])
        out.extraction_method = "csv"
    out.text = raw.strip()
    out.metadata = {"creator_software": f"Plain text ({ext})", "raw_metadata": {}}
    return out


def extract_document_content(content: bytes, extension: str) -> ExtractionOutput:
    """Dispatch document extraction safely based on file extension."""
    ext = extension.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise UnsupportedDocumentError(f"Unsupported file format: {ext}")

    if ext == ".pdf":
        result = _extract_pdf(content)
        if result.is_encrypted:
            return result
    elif ext in IMAGE_EXTENSIONS:
        result = _extract_image(content, ext)
    elif ext == ".docx":
        result = _extract_docx(content)
    elif ext == ".doc":
        converted = _convert_via_libreoffice(content, ".doc", ".docx")
        result = _extract_docx(converted)
        result.extraction_method = "libreoffice+python-docx"
    elif ext == ".pptx":
        result = _extract_pptx(content)
    elif ext == ".ppt":
        converted = _convert_via_libreoffice(content, ".ppt", ".pptx")
        result = _extract_pptx(converted)
        result.extraction_method = "libreoffice+python-pptx"
    elif ext == ".xlsx":
        result = _extract_xlsx(content)
    elif ext == ".xls":
        converted = _convert_via_libreoffice(content, ".xls", ".xlsx")
        result = _extract_xlsx(converted)
        result.extraction_method = "libreoffice+openpyxl"
    elif ext in (".odt", ".ods"):
        result = _extract_odf(content, ext)
    else:
        result = _extract_plain_text(content, ext)

    result.entities = extract_academic_entities(result.text, result.qr_codes, result.metadata)
    return result


# -------------------- Rule-Based Academic Entity Extraction --------------------
URL_RE = re.compile(r"https?://[^\s<>'\"\)]+", re.IGNORECASE)
SUBJECT_CODE_RE = re.compile(r"\b[A-Z]{2,3}\d{4}\b")
REGULATION_RE = re.compile(r"\b(?:regulations?|reg\.?)\s*[-:]?\s*(20\d{2})\b|\bR[- ]?(20\d{2})\b", re.IGNORECASE)
SEMESTER_RE = re.compile(r"\b(?:semester|sem\.?)\s*[-:]?\s*([1-8]|I{1,3}|IV|V|VI{1,2})\b|\b([1-8])(?:st|nd|rd|th)\s+semester\b", re.IGNORECASE)
ACAD_YEAR_RE = re.compile(r"\b(20\d{2}\s*[-–/]\s*(?:20)?\d{2})\b")
DATE_RE = re.compile(
    r"\b(\d{1,2}[./-]\d{1,2}[./-]20\d{2}|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+20\d{2})\b",
    re.IGNORECASE,
)
REF_RE = re.compile(
    r"\b(?:ref(?:\.|erence)?\s*(?:no\.?|id)?|circular\s*(?:no|id)|proc(?:\.|eedings)?\s*(?:no\.?)?|lr\.?\s*no\.?)\s*[:.#-]\s*([A-Z0-9][A-Z0-9/_-]{4,30})\b",
    re.IGNORECASE,
)
DEGREE_RE = re.compile(r"\b(B\.?\s?E\.?|B\.?\s?Tech\.?|M\.?\s?E\.?|M\.?\s?Tech\.?|M\.?\s?B\.?\s?A\.?|M\.?\s?C\.?\s?A\.?|Ph\.?\s?D\.?)\b", re.IGNORECASE)
# Anna University 12-digit register number pattern: e.g., 210421104001 (4-digit college + 2-digit year + 3-digit branch + 3-digit serial)
AU_REG_NO_RE = re.compile(r"\b\d{12}\b")
STUDENT_NAME_RE = re.compile(r"\b(?:student\s*name|name\s+of\s+the\s+candidate|candidate\s*name)[:.\s-]+([A-Z][A-Za-z.\s]{2,50})", re.IGNORECASE)
GPA_RE = re.compile(r"\b(CGPA|SGPA|GPA)[:.\s=-]+(\d{1,2}(?:\.\d{1,2})?)\b", re.IGNORECASE)
MARKS_RE = re.compile(r"\b(?:marks?|score|total)[:.\s=-]+(\d{1,3})\s*/\s*100\b", re.IGNORECASE)


def extract_academic_entities(text: str, qr_codes: list[str], metadata: dict) -> dict:
    """Extract structured university, student, and academic entities (zero API keys)."""
    low = text.lower()

    university_name = None
    if any(k in low for k in ("anna university", "centre for academic courses", "ceg", "annauniv.edu")):
        university_name = "Anna University"
    else:
        uni_match = re.search(r"([A-Z][A-Za-z&.\s]{3,60}\bUniversity\b)", text)
        if uni_match:
            university_name = uni_match.group(1).strip()

    if any(k in low for k in ("hall ticket", "timetable", "time table", "examination schedule", "arrear", "revaluation")):
        doc_category = "Examination Notice"
    elif any(k in low for k in ("syllabus", "curriculum", "credit system", "cbcs")):
        doc_category = "Curriculum / Syllabus"
    elif any(k in low for k in ("tuition fee", "exam fee", "fee payment", "laboratory fee", "fee circular")):
        doc_category = "Fee Circular"
    elif any(k in low for k in ("bonafide", "provisional certificate", "transcript", "mark sheet", "grade sheet", "statement of grades")):
        doc_category = "Academic Certificate / Grade Sheet"
    elif any(k in low for k in ("workshop", "seminar", "symposium", "conference")):
        doc_category = "Event Circular"
    else:
        doc_category = "Academic Circular / Notice"

    dept_map = {
        "computer science": "Computer Science and Engineering",
        "electronics and communication": "Electronics and Communication Engineering",
        "electrical and electronics": "Electrical and Electronics Engineering",
        "mechanical engineering": "Mechanical Engineering",
        "civil engineering": "Civil Engineering",
        "information technology": "Information Technology",
        "examination cell": "Controller of Examinations",
        "controller of examinations": "Controller of Examinations",
        "centre for academic courses": "Centre for Academic Courses",
        "centre for research": "Centre for Research",
        "finance": "Finance & Fee Section",
    }
    department = None
    for needle, label in dept_map.items():
        if needle in low:
            department = label
            break

    title = metadata.get("title_meta")
    if not title:
        for line in text.splitlines():
            clean = line.strip()
            if 8 <= len(clean) <= 140 and "campusseal" not in clean.lower():
                title = clean
                break

    reg_match = REGULATION_RE.search(text)
    regulation = f"R{reg_match.group(1) or reg_match.group(2)}" if reg_match else None

    sem_match = SEMESTER_RE.search(text)
    semester = (sem_match.group(1) or sem_match.group(2)) if sem_match else None

    acad_match = ACAD_YEAR_RE.search(text)
    dates = DATE_RE.findall(text)
    ref_match = REF_RE.search(text)
    deg_match = DEGREE_RE.search(text)
    reg_numbers = sorted(set(AU_REG_NO_RE.findall(text)))[:10]
    student_match = STUDENT_NAME_RE.search(text)
    gpa_findings = [(m.group(1).upper(), float(m.group(2))) for m in GPA_RE.finditer(text)]
    marks_findings = [int(m.group(1)) for m in MARKS_RE.finditer(text)]

    signatory = None
    sig_match = re.search(
        r"(controller of examinations|additional controller of examinations|registrar|dean|head of the department|hod|issued by[:\s]+[A-Za-z.\s]{3,60})",
        text,
        re.IGNORECASE,
    )
    if sig_match:
        signatory = sig_match.group(1).strip()

    urls = sorted({u.rstrip(".,;") for u in URL_RE.findall(text)})
    for q in qr_codes:
        if q.lower().startswith(("http://", "https://")) and q not in urls:
            urls.append(q)

    subject_codes = sorted(set(SUBJECT_CODE_RE.findall(text)))

    return {
        "university_name": university_name,
        "document_title": title[:290] if title else None,
        "document_category": doc_category,
        "department": department,
        "degree": deg_match.group(1).strip() if deg_match else None,
        "course": None,
        "subject_codes": subject_codes[:40],
        "regulation": regulation,
        "semester": semester,
        "examination_date": dates[0] if dates else None,
        "academic_year": acad_match.group(1) if acad_match else None,
        "reference_number": ref_match.group(1).strip() if ref_match else None,
        "publication_date": dates[0] if dates else None,
        "signatory_info": signatory[:240] if signatory else None,
        "register_numbers": reg_numbers,
        "student_name": student_match.group(1).strip() if student_match else None,
        "gpa_findings": gpa_findings,
        "marks_findings": marks_findings,
        "urls": urls[:30],
    }
