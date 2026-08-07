from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
import exifread
from io import BytesIO
from PIL import Image, ImageEnhance, ImageFilter
import os
import re
import pytesseract
from ultralytics import YOLO

# Import Modul Forensik
from ai_logo_detector import detect_ai_generated
from ela_analyzer import analyze_ela_calibrated

app = FastAPI(title="Sistem Forensik Foto API (ELA Calibrated & AI Detector)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

default_tesseract_win = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
tesseract_cmd = os.getenv("TESSERACT_PATH", default_tesseract_win)
if os.path.exists(tesseract_cmd):
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

YOLO_MODEL_CACHE = {}

def get_yolo_model(model_name: str = "yolov8n"):
    if model_name not in YOLO_MODEL_CACHE:
        model_path = f"{model_name}.pt"
        if not os.path.exists(model_path):
            model_path = "yolov8n.pt"
        try:
            YOLO_MODEL_CACHE[model_name] = YOLO(model_path)
        except Exception:
            YOLO_MODEL_CACHE[model_name] = YOLO("yolov8n.pt")
    return YOLO_MODEL_CACHE[model_name]

def _convert_to_degrees(value):
    d = float(value.values[0].num) / float(value.values[0].den)
    m = float(value.values[1].num) / float(value.values[1].den)
    s = float(value.values[2].num) / float(value.values[2].den)
    return d + (m / 60.0) + (s / 3600.0)

# =========================================================
# ENHANCED REGION-BASED OCR ENGINE
# =========================================================
def extract_geotag_watermark_ocr(img):
    w, h = img.size
    ocr_texts = []
    
    t_full = pytesseract.image_to_string(img).strip()
    if t_full:
        ocr_texts.append(t_full)
        
    crop_br = img.crop((int(w * 0.40), int(h * 0.50), w, h))
    
    t_br1 = pytesseract.image_to_string(crop_br).strip()
    if t_br1:
        ocr_texts.append(t_br1)
        
    w_br, h_br = crop_br.size
    resized_br = crop_br.resize((w_br * 2, h_br * 2), Image.Resampling.LANCZOS)
    gray_br = resized_br.convert('L')
    contrast_br = ImageEnhance.Contrast(gray_br).enhance(3.0)
    sharp_br = contrast_br.filter(ImageFilter.SHARPEN)
    
    t_br2 = pytesseract.image_to_string(sharp_br, config='--psm 6').strip()
    if t_br2:
        ocr_texts.append(t_br2)
        
    t_br3 = pytesseract.image_to_string(sharp_br, config='--psm 11').strip()
    if t_br3:
        ocr_texts.append(t_br3)

    return "\n".join(ocr_texts)

def extract_sn_sticker_ocr(img):
    w, h = img.size
    ocr_texts = []
    
    gray = img.convert('L')
    enhanced = ImageEnhance.Contrast(gray).enhance(2.5)
    t_full = pytesseract.image_to_string(enhanced, config='--psm 6').strip()
    if t_full:
        ocr_texts.append(t_full)
        
    crop_top = img.crop((0, 0, w, int(h * 0.75)))
    w_t, h_t = crop_top.size
    resized_t = crop_top.resize((w_t * 2, h_t * 2), Image.Resampling.LANCZOS)
    gray_t = resized_t.convert('L')
    contrast_t = ImageEnhance.Contrast(gray_t).enhance(3.0)
    
    t_top1 = pytesseract.image_to_string(contrast_t, config='--psm 6').strip()
    if t_top1:
        ocr_texts.append(t_top1)
        
    t_top2 = pytesseract.image_to_string(contrast_t, config='--psm 11').strip()
    if t_top2:
        ocr_texts.append(t_top2)

    return "\n".join(ocr_texts)

# =========================================================
# VARIABEL 1: EKSTRAKSI METADATA & PERBANDINGAN GEOTAGGING
# =========================================================
def extract_metadata_and_geotag(image_bytes):
    tags = exifread.process_file(BytesIO(image_bytes))
    metadata = {
        "datetime_original": None,
        "software": None,
        "device_make": None,
        "device_model": None,
        "gps_latitude": None,
        "gps_longitude": None,
        "is_manipulated_software": False,
        "raw_tags": tags
    }

    if 'EXIF DateTimeOriginal' in tags:
        metadata["datetime_original"] = str(tags['EXIF DateTimeOriginal'])

    if 'Image Make' in tags:
        metadata["device_make"] = str(tags['Image Make'])
    if 'Image Model' in tags:
        metadata["device_model"] = str(tags['Image Model'])

    if 'Image Software' in tags:
        software_name = str(tags['Image Software'])
        metadata["software"] = software_name
        suspect_software = ["photoshop", "gimp", "lightroom", "snapseed", "vsco", "canva", "picsart"]
        if any(suspect in software_name.lower() for suspect in suspect_software):
            metadata["is_manipulated_software"] = True

    if 'GPS GPSLatitude' in tags and 'GPS GPSLatitudeRef' in tags:
        try:
            lat = _convert_to_degrees(tags['GPS GPSLatitude'])
            if str(tags['GPS GPSLatitudeRef']) != 'N':
                lat = -lat
            metadata["gps_latitude"] = lat
        except Exception:
            pass

    if 'GPS GPSLongitude' in tags and 'GPS GPSLongitudeRef' in tags:
        try:
            lon = _convert_to_degrees(tags['GPS GPSLongitude'])
            if str(tags['GPS GPSLongitudeRef']) != 'E':
                lon = -lon
            metadata["gps_longitude"] = lon
        except Exception:
            pass

    return metadata

def compare_exif_vs_geotag(metadata, image_bytes):
    try:
        img = Image.open(BytesIO(image_bytes))
        extracted_text = extract_geotag_watermark_ocr(img)
        
        exif_lat = metadata.get("gps_latitude")
        exif_lon = metadata.get("gps_longitude")
        exif_dt = metadata.get("datetime_original")
        
        has_exif_gps = (exif_lat is not None and exif_lon is not None)
        has_exif_dt = (exif_dt is not None and exif_dt != "")
        
        exif_gps_str = f"{exif_lat:.6f}, {exif_lon:.6f}" if has_exif_gps else "Tidak Ada Data EXIF GPS"
        exif_dt_str = exif_dt if has_exif_dt else "Tidak Ada Data EXIF Waktu"
        
        geotag_gps_str = "Stempel Teks Tidak Terdeteksi"
        geotag_dt_str = "Stempel Waktu Tidak Terdeteksi"
        has_geotag_gps = False
        has_geotag_dt = False

        if extracted_text:
            lat_lon_match = re.search(r'(\d{1,3}\.\d{4,9}\s*[NS])\s*(\d{1,3}\.\d{4,9}\s*[EW])', extracted_text, re.IGNORECASE)
            if lat_lon_match:
                geotag_gps_str = f"{lat_lon_match.group(1)} {lat_lon_match.group(2)}"
                has_geotag_gps = True
            else:
                lat_lon_std = re.search(r'Lat\s*(-?\d+\.\d+).*Long\s*(-?\d+\.\d+)', extracted_text, re.IGNORECASE)
                if lat_lon_std:
                    geotag_gps_str = f"{lat_lon_std.group(1)}, {lat_lon_std.group(2)}"
                    has_geotag_gps = True

            location_keywords = ["gambir", "jakarta", "veteran", "batam", "batu ampar", "sungai jodoh", "yos sudarso", "kepulauan riau", "jalan", "jl."]
            found_locs = [kw.capitalize() for kw in location_keywords if kw in extracted_text.lower()]
            if found_locs and not has_geotag_gps:
                geotag_gps_str = f"Teks Alamat ({', '.join(set(found_locs[:3]))})"
                has_geotag_gps = True

            dt_match_regex = re.search(r'\b(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}\s+\d{2}[:.]\d{2}(?:[:.]\d{2})?|\d{2}[/-]\d{2}[/-]\d{4})\b', extracted_text)
            if dt_match_regex:
                geotag_dt_str = dt_match_regex.group(0)
                has_geotag_dt = True

        gps_content_match = False
        if has_exif_gps and has_geotag_gps:
            lat_sub = f"{exif_lat:.3f}"
            lon_sub = f"{exif_lon:.3f}"
            if lat_sub in extracted_text or lon_sub in extracted_text or any(kw in extracted_text.lower() for kw in ["gambir", "jakarta", "batam"]):
                gps_content_match = True

        if has_exif_gps and has_geotag_gps and gps_content_match:
            gps_match = True
            comparison_status_badge = "Selaras (Geotag Valid)"
            comparison_summary = "🟢 Selaras: Data koordinat & tanggal EXIF cocok dengan stempel geotag visual."
        else:
            gps_match = False
            comparison_status_badge = None
            if has_geotag_gps:
                comparison_summary = "ℹ️ Stempel Geotag Visual berhasil diekstraksi dari piksel foto."
            else:
                comparison_summary = "ℹ️ Informasi metadata EXIF dan stempel geotag foto ditampilkan di bawah."

        return {
            "exif_gps": exif_gps_str,
            "geotag_gps": geotag_gps_str,
            "gps_match": gps_match,
            "comparison_status_badge": comparison_status_badge,
            
            "exif_datetime": exif_dt_str,
            "geotag_datetime": geotag_dt_str,
            "datetime_match": (has_exif_dt and has_geotag_dt),
            
            "device_info": f"{metadata.get('device_make') or ''} {metadata.get('device_model') or 'Perangkat Umum'}".strip(),
            "software_info": metadata.get("software") or "Original Camera Firmware",
            "is_software_suspect": metadata.get("is_manipulated_software", False),
            
            "comparison_summary": comparison_summary,
            "raw_ocr_geotag": extracted_text.replace('\n', ' | ') if extracted_text else "Tidak ada stempel teks"
        }
    except Exception as e:
        return {
            "exif_gps": "Error", "geotag_gps": "Error", "gps_match": False,
            "comparison_status_badge": None,
            "exif_datetime": "Error", "geotag_datetime": "Error", "datetime_match": False,
            "device_info": "Unknown", "software_info": "Unknown", "is_software_suspect": False,
            "comparison_summary": f"Error Analisis Perbandingan: {str(e)}",
            "raw_ocr_geotag": None
        }

# =========================================================
# VARIABEL 2: DETEKSI LOGO & WATERMARK AI
# =========================================================
def analyze_ai_watermarks(image_bytes, exif_tags):
    return detect_ai_generated(image_bytes, exif_tags)

# =========================================================
# VARIABEL 3: EKSTRAKSI NOMOR SERI (SERIAL NUMBER / SN & MODEL MT)
# =========================================================
def extract_serial_numbers(image_bytes):
    try:
        img = Image.open(BytesIO(image_bytes))
        ocr_raw = extract_sn_sticker_ocr(img)
        
        serial_results = []
        found_set = set()
        
        sn_patterns = [
            r'S/N\s*[:.]?\s*([0-9A-Z]{8,20})',
            r'(?:SN|S/N|SERIAL\s*NO|SERIAL\s*NUMBER|SERIAL)\s*[:.]?\s*([0-9A-Z]{6,20})',
            r'\b(02120\d{7})\b',
            r'\bJ90[A-Z0-9]{5,10}\b',
            r'\b(FWMAH[A-Z0-9]+)\b'
        ]
        
        mt_patterns = [
            r'\b(PA-\d{3,4})\b',
            r'(?:MODEL|MT|MT-M)\s*[:.]?\s*([A-Z0-9\-]{4,15})',
            r'\b7D76[A-Z0-9\-]*\b'
        ]

        for pat in sn_patterns:
            matches = re.findall(pat, ocr_raw, re.IGNORECASE)
            for m in matches:
                val = m.strip() if isinstance(m, str) else m[0].strip()
                if len(val) >= 6:
                    found_set.add(('Serial Number (SN)', val))

        for pat in mt_patterns:
            matches = re.findall(pat, ocr_raw, re.IGNORECASE)
            for m in matches:
                val = m.strip() if isinstance(m, str) else m[0].strip()
                found_set.add(('Model / Device Type', val))

        for label, val in found_set:
            serial_results.append({"type": label, "value": val})

        return {
            "has_serial_number": len(serial_results) > 0,
            "detected_serials": serial_results,
            "raw_ocr_text": ocr_raw[:400] if ocr_raw else "Tidak terdeteksi teks stiker"
        }
    except Exception as e:
        return {"has_serial_number": False, "detected_serials": [], "raw_ocr_text": f"Error OCR SN: {str(e)}"}

def analyze_objects_yolo(image_bytes, model_name="yolov8n"):
    try:
        model_instance = get_yolo_model(model_name)
        img = Image.open(BytesIO(image_bytes))
        results = model_instance(img, verbose=False)
        detected = []
        for box in results[0].boxes:
            class_id = int(box.cls[0])
            name = model_instance.names[class_id]
            conf = float(box.conf[0])
            detected.append({"object": name, "confidence": round(conf * 100, 2)})
        return detected
    except Exception:
        return []

# =========================================================
# MAIN ENDPOINT ANALISIS BUKTI PROYEK
# =========================================================
@app.post("/api/analyze-evidence")
async def analyze_evidence(
    file: UploadFile = File(...), 
    model: str = Form("yolov8n")
):
    image_bytes = await file.read()
    
    metadata = await run_in_threadpool(extract_metadata_and_geotag, image_bytes)
    ai_analysis = await run_in_threadpool(analyze_ai_watermarks, image_bytes, metadata["raw_tags"])
    sn_analysis = await run_in_threadpool(extract_serial_numbers, image_bytes)
    exif_vs_geotag = await run_in_threadpool(compare_exif_vs_geotag, metadata, image_bytes)
    ela_analysis = await run_in_threadpool(analyze_ela_calibrated, image_bytes)
    detected_objects = await run_in_threadpool(analyze_objects_yolo, image_bytes, model)
    
    del metadata["raw_tags"]

    # ---------------------------------------------------------
    # KALKULASI SKOR KEASLIAN (DENGAN ELA TERKALIBRASI)
    # ---------------------------------------------------------
    score = 100
    risk_factors = []

    if ai_analysis["is_ai_generated"]:
        score = 10
        risk_factors.append(f"CRITICAL: Terdeteksi Gambar Rekayasa AI ({ai_analysis['brand']}) - Skor Ditetapkan ke 10%")
    else:
        if metadata["is_manipulated_software"]:
            score -= 20
            risk_factors.append(f"Terdeteksi Software Editing ({metadata['software']})")

        if metadata["gps_latitude"] and not exif_vs_geotag["gps_match"]:
            score -= 15
            risk_factors.append("Teks stempel lokasi pada foto tidak cocok dengan koordinat EXIF GPS tersembunyi")

        if not metadata["datetime_original"]:
            score -= 10
            risk_factors.append("Data EXIF DateTimeOriginal tidak ditemukan")

        if ela_analysis["is_manipulated"]:
            score -= 25
            risk_factors.append(ela_analysis["summary"])

    score = max(0, min(100, score))

    if score >= 80:
        overall_status = "VALID (Risiko Manipulasi Rendah)"
        status_color = "#27ae60"
    elif score >= 50:
        overall_status = "PERINGATAN (Risiko Manipulasi Sedang)"
        status_color = "#f39c12"
    else:
        overall_status = "TERINDIKASI REKAYASA / AI (Risiko Tinggi)"
        status_color = "#c0392b"

    return {
        "filename": file.filename,
        "overall_status": overall_status,
        "authenticity_score": score,
        "status_color": status_color,
        "risk_factors": risk_factors,
        
        "var1_geotagging": {
            "metadata": metadata,
            "comparison": exif_vs_geotag
        },
        "var2_ai_logo_detection": ai_analysis,
        "var3_serial_number": sn_analysis,
        "var4_ela_analysis": ela_analysis,
        "detected_objects": detected_objects
    }