import os
import shutil
import random
import yaml
import argparse
from pathlib import Path

CLASS_MAPPING = {
    "data": {
        "Rupture": "shatter",
        "Deformation": "fracture"
    },
    "pvc_pipe_defect": {
        "Defective": "crack"
    },
    "plastic_defects": {
        "Scratches": "scuff"
    }
}
TARGET_CLASSES = ['crack', 'shatter', 'fracture', 'scuff']

def get_yolo_images_labels(folder: Path):
    """
    Returns a list of tuples (img_path, lbl_path) for all YOLO images in a folder.
    Handles both images/train/ and train/images/ layouts.
    """
    all_images = []
    
    # Strategy 1: Look for images/ and labels/ directories (and rglob inside)
    images_dir = folder / "images"
    labels_dir = folder / "labels"
    if images_dir.exists() and labels_dir.exists():
        for img_path in images_dir.rglob("*.*"):
            if img_path.suffix.lower() in ['.jpg', '.jpeg', '.png']:
                rel_path = img_path.relative_to(images_dir)
                lbl_path = (labels_dir / rel_path).with_suffix(".txt")
                if lbl_path.exists():
                    all_images.append((img_path, lbl_path))
                    
    # Strategy 2: Look for train/images, train/labels, val/images, val/labels
    for split in ["train", "val", "test", "valid"]:
        split_img_dir = folder / split / "images"
        split_lbl_dir = folder / split / "labels"
        if split_img_dir.exists() and split_lbl_dir.exists():
            for img_path in split_img_dir.rglob("*.*"):
                if img_path.suffix.lower() in ['.jpg', '.jpeg', '.png']:
                    rel_path = img_path.relative_to(split_img_dir)
                    lbl_path = (split_lbl_dir / rel_path).with_suffix(".txt")
                    if lbl_path.exists():
                        all_images.append((img_path, lbl_path))

    return all_images

def detect_format(folder: Path):
    """Detects if a folder is YOLO format or Classification format."""
    yaml_files = list(folder.glob("*.yaml"))
    
    if yaml_files and len(get_yolo_images_labels(folder)) > 0:
        return "YOLO"
    
    # Check if it has subfolders (classes) with images in them and no labels
    subdirs = [d for d in folder.iterdir() if d.is_dir()]
    if subdirs and not (folder / "labels").exists() and not any((folder / split / "labels").exists() for split in ["train", "val", "test"]):
        for subdir in subdirs:
            if any(f.suffix.lower() in ['.jpg', '.jpeg', '.png'] for f in subdir.iterdir()):
                return "Classification"
    
    return "Unknown"

def summarize_datasets(source_folders: list[Path]):
    """Prints a summary of found datasets."""
    print("--- Dataset Summary ---")
    summaries = []
    
    for folder in source_folders:
        if not folder.exists():
            continue
            
        fmt = detect_format(folder)
        
        if fmt == "YOLO":
            yaml_file = next(folder.glob("*.yaml"), None)
            class_names = []
            if yaml_file:
                with open(yaml_file, 'r') as f:
                    data = yaml.safe_load(f)
                    class_names = data.get('names', [])
                    if isinstance(class_names, dict):
                        class_names = [class_names[k] for k in sorted(class_names.keys())]
            
            img_count = len(get_yolo_images_labels(folder))
            summaries.append((folder.name, fmt, img_count, class_names))
            
        elif fmt == "Classification":
            classes = [d.name for d in folder.iterdir() if d.is_dir()]
            img_count = sum(1 for _ in folder.rglob("*.*") if _.suffix.lower() in ['.jpg', '.jpeg', '.png'])
            summaries.append((folder.name, fmt, img_count, classes))
            
        else:
            summaries.append((folder.name, fmt, 0, []))
            
    # Print table
    print(f"{'Folder':<30} | {'Format':<15} | {'Images':<8} | {'Classes'}")
    print("-" * 100)
    for name, fmt, count, classes in summaries:
        class_str = ", ".join(classes) if classes else "N/A"
        if len(class_str) > 40:
            class_str = class_str[:37] + "..."
        print(f"{name:<30} | {fmt:<15} | {count:<8} | {class_str}")
        
    return summaries

def move_classification_datasets(source_folders: list[Path], target_dir: Path):
    """Moves classification format datasets to held_out_for_pretraining."""
    target_dir.mkdir(parents=True, exist_ok=True)
    moved = 0
    for folder in source_folders:
        if not folder.exists(): continue
        if detect_format(folder) == "Classification":
            print(f"Warning: {folder.name} is classification format. Moving to {target_dir} for manual labeling/pretraining.")
            shutil.move(str(folder), str(target_dir / folder.name))
            moved += 1
    return moved

def move_own_footage():
    """Moves own footage to needs_labeling directory."""
    frames_dir = Path("own_footage_frames")
    stills_dir = Path("own_footage")
    target_dir = Path("needs_labeling")
    
    count = 0
    if frames_dir.exists() and any(frames_dir.iterdir()):
        target_dir.mkdir(exist_ok=True)
        for subdir in [d for d in frames_dir.iterdir()]:
            shutil.move(str(subdir), str(target_dir / subdir.name))
            count += sum(1 for _ in (target_dir / subdir.name).rglob("*.*"))
        shutil.rmtree(frames_dir)
        print(f"Moved {count} extracted frames to {target_dir} for labeling.")
    elif stills_dir.exists() and not any(f.suffix.lower() in ['.mp4', '.avi', '.mov'] for f in stills_dir.iterdir()):
        target_dir.mkdir(exist_ok=True)
        img_count = sum(1 for _ in stills_dir.iterdir() if _.suffix.lower() in ['.jpg', '.jpeg', '.png'])
        if img_count > 0:
            dest = target_dir / "own_footage_stills"
            shutil.move(str(stills_dir), str(dest))
            print(f"Moved {img_count} still images from own_footage to {target_dir} for labeling.")
            count = img_count
            
    return count

