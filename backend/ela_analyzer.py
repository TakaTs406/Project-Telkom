import os
from io import BytesIO
from PIL import Image, ImageChops, ImageEnhance
import numpy as np
import cv2
import base64

def analyze_ela_calibrated(image_bytes: bytes, quality: int = 90) -> dict:
    """
    MODUL ELA TERKALIBRASI (EDGE-NORMALIZED ELA ENGINE):
    1. Re-save citra JPEG pada kualitas 90%.
    2. Hitung selisih piksel absolut (Absolute Difference).
    3. Normalisasi Garis Tepi (Canny Edge Masking) untuk mengabaikan kecerahan pada garis tepi alami (Anti False-Positive).
    4. Deteksi Kontur Anomali Local Patch (Bounding Box [x, y, w, h]).
    5. Hasilkan Heatmap Base64 (Biru = Asli, Merah = Editan) + Penjelasan Lokasi Bahasa Indonesia.
    """
    try:
        orig_img = Image.open(BytesIO(image_bytes)).convert("RGB")
        w, h = orig_img.size

        # 1. Re-save JPEG ke BytesIO
        resaved_buffer = BytesIO()
        orig_img.save(resaved_buffer, 'JPEG', quality=quality)
        resaved_buffer.seek(0)
        resaved_img = Image.open(resaved_buffer).convert("RGB")

        # 2. Hitung Selisih Absolut & Amplifikasi 15x
        diff_img = ImageChops.difference(orig_img, resaved_img)
        extrema = diff_img.getextrema()
        max_diff = max([ex[1] for ex in extrema])
        if max_diff == 0:
            max_diff = 1

        scale = 255.0 / max_diff
        enhanced_diff = ImageEnhance.Brightness(diff_img).enhance(scale)
        
        diff_np = np.array(enhanced_diff)
        diff_gray = cv2.cvtColor(diff_np, cv2.COLOR_RGB2GRAY)

        # 3. Edge-Masking Normalization (Canny Edge Masking)
        orig_np = np.array(orig_img)
        orig_gray = cv2.cvtColor(orig_np, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(orig_gray, 50, 150)
        
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        dilated_edges = cv2.dilate(edges, kernel, iterations=1)
        
        # Mask out natural edges from ELA difference
        normalized_ela = cv2.bitwise_and(diff_gray, cv2.bitwise_not(dilated_edges))

        # 4. Deteksi Patch Anomali & Bounding Box
        _, anomaly_thresh = cv2.threshold(normalized_ela, 140, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(anomaly_thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        bounding_boxes = []
        is_manipulated = False
        anomaly_score = 0.0

        # Heatmap JET OpenCV
        heatmap = cv2.applyColorMap(normalized_ela, cv2.COLORMAP_JET)
        heatmap_blend = cv2.addWeighted(orig_np, 0.6, heatmap, 0.4, 0)

        for cnt in contours:
            area = cv2.contourArea(cnt)
            # Filter hanya patch anomali signifikan (> 0.5% area foto)
            if area > (w * h * 0.005):
                x, y, bw, bh = cv2.boundingRect(cnt)
                bounding_boxes.append({"x": int(x), "y": int(y), "w": int(bw), "h": int(bh)})
                
                # Gambar Kotak Merah Peringatan di atas Heatmap Blend
                cv2.rectangle(heatmap_blend, (x, y), (x + bw, y + bh), (255, 0, 0), 3)
                cv2.putText(heatmap_blend, "ANOMALI ELA", (x, max(20, y - 8)), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
                is_manipulated = True

        # Convert Heatmap ke Base64 Data URL
        _, heatmap_encoded = cv2.imencode('.jpg', cv2.cvtColor(heatmap_blend, cv2.COLOR_RGB2BGR))
        heatmap_b64 = "data:image/jpeg;base64," + base64.b64encode(heatmap_encoded).decode('utf-8')

        # 5. Penjelasan Laporan Bahasa Indonesia
        if is_manipulated:
            anomaly_score = min(95.0, round(50.0 + len(bounding_boxes) * 15.0, 1))
            box_desc = [f"X: {b['x']}, Y: {b['y']} ({b['w']}x{b['h']}px)" for b in bounding_boxes[:3]]
            summary = (
                f"⚠️ Terdeteksi {len(bounding_boxes)} wilayah anomali piksel ELA! "
                f"Terdapat ketidakseragaman kompresi JPEG signifikan pada area koordinat: {'; '.join(box_desc)}. "
                "Wilayah ini terindikasi hasil editan manual Copy-Paste atau penempelan objek Photoshop."
            )
        else:
            anomaly_score = 0.0
            summary = (
                "🟢 Integritas Piksel Valid: Distribusi kompresi ELA seragam dan terkalibrasi merata di seluruh permukaan foto. "
                "Tidak ditemukan anomali editan manual Copy-Paste."
            )

        return {
            "is_manipulated": is_manipulated,
            "anomaly_score": anomaly_score,
            "bounding_boxes": bounding_boxes,
            "heatmap_b64": heatmap_b64,
            "summary": summary
        }
    except Exception as e:
        return {
            "is_manipulated": False,
            "anomaly_score": 0.0,
            "bounding_boxes": [],
            "heatmap_b64": None,
            "summary": f"Error Analisis ELA: {str(e)}"
        }
