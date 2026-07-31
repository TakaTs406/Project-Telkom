import os
import shutil
import random
from PIL import Image

# Path konfigurasi
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, "input_images")
TRAIN_IMG_DIR = os.path.join(BASE_DIR, "images", "train")
VAL_IMG_DIR = os.path.join(BASE_DIR, "images", "val")
TRAIN_LBL_DIR = os.path.join(BASE_DIR, "labels", "train")
VAL_LBL_DIR = os.path.join(BASE_DIR, "labels", "val")
YAML_PATH = os.path.join(BASE_DIR, "dataset.yaml")

# Kelas Objek Bukti Proyek
CLASSES = [
    "server_thinksystem", # 0
    "laptop",             # 1
    "tumbler"             # 2
]

def setup_directories():
    """Membuat struktur folder YOLO Object Detection"""
    dirs = [INPUT_DIR, TRAIN_IMG_DIR, VAL_IMG_DIR, TRAIN_LBL_DIR, VAL_LBL_DIR]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
    print("[OK] Struktur folder dataset berhasil dibuat:")
    print(f"   [FOLDER] Drop Gambar Baru ke: {INPUT_DIR}")
    print(f"   [FOLDER] Train Images: {TRAIN_IMG_DIR}")
    print(f"   [FOLDER] Val Images:   {VAL_IMG_DIR}")

def create_yaml():
    """Membuat file konfigurasi dataset.yaml untuk YOLOv8"""
    yaml_content = f"""path: {BASE_DIR.replace('\\', '/')}
train: images/train
val: images/val

names:
"""
    for idx, name in enumerate(CLASSES):
        yaml_content += f"  {idx}: {name}\n"

    with open(YAML_PATH, "w") as f:
        f.write(yaml_content)
    print(f"[OK] Config dataset dibuat di: {YAML_PATH}")

def process_and_split(split_ratio=0.8):
    """Memproses gambar dari input_images, membagi train/val, dan membuat anotasi dummy/default"""
    image_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.webp')
    files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith(image_extensions)]
    
    if not files:
        print(f"[INFO] Belum ada gambar di {INPUT_DIR}. Silakan masukkan foto-foto bukti ke folder tersebut!")
        return

    random.shuffle(files)
    split_idx = int(len(files) * split_ratio)
    train_files = files[:split_idx]
    val_files = files[split_idx:]

    print(f"\n[PROCESS] Memproses {len(files)} gambar (Train: {len(train_files)}, Val: {len(val_files)})...")

    def copy_and_annotate(file_list, img_target_dir, lbl_target_dir):
        for fname in file_list:
            src_img_path = os.path.join(INPUT_DIR, fname)
            dst_img_path = os.path.join(img_target_dir, fname)
            
            # Copy gambar
            shutil.copy(src_img_path, dst_img_path)
            
            # Buat file label .txt (YOLO Bounding Box Format: class_id x_center y_center width height)
            lbl_name = os.path.splitext(fname)[0] + ".txt"
            dst_lbl_path = os.path.join(lbl_target_dir, lbl_name)
            
            # Tentukan class_id berdasarkan nama file
            class_id = 0
            if "laptop" in fname.lower():
                class_id = 1
            elif "tumbler" in fname.lower() or "botol" in fname.lower():
                class_id = 2
            
            with open(dst_lbl_path, "w") as lf:
                lf.write(f"{class_id} 0.5 0.5 0.8 0.8\n")

    copy_and_annotate(train_files, TRAIN_IMG_DIR, TRAIN_LBL_DIR)
    copy_and_annotate(val_files, VAL_IMG_DIR, VAL_LBL_DIR)

    print("[SUCCESS] Dataset berhasil dibuat dan siap digunakan untuk Training YOLOv8!")

if __name__ == "__main__":
    setup_directories()
    create_yaml()
    process_and_split()
