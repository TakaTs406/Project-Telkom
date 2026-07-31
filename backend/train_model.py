import os
from ultralytics import YOLO

# Path konfigurasi
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BACKEND_DIR)
DATASET_YAML = os.path.join(PROJECT_DIR, "raw_dataset", "dataset.yaml")
OUTPUT_MODEL_NAME = "custom_inventaris.pt"
OUTPUT_MODEL_PATH = os.path.join(BACKEND_DIR, OUTPUT_MODEL_NAME)

def train_custom_model(epochs=10, imgsz=640):
    print("🚀 Memulai Pelatihan Model YOLOv8 Custom untuk Forensik Foto...")
    print(f"📄 Dataset Config: {DATASET_YAML}")
    
    if not os.path.exists(DATASET_YAML):
        print(f"❌ Error: File {DATASET_YAML} tidak ditemukan!")
        print("💡 Silakan jalankan 'python raw_dataset/dataset_builder.py' terlebih dahulu.")
        return

    # Load pretrained YOLOv8 nano model
    model = YOLO("yolov8n.pt")

    # Train model
    results = model.train(
        data=DATASET_YAML,
        epochs=epochs,
        imgsz=imgsz,
        project=os.path.join(BACKEND_DIR, "runs"),
        name="inventaris_train",
        exist_ok=True
    )

    # Simpan bobot model terbaik ke backend directory
    best_weights = os.path.join(BACKEND_DIR, "runs", "inventaris_train", "weights", "best.pt")
    if os.path.exists(best_weights):
        import shutil
        shutil.copy(best_weights, OUTPUT_MODEL_PATH)
        print(f"\n🎉 Model berhasil dilatih dan disimpan ke: {OUTPUT_MODEL_PATH}")
        print(f"✅ Model '{OUTPUT_MODEL_NAME}' siap dipilih pada Dasbor Forensik Frontend!")
    else:
        print("⚠️ Pelatihan selesai tetapi file best.pt tidak ditemukan.")

if __name__ == "__main__":
    train_custom_model(epochs=5)
