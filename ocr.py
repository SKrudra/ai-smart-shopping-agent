# ocr.py
from PIL import Image
import cv2
import pytesseract

def extract_text(image_path):
    """
    Read an image (jpg/png), apply a simple threshold and run Tesseract OCR.
    Returns the raw OCR string.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot read image {image_path}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
    text = pytesseract.image_to_string(thresh).strip()
    return text