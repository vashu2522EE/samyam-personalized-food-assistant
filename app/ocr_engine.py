# filename: app/ocr_engine.py
import pytesseract
from PIL import Image
from pdf2image import convert_from_bytes
import io

# Optional: set tesseract cmd path if needed (uncomment and set correctly)
# pytesseract.pytesseract.tesseract_cmd = "/usr/bin/tesseract"

def _ocr_image(img: Image.Image) -> str:
    # Tesseract config: assume English; whitelist common lab characters
    config = "--psm 6 -l eng"
    try:
        return pytesseract.image_to_string(img, config=config)
    except Exception as e:
        print(f"OCR image error: {e}")
        return ""

async def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    text = ""
    try:
        if filename.lower().endswith(".pdf"):
            # Higher DPI helps with lab reports
            images = convert_from_bytes(file_bytes, dpi=300)
            for img in images:
                text_chunk = _ocr_image(img)
                if text_chunk:
                    text += text_chunk + "\n"
        else:
            # Assume image input
            img = Image.open(io.BytesIO(file_bytes))
            text = _ocr_image(img)
    except Exception as e:
        print(f"OCR Error: {e}")
        return ""

    # Normalize line endings
    return text.strip()
