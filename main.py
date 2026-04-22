from fastapi import FastAPI, UploadFile, File, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

import pdfplumber
import pytesseract
from pdf2image import convert_from_bytes
import io
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="PDF2Text OCR", description="Text recognition from PDF")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ---------- TEXT EXTRACTION ----------
def extract_text_layer(pdf_bytes: bytes) -> str:
    """Extracts a text layer from a PDF"""
    text_parts = []
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text_parts.append(f"--- Page {page_num} (text layer) ---\n{page_text}\n")
        return "\n".join(text_parts)
    except Exception as e:
        logger.error(f"Error when extracting the text layer: {e}")
        return ""


# ---------- OCR ----------
def ocr_pdf(pdf_bytes: bytes) -> str:
    """Performs OCR recognition of the entire PDF"""
    text_parts = []
    try:
        images = convert_from_bytes(pdf_bytes, dpi=200)
        
        for page_num, img in enumerate(images, 1):
            # We recognize Russian and English
            page_text = pytesseract.image_to_string(img, lang="rus+eng")
            if page_text and page_text.strip():
                text_parts.append(f"--- Page {page_num} (OCR) ---\n{page_text}\n")
            else:
                # We try only Russian
                page_text_ru = pytesseract.image_to_string(img, lang="rus")
                if page_text_ru and page_text_ru.strip():
                    text_parts.append(f"--- Page {page_num} (OCR, russian) ---\n{page_text_ru}\n")
                else:
                    text_parts.append(f"--- Page {page_num} (OCR) ---\n[Couldn't recognize the text]\n")
        
        return "\n".join(text_parts)
    except Exception as e:
        logger.error(f"Error at OCR: {e}")
        return ""


# ---------- COMBINED EXTRACTION ----------
def extract_all_text(pdf_bytes: bytes) -> tuple[str, str, bool]:
    """
        Combines the text layer and OCR.
        Returns: (full_text, source, success)
    """
    # Getting a text layer
    text_layer = extract_text_layer(pdf_bytes)
    
    # Getting OCR text
    ocr_text = ocr_pdf(pdf_bytes)
    
    # Combine: first the text layer, then the OCR (if available)
    combined_parts = []
    
    if text_layer.strip():
        combined_parts.append(text_layer)
    
    if ocr_text.strip():
        # Check if the text layer is already duplicated
        if text_layer.strip():
            combined_parts.append("\n--- Additionally recognized OCR ---\n")
        combined_parts.append(ocr_text)
    
    full_text = "\n".join(combined_parts)
    
    # Defining the source
    if text_layer.strip() and ocr_text.strip():
        source = "text_layer + ocr"
        has_text = True
    elif text_layer.strip():
        source = "text_layer"
        has_text = True
    elif ocr_text.strip():
        source = "ocr"
        has_text = True
    else:
        source = "none"
        has_text = False
    
    return full_text, source, has_text


# ---------- UI ----------
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ---------- PROCESS PDF ----------
@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    # Checking the file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Please download the file in PDF format.")
    
    try:
        pdf_bytes = await file.read()
        
        if len(pdf_bytes) == 0:
            return {"message": "Uploaded an empty file", "text": ""}
        
        # We get the whole text (text layer + OCR)
        full_text, source, has_text = extract_all_text(pdf_bytes)
        
        if has_text:
            return {
                "text": full_text,
                "source": source,
                "message": f"✅ The text was successfully extracted (source: {source})"
            }
        else:
            return {
                "message": "❌ No recognized text was found in the file. The file may be corrupted or contain no text.",
                "text": ""
            }
    
    except Exception as e:
        logger.error(f"File processing error: {e}")
        return {
            "message": f"❌ Error during processing: {str(e)}",
            "text": ""
        }


# ---------- HEALTH CHECK ----------
@app.get("/health")
async def health():
    return {"status": "ok", "service": "pdf2text"}
