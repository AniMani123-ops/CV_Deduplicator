# app/utils/extractor.py
import os
import io
import glob  # Used for wildcard matching on Windows paths
import docx
import easyocr
import numpy as np
from pypdf import PdfReader
from pdf2image import convert_from_bytes
from PIL import Image
from fastapi import HTTPException

class HybridExtractor:
    def __init__(self):
        # Lazy initialization prevents blocking server boot-up
        self._ocr_reader = None

    def _get_ocr_reader(self):
        """Initializes EasyOCR only when requested, protecting server boot-up."""
        if self._ocr_reader is None:
            try:
                self._ocr_reader = easyocr.Reader(['en'], gpu=False)
            except Exception as e:
                raise HTTPException(
                    status_code=503,
                    detail=f"OCR Engine model weight initialization failed: {str(e)}"
                )
        return self._ocr_reader

    def extract_text(self, file_bytes: bytes, filename: str) -> str:
        """Determines file type, runs standard extraction, and aggregates OCR streams."""
        text = ""
        ext = filename.split(".")[-1].lower()

        # 1. Handle Word Documents (.docx) with aggressive hybrid screenshot scanning
        if ext in ["doc", "docx"]:
            try:
                doc = docx.Document(io.BytesIO(file_bytes))
                typed_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
                screenshot_text = self._ocr_docx_images(doc)
                text = f"{typed_text}\n{screenshot_text}".strip()
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Word Document parsing failed: {str(e)}")

        # 2. Handle Digital or Scanned PDFs (.pdf) with aggressive hybrid screenshot scanning
        elif ext == "pdf":
            try:
                digital_text = self._extract_standard_pdf(file_bytes)
                ocr_text = self._ocr_pdf_bytes(file_bytes)
                text = f"{digital_text}\n{ocr_text}".strip()
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"PDF hybrid parsing failed: {str(e)}")

        # 3. Handle Raw Image Screenshots (.png, .jpg, .jpeg)
        elif ext in ["png", "jpg", "jpeg"]:
            text = self._ocr_raw_image_bytes(file_bytes)
        
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported file extension: .{ext}")
                
        return text.strip()

    def _extract_standard_pdf(self, file_bytes: bytes) -> str:
        """Standard layout extraction for digital text PDFs."""
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            text_runs = []
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_runs.append(page_text)
            return "\n".join(text_runs)
        except Exception:
            return ""

    def _ocr_pdf_bytes(self, file_bytes: bytes) -> str:
        """Converts PDF pages into flat image buffers and executes EasyOCR."""
        poppler_bin = None
        try:
            utils_dir = os.path.dirname(os.path.abspath(__file__))
            app_dir = os.path.dirname(utils_dir)
            project_root = os.path.dirname(app_dir)
            
            possible_local_patterns = [
                os.path.join(project_root, "poppler*", "bin"),
                os.path.join(project_root, "poppler*", "*", "bin"),
                os.path.join(project_root, "poppler", "bin"),
                os.path.join(project_root, "**", "poppler*", "bin"),
            ]
            
            for pattern in possible_local_patterns:
                matches = glob.glob(pattern, recursive=True)
                if matches and os.path.exists(matches[0]):
                    poppler_bin = matches[0]
                    break
            
            if not poppler_bin:
                user_profile = os.environ.get("USERPROFILE", "C:\\Users")
                system_pattern = os.path.join(
                    user_profile, "AppData", "Local", "Microsoft", "WinGet", 
                    "Packages", "oschwartz10612.poppler*", "bin"
                )
                system_matches = glob.glob(system_pattern)
                if system_matches:
                    poppler_bin = system_matches[0]

            print(f"📦 SYSTEM LOG | Auto-Resolved Poppler Binary Path: {poppler_bin}")
            
            kwargs = {}
            if poppler_bin:
                kwargs["poppler_path"] = poppler_bin
            
            images = convert_from_bytes(file_bytes, **kwargs)
            ocr_runs = []
            reader = self._get_ocr_reader()
            
            for img in images:
                if img.mode != "RGB":
                    img = img.convert("RGB")
                results = reader.readtext(np.array(img), detail=0)
                clean_strings = [str(x) for x in results]
                ocr_runs.append("\n".join(clean_strings))
            return "\n".join(ocr_runs)
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"PDF pixel rendering failed. Attempted Target Path: '{poppler_bin}'. System Details: {str(e)}"
            )

    def _ocr_docx_images(self, doc_object) -> str:
        """Extracts individual inline binary blobs inside a docx wrapper for OCR mapping."""
        try:
            ocr_runs = []
            reader = self._get_ocr_reader()
            for rel in doc_object.part.relations.values():
                if "image" in rel.target_ref:
                    image_bytes = rel.target_part.blob
                    img = Image.open(io.BytesIO(image_bytes))
                    if img.mode != "RGB":
                        img = img.convert("RGB")
                    results = reader.readtext(np.array(img), detail=0)
                    clean_strings = [str(x) for x in results]
                    ocr_runs.append("\n".join(clean_strings))
            return "\n".join(ocr_runs)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Embedded Word image OCR failed: {str(e)}")

    def _ocr_raw_image_bytes(self, file_bytes: bytes) -> str:
        """Processes raw image files directly through the pixel analyzer."""
        try:
            reader = self._get_ocr_reader()
            img = Image.open(io.BytesIO(file_bytes))
            if img.mode != "RGB":
                img = img.convert("RGB")
            results = reader.readtext(np.array(img), detail=0)
            clean_strings = [str(x) for x in results]
            return "\n".join(clean_strings)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Direct Image OCR pixel mapping failed: {str(e)}")