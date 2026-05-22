import io
from PIL import Image, ImageFilter, ImageEnhance
import pytesseract
from pdf2image import convert_from_bytes

def process_ocr(file_data, original_filename):
    """
    Extrait le texte d'une image ou d'un PDF.
    Retourne le texte extrait.
    """
    try:
        # Vérifier si c'est un PDF
        if original_filename.lower().endswith('.pdf'):
            # Convertir chaque page en image
            images = convert_from_bytes(file_data, dpi=200)
            full_text = []
            for img in images:
                # Prétraitement
                img = img.convert('L')
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(2.0)
                img = img.filter(ImageFilter.SHARPEN)
                text = pytesseract.image_to_string(img, lang='fra+eng')
                full_text.append(text)
            return "\n".join(full_text)
        else:
            # Sinon, ouvrir comme image
            image = Image.open(io.BytesIO(file_data))
            image = image.convert('L')
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(2.0)
            image = image.filter(ImageFilter.SHARPEN)
            text = pytesseract.image_to_string(image, lang='fra+eng')
            return text
    except Exception as e:
        return f"Erreur OCR : {str(e)}"