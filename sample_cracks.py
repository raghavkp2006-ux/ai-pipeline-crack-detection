import os, random, glob

TARGET_CLASSES = ['crack', 'shatter', 'fracture', 'scuff']
crack_idx = TARGET_CLASSES.index('crack')
labels = glob.glob('dataset/labels/train/*.txt')

crack_labels = []
for l in labels:
    with open(l, 'r') as f:
        if any(line.startswith(f"{crack_idx} ") for line in f):
            crack_labels.append(l)

random.shuffle(crack_labels)
samples = crack_labels[:8]

print('\n--- 8 Random Crack Samples ---')
for s in samples:
    filename = os.path.basename(s).replace('.txt', '.jpg')
    print(f"File: {filename}")
    with open(s, 'r') as f:
        coords = [line.strip() for line in f if line.startswith(f"{crack_idx} ")]
    for c in coords:
        print(f"  Coords: {c}")
