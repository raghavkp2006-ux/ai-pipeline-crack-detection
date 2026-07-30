import os
import sys
import shutil
from pathlib import Path

def main():
    base_dir = Path(__file__).parent.resolve()
    labels_dir = base_dir / "dataset" / "labels"
    backup_dir = base_dir / "dataset" / "labels_backup_polygon"
    
    # 1. Pre-scan to count class_id == 3 in malformed lines
    affected_files = []
    scuff_count_pre = 0
    all_normalized = True
    
    for split in ["train", "val"]:
        split_dir = labels_dir / split
        if not split_dir.exists():
            continue
            
        for txt_file in split_dir.glob("pvc_pipe_defect_*.txt"):
            if txt_file.stat().st_size == 0:
                continue
                
            with open(txt_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
                
            has_malformed = False
            for line in lines:
                parts = line.strip().split()
                if len(parts) > 5:
                    has_malformed = True
                    class_id = int(parts[0])
                    if class_id == 3:
                        scuff_count_pre += 1
                        
                    # Check if normalized
                    for val_str in parts[1:]:
                        val = float(val_str)
                        if val < 0.0 or val > 1.0:
                            all_normalized = False
                            
            if has_malformed:
                affected_files.append((split, txt_file, lines))

    print(f"Pre-scan report: Found {scuff_count_pre} scuff (class_id=3) instances in the malformed polygon lines.")
    
    if not all_normalized:
        print("ERROR: Not all values in the polygon labels are normalized between 0.0 and 1.0. Stopping conversion.")
        sys.exit(1)
        
    print(f"Found {len(affected_files)} affected files matching pvc_pipe_defect_*. Proceeding with backup and conversion...")
    
    # Backup and convert
    files_converted = 0
    lines_converted = 0
    scuff_preserved = 0
    
    for split, txt_file, lines in affected_files:
        # Backup
        split_backup_dir = backup_dir / split
        split_backup_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(txt_file, split_backup_dir / txt_file.name)
        
        # Convert
        new_lines = []
        for line in lines:
            parts = line.strip().split()
            if len(parts) > 5:
                class_id = int(parts[0])
                if class_id == 3:
                    scuff_preserved += 1
                    
                points = [float(p) for p in parts[1:]]
                x_vals = points[0::2]
                y_vals = points[1::2]
                
                x_min, x_max = min(x_vals), max(x_vals)
                y_min, y_max = min(y_vals), max(y_vals)
                
                x_center = (x_min + x_max) / 2.0
                y_center = (y_min + y_max) / 2.0
                width = x_max - x_min
                height = y_max - y_min
                
                # Format to 6 decimal places to match typical YOLO formats
                new_line = f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}\n"
                new_lines.append(new_line)
                lines_converted += 1
            else:
                # Add newline if it was stripped but keep as is
                new_lines.append(line.rstrip("\n") + "\n")
                
        # Write back
        with open(txt_file, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
            
        files_converted += 1
        
    print(f"\nSummary:")
    print(f"Files converted: {files_converted}")
    print(f"Lines converted: {lines_converted}")
    print(f"Scuff instances (class 3) preserved: {scuff_preserved} (Matches pre-scan: {scuff_preserved == scuff_count_pre})")
    
if __name__ == "__main__":
    main()
