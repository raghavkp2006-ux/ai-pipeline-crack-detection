import os
import sys
import argparse
import random
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

class DatasetVerifier:
    def __init__(self):
        self.passes = []
        self.warnings = []
        self.fails = []
        self.checks = []

    def log_pass(self, msg):
        formatted = f"PASS: {msg}"
        print(formatted)
        self.passes.append(msg)
        self.checks.append(formatted)

    def log_warn(self, msg):
        formatted = f"WARNING: {msg}"
        print(formatted)
        self.warnings.append(msg)
        self.checks.append(formatted)

    def log_fail(self, msg):
        formatted = f"FAIL: {msg}"
        print(formatted)
        self.fails.append(msg)
        self.checks.append(formatted)

    def print_section(self, title):
        print(f"\n{'-'*50}\n{title}\n{'-'*50}")

    def run_all(self):
        base_dir = Path(__file__).parent.resolve()
        dataset_dir = base_dir / "dataset"
        
        # 1. Structure check
        self.print_section("1. Structure check")
        dirs_to_check = [
            "images/train",
            "images/val",
            "labels/train",
            "labels/val"
        ]
        
        structure_ok = True
        for d in dirs_to_check:
            dir_path = dataset_dir / d
            if not dir_path.exists():
                self.log_fail(f"Directory missing: {d}")
                structure_ok = False
            elif not dir_path.is_dir():
                self.log_fail(f"Not a directory: {d}")
                structure_ok = False
            else:
                files = [f for f in dir_path.iterdir() if f.is_file()]
                count = len(files)
                print(f"  {d}: {count} files")
                if count == 0:
                    self.log_fail(f"Directory empty: {d}")
                    structure_ok = False
                else:
                    self.log_pass(f"Directory populated: {d} ({count} files)")
        
        # 2. Pairing check
        self.print_section("2. Pairing check")
        
        def get_stems(dir_path, extensions):
            if not dir_path.exists():
                return set()
            stems = set()
            for f in dir_path.iterdir():
                if f.is_file() and f.suffix.lower() in extensions:
                    stems.add(f.stem)
            return stems

        IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
        LABEL_EXTS = {".txt"}
        
        for split in ["train", "val"]:
            img_dir = dataset_dir / "images" / split
            lbl_dir = dataset_dir / "labels" / split
            
            img_stems = get_stems(img_dir, IMAGE_EXTS)
            lbl_stems = get_stems(lbl_dir, LABEL_EXTS)
            
            img_orphans = img_stems - lbl_stems
            lbl_orphans = lbl_stems - img_stems
            
            total_orphans = len(img_orphans) + len(lbl_orphans)
            if total_orphans > 0:
                self.log_fail(f"{split.capitalize()} split pairing failed: {len(img_orphans)} images without labels, {len(lbl_orphans)} labels without images.")
                if len(img_orphans) > 0:
                    print(f"  Example image orphans: {list(img_orphans)[:3]}")
                if len(lbl_orphans) > 0:
                    print(f"  Example label orphans: {list(lbl_orphans)[:3]}")
            else:
                if len(img_stems) > 0:
                    self.log_pass(f"{split.capitalize()} split pairing perfect: {len(img_stems)} matched pairs.")
                elif not structure_ok:
                    # Skip pass if directory was missing/empty to avoid spam
                    pass

        # 3. Label content sanity check
        self.print_section("3. Label content sanity check")
        train_labels_dir = dataset_dir / "labels" / "train"
        if not train_labels_dir.exists():
            self.log_fail("Cannot run sanity check: dataset/labels/train missing.")
        else:
            all_labels = [f for f in train_labels_dir.iterdir() if f.is_file() and f.suffix == ".txt"]
            sample_size = min(20, len(all_labels))
            sample = random.sample(all_labels, sample_size)
            
            sanity_failed = False
            zero_byte_files = 0
            
            for lbl_file in sample:
                if lbl_file.stat().st_size == 0:
                    zero_byte_files += 1
                    continue
                
                with open(lbl_file, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                    for i, line in enumerate(lines):
                        line = line.strip()
                        if not line:
                            continue
                        parts = line.split()
                        if len(parts) != 5:
                            self.log_fail(f"Format error in {lbl_file.name} line {i+1}: expected 5 values, got {len(parts)}")
                            sanity_failed = True
                            continue
                        
                        try:
                            class_id = int(parts[0])
                            x = float(parts[1])
                            y = float(parts[2])
                            w = float(parts[3])
                            h = float(parts[4])
                            
                            if not (0 <= class_id <= 3):
                                self.log_fail(f"Invalid class_id {class_id} in {lbl_file.name} line {i+1} (must be 0-3)")
                                sanity_failed = True
                            
                            for val, name in zip([x,y,w,h], ["x","y","w","h"]):
                                if not (0.0 <= val <= 1.0):
                                    self.log_fail(f"Invalid bounding box {name}={val} in {lbl_file.name} line {i+1} (must be 0.0-1.0)")
                                    sanity_failed = True
                                    
                        except ValueError as e:
                            self.log_fail(f"Parse error in {lbl_file.name} line {i+1}: {e}")
                            sanity_failed = True
                            
            if zero_byte_files > 0:
                self.log_warn(f"{zero_byte_files} label files in sample were exactly 0 bytes (empty).")
                
            if not sanity_failed and sample_size > 0:
                self.log_pass(f"Label content sanity check passed for {sample_size} sampled files.")
            elif sample_size == 0:
                self.log_fail("No label files to sample.")

        # 4. Class distribution check
        self.print_section("4. Class distribution check")
        if not train_labels_dir.exists():
            self.log_fail("Cannot run distribution check: dataset/labels/train missing.")
        else:
            class_counts = {0: 0, 1: 0, 2: 0, 3: 0}
            total_instances = 0
            
            all_labels = [f for f in train_labels_dir.iterdir() if f.is_file() and f.suffix == ".txt"]
            for lbl_file in all_labels:
                if lbl_file.stat().st_size > 0:
                    with open(lbl_file, "r", encoding="utf-8") as f:
                        for line in f:
                            parts = line.strip().split()
                            if len(parts) >= 1:
                                try:
                                    cls_id = int(parts[0])
                                    if cls_id in class_counts:
                                        class_counts[cls_id] += 1
                                        total_instances += 1
                                except ValueError:
                                    pass
            
            if total_instances == 0:
                self.log_fail("No bounding boxes found in any training labels.")
            else:
                names = {0: "crack", 1: "shatter", 2: "fracture", 3: "scuff"}
                print(f"Total instances across all train labels: {total_instances}")
                
                dist_ok = True
                for cls_id in range(4):
                    count = class_counts[cls_id]
                    pct = (count / total_instances) * 100
                    print(f"  {names[cls_id]} (class {cls_id}): {count} ({pct:.1f}%)")
                    
                    if count == 0:
                        self.log_fail(f"Class {names[cls_id]} has zero instances in training set.")
                        dist_ok = False
                    elif pct < 5.0:
                        self.log_warn(f"Class {names[cls_id]} is severely underrepresented ({pct:.1f}% < 5%).")
                        
                if dist_ok:
                    self.log_pass("Class distribution check finished successfully.")

        # 5. data.yaml validation
        self.print_section("5. data.yaml validation")
        data_yaml = dataset_dir / "data.yaml"
        if not data_yaml.exists():
            self.log_fail(f"data.yaml not found at {data_yaml}")
        elif yaml is None:
            self.log_fail("pyyaml not installed. Cannot validate data.yaml.")
        else:
            try:
                with open(data_yaml, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                
                # Check path, train, val
                if "path" in data:
                    yaml_path = Path(data["path"])
                    if not yaml_path.is_absolute():
                        yaml_path = (dataset_dir / yaml_path).resolve()
                else:
                    yaml_path = dataset_dir
                    
                train_path = yaml_path / data.get("train", "images/train")
                val_path = yaml_path / data.get("val", "images/val")
                
                yaml_valid = True
                if not train_path.exists():
                    self.log_fail(f"data.yaml 'train' path does not exist: {train_path}")
                    yaml_valid = False
                if not val_path.exists():
                    self.log_fail(f"data.yaml 'val' path does not exist: {val_path}")
                    yaml_valid = False
                    
                nc = data.get("nc", None)
                names = data.get("names", None)
                
                if nc != 4:
                    self.log_fail(f"data.yaml 'nc' must be 4, got {nc}")
                    yaml_valid = False
                    
                expected_names = ['crack', 'shatter', 'fracture', 'scuff']
                if names != expected_names:
                    self.log_fail(f"data.yaml 'names' exact match failed. Expected {expected_names}, got {names}")
                    yaml_valid = False
                    
                if yaml_valid:
                    self.log_pass("data.yaml validates successfully.")
                    
            except Exception as e:
                self.log_fail(f"Failed to parse or validate data.yaml: {e}")

        # 6. Final Summary
        self.print_section("FINAL SUMMARY")
        for check in self.checks:
            print(check)
            
        print("\n" + "="*50)
        if len(self.fails) == 0:
            print("READY FOR TRAINING")
        else:
            print("NOT READY — fix FAIL items above first")
        print("="*50 + "\n")

if __name__ == "__main__":
    verifier = DatasetVerifier()
    verifier.run_all()
