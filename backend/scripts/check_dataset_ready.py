import os
from pathlib import Path
import yaml
import cv2
from collections import defaultdict
from dotenv import dotenv_values

TARGET_CLASSES = ['crack', 'shatter', 'fracture', 'scuff']
DATASET_DIR = Path("dataset")
BACKEND_DIR = Path("backend")

# Use color codes for printing
RED = '\033[91m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def check_data_yaml():
    yaml_path = DATASET_DIR / "data.yaml"
    if not yaml_path.exists():
        return False, f"Missing {yaml_path}"
    
    try:
        with open(yaml_path, 'r') as f:
            data = yaml.safe_load(f)
            
        names = data.get('names', [])
        if isinstance(names, dict):
            names = [names[k] for k in sorted(names.keys())]
            
        if names != TARGET_CLASSES:
            return False, f"Classes mismatch. Expected: {TARGET_CLASSES}, Found: {names}"
            
        return True, names
    except Exception as e:
        return False, f"Error parsing data.yaml: {e}"

def count_labels_and_find_orphans(class_names):
    images_train_dir = DATASET_DIR / "images" / "train"
    images_val_dir = DATASET_DIR / "images" / "val"
    labels_train_dir = DATASET_DIR / "labels" / "train"
    labels_val_dir = DATASET_DIR / "labels" / "val"

    train_counts = defaultdict(int)
    val_counts = defaultdict(int)
    orphans = []
    corrupt_images = []

    def process_split(img_dir, lbl_dir, counts):
        if not img_dir.exists() or not lbl_dir.exists():
            return
            
        images = {f.stem: f for f in img_dir.glob("*.*") if f.suffix.lower() in ['.jpg', '.jpeg', '.png']}
        labels = {f.stem: f for f in lbl_dir.glob("*.txt")}
        
        # Check image validity and orphan images
        for stem, img_path in images.items():
            if stem not in labels:
                orphans.append(f"Image without label: {img_path}")
            
            # Check for corruption
            try:
                img = cv2.imread(str(img_path))
                if img is None:
                    corrupt_images.append(str(img_path))
            except Exception:
                corrupt_images.append(str(img_path))
                
        # Check orphan labels and count instances
        for stem, lbl_path in labels.items():
            if stem not in images:
                orphans.append(f"Label without image: {lbl_path}")
                continue
                
            with open(lbl_path, 'r') as f:
                for line in f:
                    parts = line.strip().split()
                    if parts:
                        try:
                            cls_id = int(parts[0])
                            if cls_id < len(class_names):
                                counts[class_names[cls_id]] += 1
                        except ValueError:
                            pass

    process_split(images_train_dir, labels_train_dir, train_counts)
    process_split(images_val_dir, labels_val_dir, val_counts)
    
    return train_counts, val_counts, orphans, corrupt_images

def check_env():
    env_path = BACKEND_DIR / ".env"
    if not env_path.exists():
        env_path = BACKEND_DIR / ".env.example"
        if not env_path.exists():
            return False, "Neither .env nor .env.example found."
            
    config = dotenv_values(env_path)
    dist = config.get("ROVER_DISTANCE_MM", "1000.0")
    focal = config.get("ROVER_FOCAL_LENGTH_PX", "800.0")
    
    is_default = (dist == "1000.0" or focal == "800.0")
    
    if is_default:
        return False, f"Using fallback defaults (Distance: {dist}, Focal Length: {focal})"
    return True, f"Configured (Distance: {dist}, Focal Length: {focal})"


def main():
    print("========================================")
    print("   DATASET READINESS CHECK")
    print("========================================")
    
    ready = True
    issues = []
    
    # 1. Check data.yaml
    yaml_ok, yaml_res = check_data_yaml()
    if not yaml_ok:
        ready = False
        issues.append(f"data.yaml error: {yaml_res}")
        class_names = []
    else:
        class_names = yaml_res
        
    # 2 & 3 & 4 & 5. Parse instances, orphans, corruptions
    train_counts, val_counts, orphans, corrupt = count_labels_and_find_orphans(class_names)
    
    print("\n--- Instance Counts per Class ---")
    print(f"{'Class':<15} | {'Train':<15} | {'Val':<15} | {'Total':<15} | {'Status'}")
    print("-" * 75)
    
    for cls in TARGET_CLASSES:
        t = train_counts.get(cls, 0)
        v = val_counts.get(cls, 0)
        tot = t + v
        status = f"{GREEN}OK{RESET}"
        if tot < 50:
            status = f"{RED}LIKELY INSUFFICIENT{RESET}"
            ready = False
            issues.append(f"Class '{cls}' has {tot} instances (<50 minimum).")
            
        print(f"{cls:<15} | {t:<15} | {v:<15} | {tot:<15} | {status}")
        
    # Print Orphans
    if orphans:
        ready = False
        print(f"\n{RED}--- Orphaned Files Found ({len(orphans)}) ---{RESET}")
        for o in orphans[:10]:
            print(f"  - {o}")
        if len(orphans) > 10:
            print(f"  - ...and {len(orphans) - 10} more.")
        issues.append(f"Found {len(orphans)} orphaned files.")
    else:
        print(f"\n{GREEN}--- No Orphaned Files Found ---{RESET}")
        
    # Print Corrupt
    if corrupt:
        ready = False
        print(f"\n{RED}--- Corrupt Images Found ({len(corrupt)}) ---{RESET}")
        for c in corrupt[:10]:
            print(f"  - {c}")
        if len(corrupt) > 10:
            print(f"  - ...and {len(corrupt) - 10} more.")
        issues.append(f"Found {len(corrupt)} corrupt image files.")
    else:
        print(f"\n{GREEN}--- No Corrupt Images Found ---{RESET}")
        
    # 6. Check Environment / Calibration
    env_ok, env_msg = check_env()
    if not env_ok:
        ready = False
        issues.append(f"Calibration not set: {env_msg}")
        print(f"\n{RED}--- Calibration Status: WARNING ---{RESET}")
    else:
        print(f"\n{GREEN}--- Calibration Status: OK ---{RESET}")
    print(f"  {env_msg}")
    
    # 7. Final Verdict
    print("\n========================================")
    if ready:
        print(f"{GREEN}VERDICT: READY FOR TRAINING{RESET}")
    else:
        print(f"{RED}VERDICT: NOT READY{RESET}")
        print("\nPlease fix the following issues before starting Phase 3:")
        for issue in issues:
            print(f"  - {issue}")
    print("========================================\n")

if __name__ == "__main__":
    main()
