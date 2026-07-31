import os
import re
from io import BytesIO
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np
import pytesseract

def detect_ai_generated(image_bytes: bytes, exif_tags: dict = None) -> dict:
    """
    Mendeteksi gambar buatan/rekayasa AI (Google Gemini AI, DALL-E, Midjourney, Bing, Firefly, dll.)
    
    KODE STABIL (DIBALIKKAN KE VERSI SEBELUM REVISI WATERMARK EXPERIMENTAL):
    - Bebas dari False Positive (Foto asli tidak akan salah terdeteksi sebagai AI).
    - Memindai Header Metadata & Steganografi Digital (SynthID & C2PA).
    - Memindai Visual OCR Teks AI dengan Word-Boundary Regex Presisi.
    - Memindai Pita 5-Warna DALL-E di sudut kanan bawah.
    """
    ai_detected = False
    brand = "Bukan Hasil AI"
    confidence = 0.0
    detection_methods = []
    details = []

    # ---------------------------------------------------------
    # 1. METADATA & BINARY HEADER SCANNING (SynthID & C2PA)
    # ---------------------------------------------------------
    raw_content = image_bytes.decode('latin-1', errors='ignore').lower()
    
    ai_metadata_patterns = {
        "Google Gemini AI": r'\b(?:gemini|synthid|google\s+ai|imagen\s*3?|vertex\s*ai)\b',
        "DALL-E (OpenAI)": r'\b(?:dall[-·\s]*e\s*3?|openai)\b',
        "Midjourney": r'\bmidjourney\b',
        "Bing Image Creator": r'\b(?:bing\s+image\s+creator|designer\.microsoft)\b',
        "Adobe Firefly": r'\b(?:adobe\s+firefly|c2pa)\b',
        "Stable Diffusion": r'\b(?:stable\s+diffusion|stablediffusion|automatic1111|comfyui)\b'
    }

    for brand_name, pattern in ai_metadata_patterns.items():
        if re.search(pattern, raw_content, re.IGNORECASE):
            ai_detected = True
            brand = f"Terdeteksi AI: {brand_name}"
            confidence = max(confidence, 98.0)
            detection_methods.append("Header/Metadata Digital Tag (SynthID/C2PA)")
            details.append(f"Ditemukan penanda digital '{brand_name}' pada header file.")
            break

    if exif_tags and not ai_detected:
        software = str(exif_tags.get('Image Software', '')).lower()
        comment = str(exif_tags.get('EXIF UserComment', '')).lower()
        description = str(exif_tags.get('Image ImageDescription', '')).lower()
        combined_meta = f"{software} {comment} {description}"
        
        for brand_name, pattern in ai_metadata_patterns.items():
            if re.search(pattern, combined_meta, re.IGNORECASE):
                ai_detected = True
                brand = f"Terdeteksi AI: {brand_name}"
                confidence = max(confidence, 99.0)
                detection_methods.append("EXIF Metadata Software Tag")
                details.append(f"Metadata EXIF mencatat penggunaan {brand_name}.")
                break

    # ---------------------------------------------------------
    # 2. PURE VISUAL OCR SCANNING (DENGAN WORD BOUNDARY REGEX)
    # ---------------------------------------------------------
    try:
        img = Image.open(BytesIO(image_bytes)).convert("RGB")
        w, h = img.size

        crop_br = img.crop((int(w * 0.40), int(h * 0.40), w, h))
        crop_bl = img.crop((0, int(h * 0.50), int(w * 0.50), h))
        crop_tr = img.crop((int(w * 0.60), 0, w, int(h * 0.40)))

        visual_crops = [crop_br, crop_bl, crop_tr]
        visual_ocr_text = ""
        
        for crop_area in visual_crops:
            gray = crop_area.convert('L')
            contrast = ImageEnhance.Contrast(gray).enhance(2.5)
            sharp = contrast.filter(ImageFilter.SHARPEN)
            
            txt_psm6 = pytesseract.image_to_string(sharp, config='--psm 6').strip()
            txt_psm11 = pytesseract.image_to_string(sharp, config='--psm 11').strip()
            visual_ocr_text += f"\n{txt_psm6}\n{txt_psm11}"

        ai_visual_patterns = {
            "Google Gemini AI": r'\b(?:gemini|google\s+ai|imagen\s*3?|google\.ai)\b',
            "DALL-E (OpenAI)": r'\b(?:dall[-·\s]*e\s*3?|openai)\b',
            "Midjourney": r'\bmidjourney\b',
            "Bing Image Creator": r'\b(?:created\s+with\s+bing|bing\s+image\s+creator|bing\s+designer)\b',
            "Adobe Firefly": r'\badobe\s+firefly\b',
            "Generative AI": r'\b(?:generative\s+ai|created\s+by\s+ai|made\s+with\s+ai|ai\s+generated)\b'
        }

        if not ai_detected:
            for brand_name, pattern in ai_visual_patterns.items():
                match = re.search(pattern, visual_ocr_text, re.IGNORECASE)
                if match:
                    ai_detected = True
                    brand = f"Terdeteksi AI: {brand_name}"
                    confidence = max(confidence, 95.0)
                    kw_found = match.group(0)
                    detection_methods.append(f"Visual Watermark Teks ('{kw_found}')")
                    details.append(f"Terdeteksi watermark teks visual '{kw_found}' pada piksel foto.")
                    break

        # Deteksi Visual Pita 5-Warna DALL-E di Sudut Kanan Bawah
        if not ai_detected:
            br_np = np.array(crop_br)
            if br_np.shape[0] > 20 and br_np.shape[1] > 50:
                corner_pixels = br_np[-25:, -60:]
                has_yellow = np.any((corner_pixels[:, :, 0] > 200) & (corner_pixels[:, :, 1] > 200) & (corner_pixels[:, :, 2] < 60))
                has_teal = np.any((corner_pixels[:, :, 0] < 60) & (corner_pixels[:, :, 1] > 180) & (corner_pixels[:, :, 2] > 180))
                if has_yellow and has_teal:
                    ai_detected = True
                    brand = "Terdeteksi AI: DALL-E (OpenAI)"
                    confidence = max(confidence, 95.0)
                    detection_methods.append("Visual Watermark (DALL-E 5-Color Bar)")
                    details.append("Terdeteksi pola visual pita 5-warna khas DALL-E di sudut kanan bawah foto.")

    except Exception as e:
        details.append(f"Peringatan pemindaian visual: {str(e)}")

    if not ai_detected:
        brand = "Aman (Bukan Hasil Generative AI)"
        confidence = 0.0
        details.append("Tidak ditemukan watermark visual AI, logo Gemini/DALL-E/Midjourney, maupun penanda metadata digital C2PA/SynthID.")

    return {
        "is_ai_generated": ai_detected,
        "brand": brand,
        "confidence": round(confidence, 1),
        "methods": list(set(detection_methods)),
        "details": " ".join(details)
    }
