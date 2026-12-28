"""CPU-lightweight OCR and visual cues with optional OpenCV acceleration.

Works seamlessly with Pillow + PyMuPDF on low-RAM laptops (8 GB, Core i3-N305)
and automatically enables OpenCV preprocessing and Hough-circle
seal heuristics when `opencv-python-headless` is installed.
"""

from io import BytesIO
from pathlib import Path
import shutil
import subprocess
from typing import Any

from PIL import Image, ImageFilter, ImageOps, ImageStat
import pytesseract

try:
    import cv2  # type: ignore
    import numpy as np  # type: ignore
    HAS_OPENCV = True
except ImportError:
    cv2 = None
    np = None
    HAS_OPENCV = False

COMMON_WINDOWS_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]


def find_tesseract_binary() -> str | None:
    """Locate local Tesseract OCR executable without requiring environment edits."""
    in_path = shutil.which("tesseract")
    if in_path:
        return in_path
    for candidate in COMMON_WINDOWS_TESSERACT_PATHS:
        if Path(candidate).is_file():
            return candidate
    return None


def find_libreoffice_binary() -> str | None:
    """Locate local LibreOffice headless binary for legacy Office conversions."""
    in_path = shutil.which("soffice")
    if in_path:
        return in_path
    win_default = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
    if win_default.is_file():
        return str(win_default)
    return None


def decode_image_bytes_to_pil(content: bytes) -> Image.Image | None:
    """Safely decode raw image bytes using Pillow."""
    try:
        img = Image.open(BytesIO(content))
        img.load()
        return img.convert("RGB")
    except Exception:
        return None


def _pil_to_bgr(img: Image.Image) -> Any:
    arr = np.array(img.convert("RGB"))
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def preprocess_pil_for_ocr(img: Image.Image) -> Image.Image:
    """Lightweight grayscale + cap-resize + noise reduction + contrast normalization for CPU OCR."""
    gray = ImageOps.grayscale(img)
    w, h = gray.size
    max_dim = max(w, h)
    if max_dim > 2200:
        scale = 2200 / max_dim
        gray = gray.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    elif 0 < max_dim < 1000:
        scale = min(2.5, 1400 / max_dim)
        gray = gray.resize((int(w * scale), int(h * scale)), Image.Resampling.BICUBIC)
    gray = gray.filter(ImageFilter.MedianFilter(size=3))
    gray = ImageOps.autocontrast(gray, cutoff=1)
    return gray


def _deskew_with_tesseract_osd(img: Image.Image) -> Image.Image:
    """Best-effort 90/180/270 rotation correction using Tesseract OSD."""
    try:
        osd = pytesseract.image_to_osd(img)
        for line in osd.splitlines():
            if line.lower().startswith("rotate:"):
                angle = int(line.split(":", 1)[1].strip())
                if angle in (90, 180, 270):
                    return img.rotate(-angle, expand=True)
    except Exception:
        pass
    return img


def run_ocr_on_pil(img: Image.Image) -> tuple[str, bool, str]:
    """Run local Tesseract OCR if installed. Returns `(text, available, notes)`."""
    binary = find_tesseract_binary()
    if not binary:
        return (
            "",
            False,
            "Tesseract OCR is not installed locally. Install via `winget install UB-Mannheim.TesseractOCR` to enable scanned-image text extraction.",
        )

    pytesseract.pytesseract.tesseract_cmd = binary
    try:
        processed = preprocess_pil_for_ocr(img)
        processed = _deskew_with_tesseract_osd(processed)
        text = pytesseract.image_to_string(processed, config="--oem 1 --psm 3", timeout=30)
        cleaned = text.strip()
        if not cleaned:
            return "", True, "OCR ran successfully but could not extract readable text. Please upload a clearer, well-lit image."
        return cleaned, True, f"OCR extracted {len(cleaned)} characters using local Tesseract."
    except (subprocess.TimeoutExpired, RuntimeError) as exc:
        return "", True, f"Tesseract OCR timeout/error: {exc}"
    except Exception as exc:
        return "", True, f"Tesseract OCR error: {exc}"


def analyze_visual_cues_pil(img: Image.Image) -> dict:
    """Heuristic visual analysis for header emblems, circular seals, and image sharpness.

    IMPORTANT: Visual cues are supporting signals ONLY — never standalone proof of authenticity.
    """
    w, h = img.size
    if w == 0 or h == 0:
        return {"logo_candidate": False, "seal_candidate": False, "sharpness_score": 0.0}

    if HAS_OPENCV:
        bgr = _pil_to_bgr(img)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        header = gray[: max(1, int(h * 0.18)), :]
        edges = cv2.Canny(header, 80, 180)
        header_density = float(np.count_nonzero(edges)) / float(header.size)
        logo_candidate = header_density > 0.025
        seal_candidate = False
        try:
            small = cv2.resize(gray, (min(w, 900), int(h * min(w, 900) / w))) if w > 900 else gray
            blurred = cv2.medianBlur(small, 5)
            circles = cv2.HoughCircles(
                blurred, cv2.HOUGH_GRADIENT, dp=1.2, minDist=80,
                param1=100, param2=42, minRadius=22, maxRadius=130,
            )
            seal_candidate = circles is not None and len(circles[0]) > 0
        except Exception:
            seal_candidate = False
        return {
            "engine": "opencv",
            "logo_candidate": bool(logo_candidate),
            "seal_candidate": bool(seal_candidate),
            "header_edge_density": round(header_density, 4),
            "sharpness_score": round(blur_score, 1),
            "low_quality_warning": blur_score < 60.0,
            "dimensions": f"{w}x{h}",
        }

    # Lightweight Pillow fallback (zero extra native binaries needed)
    gray = ImageOps.grayscale(img)
    edge_img = gray.filter(ImageFilter.FIND_EDGES)
    header_crop = edge_img.crop((0, 0, w, max(1, int(h * 0.18))))
    header_mean = ImageStat.Stat(header_crop).mean[0] / 255.0
    overall_std = ImageStat.Stat(edge_img).stddev[0]
    return {
        "engine": "pillow",
        "logo_candidate": header_mean > 0.04,
        "seal_candidate": False,
        "header_edge_density": round(header_mean, 4),
        "sharpness_score": round(overall_std, 1),
        "low_quality_warning": overall_std < 12.0,
        "dimensions": f"{w}x{h}",
    }
