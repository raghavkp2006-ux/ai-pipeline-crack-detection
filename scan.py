import os
import yaml
from collections import defaultdict

base_dir = r"C:\antigravity_projects\dcs"
image_counts = defaultdict(int)
label_counts = defaultdict(int)
yaml_files = []

for root, dirs, files in os.walk(base_dir):
    # skip node_modules, .git, etc to be fast
    if 'node_modules' in root or '.git' in root or '.next' in root:
        continue
    for f in files:
        low = f.lower()
        if low.endswith(('.jpg', '.jpeg', '.png')):
            image_counts[root] += 1
        elif low.endswith('.txt'):
            label_counts[root] += 1
        elif low.endswith(('data.yaml', 'dataset.yaml')):
            yaml_files.append(os.path.join(root, f))

print("=== IMAGE DIRECTORIES ===")
for d, count in sorted(image_counts.items(), key=lambda x: x[1], reverse=True):
    if count > 100 or '19908' in str(count) or "backend\dataset" in d or "dcs\data" in d:
        print(f"Dir: {d}")
        print(f"Images: {count}")
        
        # Check for labels
        labels_in_dir = label_counts[d]
        print(f"Labels in same dir: {labels_in_dir}")
        
        parent = os.path.dirname(d)
        labels_sibling = os.path.join(parent, "labels")
        if os.path.basename(d) == "images" and os.path.exists(labels_sibling):
            print(f"Labels in sibling 'labels' dir: {label_counts[labels_sibling]}")
        
        # Look for data.yaml in same dir or parent
        for yf in yaml_files:
            if yf.startswith(d) or yf.startswith(parent):
                print(f"Found yaml nearby: {yf}")
                try:
                    with open(yf, 'r') as f:
                        print(f"--- {os.path.basename(yf)} contents ---")
                        print(f.read().strip())
                        print("----------------------------")
                except Exception as e:
                    print(f"Could not read {yf}: {e}")
        
        print("========================")

print("=== ALL YAML FILES ===")
for yf in yaml_files:
    print(yf)
