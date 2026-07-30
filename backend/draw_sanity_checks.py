import cv2
import os
import random
from pathlib import Path

base_dir = Path("C:/antigravity_projects/dcs/backend/dataset")

# 1. Known image
files_to_check = ["pvc_pipe_defect_20230414_221100_jpg.rf.51tChsE6DONPI2CYMUUn"]

# 2. Pick 2 random files from backup to get names of converted files
backup_train = base_dir / "labels_backup_polygon" / "train"
all_backups = list(backup_train.glob("*.txt"))
# Filter out the one we already have
all_backups = [f for f in all_backups if f.stem != files_to_check[0]]
random.seed(42) # For reproducible random pick
chosen_backups = random.sample(all_backups, 2)
files_to_check.extend([f.stem for f in chosen_backups])

for i, fname in enumerate(files_to_check):
    img_path = base_dir / "images" / "train" / f"{fname}.jpg"
    lbl_path = base_dir / "labels" / "train" / f"{fname}.txt"
    
    if not img_path.exists() or not lbl_path.exists():
        print(f"Missing {fname}")
        continue
        
    img = cv2.imread(str(img_path))
    h, w = img.shape[:2]
    
    with open(lbl_path, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) == 5:
                cls, xc, yc, bw, bh = map(float, parts)
                x1, y1 = int((xc - bw/2)*w), int((yc - bh/2)*h)
                x2, y2 = int((xc + bw/2)*w), int((yc + bh/2)*h)
                cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(img, str(int(cls)), (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
    out_name = "sanity_check_converted_label.jpg" if i == 0 else f"sanity_check_converted_{i+1}.jpg"
    out_path = Path("C:/antigravity_projects/dcs/backend") / out_name
    cv2.imwrite(str(out_path), img)
    print(f"Saved {out_path}")
