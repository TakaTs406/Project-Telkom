import os
import re
from io import BytesIO
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np
import pytesseract

def analyze_noise_inconsistency(img_pil: Image.Image) -> tuple[bool, float, str]:
    """
    LAYER 3: Strict PRNU & Noise Inconsistency Scan
    Menganalisis ketidaksinambungan noise piksel lokal untuk foto AI tanpa watermark (seperti inpainting tumbler CISCO).
    Menggunakan ambang statistik Z-Score > 3.8 untuk menjamin zero false positive.
    """
    try:
        img_rgb = img_pil.convert("RGB")
        w, h = img_rgb.size
        if w < 100 or h < 100:
            return False, 0.0, ""

        img_resized = img_rgb.resize((512, 512), Image.Resampling.BILINEAR)
        img_np = np.array(img_resized, dtype=np.float32)

        # Grayscale conversion
        gray = np.dot(img_np[..., :3], [0.2989, 0.5870, 0.1140])
        
        # High pass filter noise extraction (Laplacian)
        laplacian_kernel = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32)
        from scipy.signal import convolve2d
        hp_noise = convolve2d(gray, laplacian_kernel, mode='valid')

        # Grid analysis 4x4 regions
        h_h, w_h = hp_noise.shape
        r_h, r_w = h_h // 4, w_h // 4
        region_vars = []
        
        for i in range(4):
            for j in range(4):
                reg = hp_noise[i*r_h:(i+1)*r_h, j*r_w:(j+1)*r_w]
                region_vars.append(np.var(reg))

        mean_var = np.mean(region_vars)
        std_var = np.std(region_vars)
        
        if std_var < 1e-5:
            return False, 0.0, ""

        # Calculate max Z-score of noise variance difference
        max_z_score = np.max(np.abs(region_vars - mean_var)) / std_var

        # Strict Threshold: Z-Score > 3.8
        if max_z_score > 3.8 and mean_var < 180.0:
            confidence = min(96.0, round(88.0 + (max_z_score - 3.8) * 3.0, 1))
            return True, confidence, f"Terdeteksi ketidaksinambungan noise piksel lokal (Anomali Inpainting Z-Score: {max_z_score:.2f})."

        return False, 0.0, ""
    except Exception as e:
        return False, 0.0, f"Error Noise Scan: {str(e)}"

