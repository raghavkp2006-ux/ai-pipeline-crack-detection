import os
from typing import Optional
from pathlib import Path

# Attempt to import ultralytics
try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    ULTRALYTICS_AVAILABLE = False
    print("Error: ultralytics is not installed. Please run: pip install ultralytics")

def train_pipeline_model(
    data_yaml_path: str = "dataset/data.yaml",
    base_model: str = "yolo11n.pt",
    epochs: int = 50,
    imgsz: int = 640,
    batch_size: int = 16,
    project_dir: str = "runs/detect",
    name: str = "pipeline_defect_model"
) -> Optional[str]:
    """
    Trains a custom YOLOv11 model for pipeline defect detection.
    
    Args:
        data_yaml_path: Path to the dataset configuration file.
        base_model: The base weights to start training from (yolo11n.pt, yolo11s.pt, etc.).
        epochs: Number of training epochs.
        imgsz: Image size for training.
        batch_size: Batch size (adjust based on GPU VRAM).
        project_dir: Directory to save training runs.
        name: Name of this specific training run.
        
    Returns:
        Path to the best trained weights (best.pt), or None if training fails.
    """
    if not ULTRALYTICS_AVAILABLE:
        return None
        
    if not os.path.exists(data_yaml_path):
        print(f"Error: Could not find dataset config at {data_yaml_path}")
        print("Please run dataset_prep.py first and ensure the dataset is populated.")
        return None

    print(f"--- Starting YOLOv11 Training for Pipeline Defects ---")
    print(f"Base Model: {base_model}")
    print(f"Dataset Config: {data_yaml_path}")
    print(f"Epochs: {epochs} | Image Size: {imgsz} | Batch Size: {batch_size}")
    
    try:
        # Load the base model
        print("\nLoading model...")
        model = YOLO(base_model)
        
        # Train the model
        # We apply specific hyperparameters suited for reflective plastic pipe surfaces:
        # - hsv_s, hsv_v: Adjust saturation/value augmentation to handle lighting glare in pipes.
        # - fliplr: Horizontal flips are common in pipe scans.
        # - mosaic: Mosaic augmentation helps with detecting smaller cracks in varied contexts.
        print("\nInitiating training...")
        results = model.train(
            data=os.path.abspath(data_yaml_path),
            epochs=epochs,
            imgsz=imgsz,
            batch=batch_size,
            project=project_dir,
            name=name,
            device='auto', # Automatically select GPU if available, else CPU
            hsv_s=0.3,     # Handle glare/lighting variances
            hsv_v=0.4,
            fliplr=0.5,
            mosaic=1.0,
            plots=True,    # Generate training metric plots
            save=True      # Save weights
        )
        
        # Extract path to best weights
        best_weights_path = os.path.join(project_dir, name, "weights", "best.pt")
        
        if os.path.exists(best_weights_path):
            print(f"\nTraining complete! Best model saved to: {best_weights_path}")
            
            # Optional: Copy best.pt to the backend root for inference
            dest_path = "best.pt"
            import shutil
            shutil.copy(best_weights_path, dest_path)
            print(f"Copied {best_weights_path} to {dest_path} for immediate inference usage.")
            
            return dest_path
        else:
            print("\nTraining finished, but could not locate best.pt.")
            return None
            
    except Exception as e:
        print(f"\nAn error occurred during training: {e}")
        return None

if __name__ == "__main__":
    train_pipeline_model()
