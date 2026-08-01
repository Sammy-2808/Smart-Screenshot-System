"""
ocr_engine.py
-------------
Handles all OCR (Optical Character Recognition) operations.
Uses pytesseract + OpenCV to extract text from screenshot images.
"""

import cv2
import pytesseract
from PIL import Image
import numpy as np
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


def preprocess_image(image_path: str) -> np.ndarray:
    """
    Preprocess the image to improve OCR accuracy.
    Steps: load → grayscale → denoise → threshold
    
    Args:
        image_path: Path to the image file (PNG or JPG)
    
    Returns:
        Preprocessed image as a NumPy array
    """
    # Load image using OpenCV
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Could not load image: {image_path}")

    # Step 1: Convert to grayscale (makes text stand out more clearly)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Step 2: Denoise using a Gaussian blur to smooth out noise
    denoised = cv2.GaussianBlur(gray, (3, 3), 0)

    # Step 3: Apply adaptive thresholding to create a clean black-and-white image
    # This helps with varied lighting conditions in screenshots
    threshold = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,  # Block size (neighbourhood area)
        2    # Constant subtracted from mean
    )

    return threshold


def extract_text(image_path: str) -> str:
    """
    Extract raw text from an image using pytesseract OCR.
    
    Args:
        image_path: Path to the screenshot image
    
    Returns:
        Extracted text as a string (may be messy — cleaning happens in utils.py)
    """
    try:
        # Preprocess the image first for better results
        processed = preprocess_image(image_path)

        # Convert NumPy array back to PIL Image (pytesseract prefers PIL)
        pil_image = Image.fromarray(processed)

        # Configure tesseract:
        # --oem 3  → Use LSTM neural net OCR Engine (most accurate)
        # --psm 6  → Assume a single uniform block of text
        custom_config = r'--oem 3 --psm 6'

        # Run OCR
        raw_text = pytesseract.image_to_string(pil_image, config=custom_config)

        return raw_text

    except Exception as e:
        print(f"[OCR Error] {e}")
        return ""


def extract_text_with_confidence(image_path: str) -> dict:
    """
    Extract text AND confidence scores for each word detected.
    Useful for debugging OCR quality.
    
    Args:
        image_path: Path to the screenshot image
    
    Returns:
        Dictionary with 'text' (full string) and 'details' (word-level data)
    """
    try:
        processed = preprocess_image(image_path)
        pil_image = Image.fromarray(processed)

        # Get detailed word-level data (text, confidence, bounding box)
        data = pytesseract.image_to_data(pil_image, output_type=pytesseract.Output.DICT)

        # Filter out empty detections and low-confidence words (< 40%)
        words = []
        for i, word in enumerate(data['text']):
            if word.strip() and int(data['conf'][i]) > 40:
                words.append({
                    'word': word,
                    'confidence': data['conf'][i]
                })

        full_text = ' '.join([w['word'] for w in words])

        return {
            'text': full_text,
            'word_details': words,
            'average_confidence': (
                sum(w['confidence'] for w in words) / len(words)
                if words else 0
            )
        }

    except Exception as e:
        print(f"[OCR Confidence Error] {e}")
        return {'text': '', 'word_details': [], 'average_confidence': 0}
