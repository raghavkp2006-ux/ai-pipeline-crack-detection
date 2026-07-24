import os
import shutil
import urllib.request
import zipfile
import yaml
from pathlib import Path

def download_and_extract(url: str, extract_to: str) -> None:
    """Downloads a zip file from a URL and extracts it."""
    zip_path = os.path.join(extract_to, "dataset.zip")
    os.makedirs(extract_to, exist_ok=True)
    
    print(f"Downloading dataset from {url}...")
    try:
        urllib.request.urlretrieve(url, zip_path)
        print("Download complete. Extracting...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        print("Extraction complete.")
        os.remove(zip_path) # Clean up zip file
    except Exception as e:
        print(f"Error downloading or extracting dataset: {e}")
        print("Please ensure the URL is correct and accessible.")

def organize_yolo_directories(base_dir: str) -> None:
    """Creates standard YOLOv11 directory structure."""
    dirs_to_create = [
        os.path.join(base_dir, "images", "train"),
        os.path.join(base_dir, "images", "val"),
        os.path.join(base_dir, "labels", "train"),
        os.path.join(base_dir, "labels", "val")
    ]
    
    for d in dirs_to_create:
        os.makedirs(d, exist_ok=True)
        print(f"Created directory: {d}")

def create_data_yaml(base_dir: str, class_names: list) -> None:
    """Generates the data.yaml file required for YOLO training."""
    yaml_path = os.path.join(base_dir, "data.yaml")
    
    # We use absolute paths to prevent issues during training
    abs_base_dir = os.path.abspath(base_dir)
    
    data = {
        'path': abs_base_dir,
        'train': 'images/train',
        'val': 'images/val',
        'nc': len(class_names),
        'names': class_names
    }
    
    with open(yaml_path, 'w') as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)
        
    print(f"Generated {yaml_path} successfully.")

def main():
    print("--- Starting Dataset Preparation for Pipeline Defect Detection ---")
    
    # Configuration
    dataset_dir = "dataset"
    
    # Note: Replace this with the actual direct download link if available. 
    # For GitHub repos, we typically clone the repo or download a specific release zip.
    # Here we simulate downloading a zip. 
    # If the user has a local zip, they can place it in the folder manually.
    dataset_url = "https://example.com/GNU-HydrosystemLAB-dataset.zip" 
    
    class_names = ['crack', 'shatter', 'fracture', 'scuff']

    # Step 1: Create standard YOLO directory layout
    organize_yolo_directories(dataset_dir)
    
    # Step 2: Download and extract dataset (Placeholder logic)
    print("\nNote: In a real scenario, the script would download the GNU-HydrosystemLAB dataset here.")
    print(f"Please place your train/val images and labels into the respective '{dataset_dir}' subdirectories.")
    # uncomment to enable actual download if URL is valid:
    # download_and_extract(dataset_url, dataset_dir)
    
    # Step 3: Auto-generate data.yaml
    create_data_yaml(dataset_dir, class_names)
    
    print("\nDataset preparation complete! Ensure your images and labels are placed correctly before running train.py.")

if __name__ == "__main__":
    main()