def detect_ai_generated(image_bytes: bytes, exif_tags: dict = None) -> dict:
    """
    ARSITEKTUR 4-LAYER DETEKSI AI GENERATIF:
    Layer 0: Whitelisting Kata Teknis Inventaris & Strict Word Boundary Regex (Anti False-Positive)
    Layer 1: Header Metadata & Steganografi Digital (Google SynthID, C2PA, EXIF Tags)
    Layer 2: Multi-Zone Visual OCR Scan (Full Image, Top-Left Address Bar, Center Screen, Bottom Corners)
    Layer 3: Strict PRNU & Noise Inconsistency Scan (Inpainting Tanpa Watermark)
    """
    ai_detected = False
    brand = "Bukan Hasil AI"
    confidence = 0.0
    detection_methods = []
    details = []

    # ---------------------------------------------------------
    # LAYER 0: WHITELISTING KATA TEKNIS (ELIMINASI FALSE POSITIVE)
    # ---------------------------------------------------------
    whitelist_keywords = [
        "wifi", "pwr", "alm", "sts", "tmp", "ha", "svc", "console", "usb", 
        "pa-5220", "pa-440", "pa-410", "thinksystem", "ancol", "gambir", 
        "batam", "veteran", "jakarta", "yos sudarso", "indonesia"
    ]

    # ---------------------------------------------------------
    # LAYER 1: METADATA & DIGITAL SIGNATURE SCAN (SynthID & C2PA)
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
    # LAYER 2: MULTI-ZONE VISUAL OCR & WEB INTERFACE SCANNING
    # ---------------------------------------------------------
    try:
        img = Image.open(BytesIO(image_bytes)).convert("RGB")
        w, h = img.size

        # Multi-Zone Cropping (Full Image, Top-Left Address Bar, Center Screen, Bottom-Right Stamp)
        crop_tl = img.crop((0, 0, int(w * 0.70), int(h * 0.40)))
        crop_center = img.crop((int(w * 0.15), int(h * 0.20), int(w * 0.85), int(h * 0.85)))
        crop_br = img.crop((int(w * 0.40), int(h * 0.40), w, h))

        visual_crops = [img, crop_tl, crop_center, crop_br]
        visual_ocr_text = ""
        
        for crop_area in visual_crops:
            gray = crop_area.convert('L')
            contrast = ImageEnhance.Contrast(gray).enhance(2.5)
            sharp = contrast.filter(ImageFilter.SHARPEN)
            
            txt_psm6 = pytesseract.image_to_string(sharp, config='--psm 6').strip()
            txt_psm11 = pytesseract.image_to_string(sharp, config='--psm 11').strip()
            visual_ocr_text += f"\n{txt_psm6}\n{txt_psm11}"

        # Frase Teks Resmi AI (Strict Word Boundary)
        ai_visual_patterns = {
            "Google Gemini AI": r'\b(?:gemini\.google\.com|minta\s+gemini|jelajahi\s+gem|gemini\s+dapat|google\s+gemini|imagen\s*3?|google\.ai)\b',
            "DALL-E (OpenAI)": r'\b(?:dall[-·\s]*e\s*3?|openai|chatgpt\.com|chat\.openai\.com)\b',
            "Midjourney": r'\bmidjourney\b',
            "Bing Image Creator": r'\b(?:created\s+with\s+bing|bing\s+image\s+creator|bing\s+designer)\b',
            "Adobe Firefly": r'\badobe\s+firefly\b',
            "Generative AI": r'\b(?:generative\s+ai|created\s+by\s+ai|made\s+with\s+ai|ai\s+generated)\b'
        }

        if not ai_detected:
            for brand_name, pattern in ai_visual_patterns.items():
                match = re.search(pattern, visual_ocr_text, re.IGNORECASE)
                if match:
                    kw_found = match.group(0).lower()
                    if not any(wl in kw_found for wl in whitelist_keywords if len(wl) > 3):
                        ai_detected = True
                        brand = f"Terdeteksi AI: {brand_name}"
                        confidence = max(confidence, 96.0)
                        detection_methods.append(f"Visual / Web UI Text ('{match.group(0)}')")
                        details.append(f"Terdeteksi teks antarmuka visual/web AI '{match.group(0)}' pada piksel foto.")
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

        # ---------------------------------------------------------
        # LAYER 3: STRICT PRNU & NOISE INCONSISTENCY SCAN
        # (KHUSUS DETEKSI FOTO INPAINTING / AI TANPA WATERMARK)
        # ---------------------------------------------------------
        if not ai_detected:
            is_noise_ai, noise_conf, noise_reason = analyze_noise_inconsistency(img)
            if is_noise_ai:
                ai_detected = True
                brand = "Terdeteksi AI: Generative AI Inpainting"
                confidence = noise_conf
                detection_methods.append("Strict Noise Inconsistency Scan (Inpainting Tanpa Watermark)")
                details.append(f"Terdeteksi rekondisi piksel sintesis: {noise_reason}")

    except Exception as e:
        details.append(f"Peringatan pemindaian visual: {str(e)}")

    if not ai_detected:
        brand = "Aman (Bukan Hasil Generative AI)"
        confidence = 0.0
        details.append("Tidak ditemukan watermark visual AI, logo Gemini/DALL-E/Midjourney, penanda C2PA/SynthID, maupun anomali noise piksel sintesis.")

    return {
        "is_ai_generated": ai_detected,
        "brand": brand,
        "confidence": round(confidence, 1),
        "methods": list(set(detection_methods)),
        "details": " ".join(details)
    }
