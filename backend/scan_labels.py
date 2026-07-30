import os
import glob
from collections import defaultdict
from pathlib import Path

def scan_labels():
    base_dir = Path("C:/antigravity_projects/dcs/backend/dataset/labels")
    
    total_files = 0
    affected_files = {}
    
    for split in ["train", "val"]:
        split_dir = base_dir / split
        if not split_dir.exists():
            continue
            
        txt_files = list(split_dir.glob("*.txt"))
        total_files += len(txt_files)
        
        for txt_file in txt_files:
            if txt_file.stat().st_size == 0:
                continue
            
            with open(txt_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
                
            mismatches = []
            for i, line in enumerate(lines):
                parts = line.strip().split()
                if not parts:
                    continue
                if len(parts) != 5:
                    mismatches.append((i + 1, len(parts)))
                    
            if mismatches:
                affected_files[txt_file.name] = mismatches
                
    print(f"Total label files: {total_files}")
    print(f"Total affected files: {len(affected_files)}")
    if total_files > 0:
        print(f"Percentage affected: {len(affected_files) / total_files * 100:.2f}%")
        
    # Analyze prefixes
    prefixes = defaultdict(int)
    for name in affected_files.keys():
        # Usually datasets have a prefix before some random characters or date
        # Split by underscore or just look at the first few words
        # Let's take everything up to the first date-looking thing, or just the first few tokens split by _
        parts = name.split('_')
        if len(parts) > 1:
            prefix = "_".join(parts[:3]) # e.g. pvc_pipe_defect
            prefixes[prefix] += 1
        else:
            prefixes["UNKNOWN"] += 1
            
    print("\nCommon Prefixes:")
    for pref, count in sorted(prefixes.items(), key=lambda x: -x[1]):
        print(f"  {pref}: {count} files")
        
    print("\nAffected Files Details:")
    for name, mismatches in list(affected_files.items())[:20]: # Limit to 20 to avoid flooding console if huge
        mm_strs = [f"line {ln} ({vals} vals)" for ln, vals in mismatches]
        print(f"  {name}: {', '.join(mm_strs)}")
        
    if len(affected_files) > 20:
        print(f"  ... and {len(affected_files) - 20} more files")

if __name__ == "__main__":
    scan_labels()
