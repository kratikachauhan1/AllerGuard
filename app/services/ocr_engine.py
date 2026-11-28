"""
OCR processing engine with image preprocessing and Tesseract integration.
Gracefully handles missing binaries, malformed images, and low-confidence scans.
"""

import os
import shutil
import logging
from pathlib import Path
from PIL import Image, ImageOps, ImageFilter
from flask import current_app

logger = logging.getLogger(__name__)

# Try importing cv2 and pytesseract safely (catching OSError for missing shared libraries on serverless)
try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except (ImportError, OSError, Exception):
    CV2_AVAILABLE = False

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except (ImportError, OSError, Exception):
    PYTESSERACT_AVAILABLE = False


class OCREngine:
    """
    Robust OCR extraction service for product labels.
    """

    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
    MAX_IMAGE_DIMENSION = 4000 # px

    @classmethod
    def get_tesseract_path(cls) -> str | None:
        """
        Locates the tesseract executable via explicit app config,
        environment variables, PATH, or standard installation paths.
        """
        # 1. Configured via Flask current_app
        if current_app:
            cfg_path = current_app.config.get('TESSERACT_CMD')
            if cfg_path and os.path.isfile(cfg_path):
                return cfg_path

        # 2. Environment variable
        env_path = os.environ.get('TESSERACT_CMD')
        if env_path and os.path.isfile(env_path):
            return env_path

        # 3. Check system PATH
        path_binary = shutil.which('tesseract')
        if path_binary:
            return path_binary

        # 4. Standard Windows locations
        windows_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
            os.path.expanduser(r'~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe')
        ]
        for p in windows_paths:
            if os.path.isfile(p):
                return p

        # 5. Standard Linux locations
        linux_paths = ['/usr/bin/tesseract', '/usr/local/bin/tesseract']
        for p in linux_paths:
            if os.path.isfile(p):
                return p

        return None

    @classmethod
    def is_ocr_available(cls) -> bool:
        """Checks if both pytesseract library and tesseract binary are reachable."""
        if not PYTESSERACT_AVAILABLE:
            return False
        return cls.get_tesseract_path() is not None

    @classmethod
    def validate_image(cls, file_path: str) -> tuple[bool, str]:
        """
        Verifies that the uploaded file exists, has a permitted extension,
        and is a valid, uncorrupted image.
        """
        p = Path(file_path)
        if not p.is_file():
            return False, "File does not exist."

        ext = p.suffix.lower().lstrip('.')
        if ext not in cls.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file type (.{ext}). Allowed formats: {', '.join(cls.ALLOWED_EXTENSIONS)}"

        try:
            with Image.open(file_path) as img:
                img.verify()
            # Re-open to inspect dimensions (verify() leaves image unusable)
            with Image.open(file_path) as img:
                width, height = img.size
                if width > cls.MAX_IMAGE_DIMENSION or height > cls.MAX_IMAGE_DIMENSION:
                    return False, f"Image dimensions ({width}x{height}) exceed maximum allowed {cls.MAX_IMAGE_DIMENSION}px."
            return True, "Valid image."
        except Exception as e:
            return False, f"Corrupted or invalid image file: {str(e)}"

    @classmethod
    def preprocess_image(cls, file_path: str) -> Image.Image:
        """
        Optimizes label image for character recognition using OpenCV or Pillow:
        Grayscale conversion, contrast stretching, and noise reduction.
        """
        if CV2_AVAILABLE:
            try:
                # Read image with OpenCV
                img = cv2.imread(file_path)
                if img is not None:
                    # Convert to grayscale
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    # Denoise
                    denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
                    # Adaptive thresholding (Otsu)
                    _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                    return Image.fromarray(thresh)
            except Exception as e:
                logger.warning(f"OpenCV preprocessing fallback to Pillow: {e}")

        # Fallback Pillow preprocessing
        with Image.open(file_path) as img:
            gray = ImageOps.grayscale(img)
            # Enhance contrast
            autocontrast = ImageOps.autocontrast(gray, cutoff=2)
            # Mild sharpening
            sharpened = autocontrast.filter(ImageFilter.SHARPEN)
            return sharpened

    @classmethod
    def extract_text(cls, file_path: str) -> dict:
        """
        Executes OCR extraction on an image file.
        Returns a structured dictionary:
        {
            'success': bool,
            'text': str,
            'confidence': float | None,
            'requires_manual_review': bool,
            'message': str
        }
        """
        # Validate image
        is_valid, validation_msg = cls.validate_image(file_path)
        if not is_valid:
            return {
                'success': False,
                'text': '',
                'confidence': 0.0,
                'requires_manual_review': True,
                'message': validation_msg
            }

        # Check OCR availability
        tesseract_binary = cls.get_tesseract_path()
        if not PYTESSERACT_AVAILABLE or not tesseract_binary:
            return {
                'success': False,
                'text': '',
                'confidence': 0.0,
                'requires_manual_review': True,
                'message': (
                    "Tesseract OCR is not detected on this server. "
                    "You can manually type or paste the ingredient text directly into the screening field."
                )
            }

        try:
            # Set pytesseract executable path
            pytesseract.pytesseract.tesseract_cmd = tesseract_binary

            # Preprocess image
            processed_img = cls.preprocess_image(file_path)

            # OCR configuration for ingredient labels
            custom_oem_psm_config = r'--oem 3 --psm 6'

            # Run extraction with data for confidence calculation
            data = pytesseract.image_to_data(
                processed_img,
                config=custom_oem_psm_config,
                output_type=pytesseract.Output.DICT
            )

            # Calculate average confidence for recognized words
            confidences = [int(conf) for conf in data['conf'] if str(conf).isdigit() and int(conf) > 0]
            avg_confidence = round(sum(confidences) / len(confidences), 1) if confidences else 0.0

            # Extract full text
            extracted_text = pytesseract.image_to_string(processed_img, config=custom_oem_psm_config).strip()

            if not extracted_text:
                return {
                    'success': False,
                    'text': '',
                    'confidence': 0.0,
                    'requires_manual_review': True,
                    'message': "No readable text was detected on the label. Please check the lighting, angle, or paste the text manually."
                }

            # Low confidence warning (<60%)
            low_conf = avg_confidence < 60.0
            msg = "Text extracted successfully."
            if low_conf:
                msg = f"Low OCR clarity detected ({avg_confidence}% confidence). Please review and correct the extracted text before screening."

            return {
                'success': True,
                'text': extracted_text,
                'confidence': avg_confidence,
                'requires_manual_review': low_conf,
                'message': msg
            }

        except Exception as e:
            logger.error(f"OCR execution error: {e}")
            return {
                'success': False,
                'text': '',
                'confidence': 0.0,
                'requires_manual_review': True,
                'message': f"OCR processing encountered an unexpected issue: {str(e)}. Please enter the text manually."
            }