def merge_yolo_datasets(source_folders: list[Path], dest_dir: Path):
    """Merges YOLO datasets based on CLASS_MAPPING."""
    random.seed(42)
    
    img_train = dest_dir / "images" / "train"
    img_val = dest_dir / "images" / "val"
    lbl_train = dest_dir / "labels" / "train"
    lbl_val = dest_dir / "labels" / "val"
    
    for d in [img_train, img_val, lbl_train, lbl_val]:
        d.mkdir(parents=True, exist_ok=True)
        
    class_stats = {c: 0 for c in TARGET_CLASSES}
    train_count = 0
    val_count = 0
    failed = []

    for folder in source_folders:
        if not folder.exists() or detect_format(folder) != "YOLO":
            continue
            
        mapping = CLASS_MAPPING.get(folder.name)
        if not mapping:
            print(f"Skipping {folder.name}: No mapping found in CLASS_MAPPING.")
            continue
            
        yaml_file = next(folder.glob("*.yaml"), None)
        with open(yaml_file, 'r') as f:
            data = yaml.safe_load(f)
            original_names = data.get('names', [])
            if isinstance(original_names, dict):
                original_names = [original_names[k] for k in sorted(original_names.keys())]

        all_images = get_yolo_images_labels(folder)

        # Shuffle and split 85/15
        random.shuffle(all_images)
        split_idx = int(len(all_images) * 0.85)
        train_set = all_images[:split_idx]
        val_set = all_images[split_idx:]
        
        def process_set(dataset, is_train):
            nonlocal train_count, val_count
            for img_p, lbl_p in dataset:
                new_labels = []
                valid = False
                with open(lbl_p, 'r') as lf:
                    for line in lf:
                        parts = line.strip().split()
                        if not parts: continue
                        cls_id = int(parts[0])
                        if cls_id < len(original_names):
                            orig_name = original_names[cls_id]
                            mapped_name = mapping.get(orig_name) or mapping.get(str(cls_id))
                            
                            if mapped_name in TARGET_CLASSES:
                                new_cls_id = TARGET_CLASSES.index(mapped_name)
                                new_labels.append(f"{new_cls_id} " + " ".join(parts[1:]))
                                class_stats[mapped_name] += 1
                                valid = True
                                
                if valid:
                    prefix = folder.name + "_"
                    new_img_name = prefix + img_p.name
                    new_lbl_name = prefix + lbl_p.name
                    
                    target_img_dir = img_train if is_train else img_val
                    target_lbl_dir = lbl_train if is_train else lbl_val
                    
                    shutil.copy(str(img_p), str(target_img_dir / new_img_name))
                    with open(target_lbl_dir / new_lbl_name, 'w') as lf:
                        lf.write("\n".join(new_labels))
                        
                    if is_train: train_count += 1
                    else: val_count += 1
                else:
                    failed.append(str(img_p) + " (No valid mapped classes)")

        process_set(train_set, True)
        process_set(val_set, False)

    # Generate data.yaml
    yaml_path = dest_dir / "data.yaml"
    abs_base_dir = os.path.abspath(dest_dir)
    yaml_data = {
        'path': abs_base_dir,
        'train': 'images/train',
        'val': 'images/val',
        'nc': len(TARGET_CLASSES),
        'names': TARGET_CLASSES
    }
    with open(yaml_path, 'w') as f:
        yaml.dump(yaml_data, f, default_flow_style=False, sort_keys=False)
        
    return train_count, val_count, class_stats, failed

def main():
    parser = argparse.ArgumentParser(description="Dataset merge utility")
    parser.add_argument("--execute", action="store_true", help="Execute the merge after printing the summary.")
    args = parser.parse_args()
    
    # Gather potential sources
    sources = []
    
    # 1. The data/ folder itself
    data_dir = Path("data")
    if data_dir.exists():
        sources.append(data_dir)
        
    # 2. Subfolders inside raw_datasets/
    raw_dir = Path("raw_datasets")
    if raw_dir.exists():
        for subdir in [d for d in raw_dir.iterdir() if d.is_dir()]:
            sources.append(subdir)
            
    if not sources:
        print("No datasets found in data/ or raw_datasets/.")
        return
        
    summaries = summarize_datasets(sources)
    
    if not args.execute:
        print("\n--- Dry Run Completed ---")
        print("Review the table above. If it looks correct, fill in CLASS_MAPPING in the script and run with --execute.")
        return
        
    print("\n--- Executing Merge ---")
    
    # 1. Move classification formats
    moved = move_classification_datasets(sources, Path("held_out_for_pretraining"))
    
    # 2. Move own footage
    moved_own = move_own_footage()
    
    # 3. Merge YOLO
    dest_dir = Path("dataset")
    train_c, val_c, stats, failed = merge_yolo_datasets(sources, dest_dir)
    
    print("\n--- Final Phase 2 Merge Report ---")
    print(f"Total training images: {train_c}")
    print(f"Total validation images: {val_c}")
    print("Class Distribution:")
    for cls, count in stats.items():
        print(f"  - {cls}: {count} annotations")
    
    print(f"\nImages requiring manual labeling (own footage): {moved_own}")
    
    print(f"\nFailed to process (or skipped due to zero valid bounding boxes): {len(failed)} images")
    if failed:
        print("First 10 shown:")
        for f in failed[:10]:
            print(f"  - {f}")
            
    print("\nApplied CLASS_MAPPING:")
    for src, mapping in CLASS_MAPPING.items():
        print(f"  {src}: {mapping}")

if __name__ == "__main__":
    main()
