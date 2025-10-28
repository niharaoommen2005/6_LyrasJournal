#!/usr/bin/env python3
"""
generate_journal_images.py
Fixed generator: pairs fragments -> timestamps (chronological), then randomly assigns
those timestamped fragments to random file indices. Writes solution map sorted by timestamp.
Appends fragments to JPEG bytes so that text is visible in file but not in image.
Also writes a validator script to confirm what is actually embedded.
"""

from PIL import Image, ImageDraw, ImageFont
import os, random, zipfile, shutil, sys
from datetime import datetime, timedelta

# -------- CONFIG --------
jpg_file = "journal.jpg"
output_dir = "output/journal_pages"
zip_output_dir = "challenge"
zip_name = "journal_pages.zip"

num_files = 100
num_fragments = 15
flag_inner = "THE_CLOCKS_WERE_LYING"
flag_prefix = "CYS{"
flag_suffix = "}"

fragments_in_order = ["T","H","E","_","C","L","O","CK","S_","W","E","RE","_","LY","ING"]
assert "".join(fragments_in_order) == flag_inner, "Flag fragments mismatch"

noise_texts = [
    "They said memories rot in stillness…",
    "The clock in the mirror ticks backward.",
    "Half-burned diagrams: experiment failed.",
    "Pulse anomaly detected at sector 07.",
    "Ink: charcoal. Breath: urgent.",
    "Sample: 0x4C594B — meaningless?"
]

random.seed(42)  # reproducible

# ---------------- PREP ----------------
# wipe old outputs to avoid stale files
if os.path.exists(output_dir):
    shutil.rmtree(output_dir)
os.makedirs(output_dir, exist_ok=True)
os.makedirs(zip_output_dir, exist_ok=True)

solution_dir = "solution"
if os.path.exists(solution_dir):
    # keep solution dir but overwrite files inside
    pass
os.makedirs(solution_dir, exist_ok=True)

# check image
if not os.path.exists(jpg_file):
    print(f"ERROR: put your source JPG named '{jpg_file}' in this folder.")
    sys.exit(1)

base_img = Image.open(jpg_file).convert("RGB")
width, height = base_img.size
font = ImageFont.load_default()

# --- timestamps (chronological) ---
start_dt = datetime(2087, 9, 22, 0, 12, 0)
timestamps = [start_dt + timedelta(minutes=i * 9) for i in range(num_fragments)]

# Create timestamped fragment list in correct order
timestamped_fragments = []
for i, frag in enumerate(fragments_in_order):
    ts = timestamps[i].strftime("%Y-%m-%dT%H:%M:%S")
    timestamped_fragments.append({"fragment": frag, "timestamp": ts})

# Now randomly assign those timestamped fragments to distinct file indices
all_indices = list(range(1, num_files + 1))
assigned_indices = random.sample(all_indices, num_fragments)  # distinct random files
for rec, idx in zip(timestamped_fragments, assigned_indices):
    rec["file_index"] = idx

# Write a canonical solution map sorted by timestamp (for author)
solution_map_path = os.path.join(solution_dir, "fragment_map.txt")
with open(solution_map_path, "w", encoding="utf-8") as solf:
    solf.write("file_index,timestamp,fragment\n")
    for rec in sorted(timestamped_fragments, key=lambda r: r["timestamp"]):
        solf.write(f"{rec['file_index']},{rec['timestamp']},{rec['fragment']}\n")

# Also write the "unordered" mapping (by file index)
unordered_map_path = os.path.join(solution_dir, "fragment_map_by_file_index.txt")
with open(unordered_map_path, "w", encoding="utf-8") as f:
    f.write("file_index,timestamp,fragment\n")
    for rec in sorted(timestamped_fragments, key=lambda r: r["file_index"]):
        f.write(f"{rec['file_index']},{rec['timestamp']},{rec['fragment']}\n")

# ---------------- Generate images ----------------
print("Generating images...")
for i in range(1, num_files + 1):
    img = base_img.copy()
    draw = ImageDraw.Draw(img)

    # add some faint noise text visually (optional)
    for _ in range(3):
        t = random.choice(noise_texts)
        x = random.randint(0, max(0, width-200))
        y = random.randint(0, max(0, height-20))
        draw.text((x, y), t, fill=(200, 200, 200))

    outname = os.path.join(output_dir, f"page_{i:03}.jpg")
    img.save(outname, quality=90)

    # append hidden fragment directly to file bytes
    rec = next((r for r in timestamped_fragments if r["file_index"] == i), None)
    if rec:
        hidden = f"{flag_prefix}{rec['fragment']}{flag_suffix} {rec['timestamp']}"
        with open(outname, "ab") as f:
            f.write(b"\n")  # optional newline
            f.write(hidden.encode("ascii"))

# ---------------- ZIP ----------------
zip_path = os.path.join(zip_output_dir, zip_name)
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for i in range(1, num_files + 1):
        fname = os.path.join(output_dir, f"page_{i:03}.jpg")
        zf.write(fname, os.path.basename(fname))

# ---------------- Validator script ----------------
validator_path = os.path.join(solution_dir, "validate_extraction.py")
with open(validator_path, "w", encoding="utf-8") as vf:
    vf.write("""#!/usr/bin/env python3
# Quick validator: searches for hidden CYS{} fragments appended to JPEG files
import os, re
d = "output/journal_pages"
found = []
for fname in sorted(os.listdir(d)):
    if not fname.endswith(".jpg"):
        continue
    path = os.path.join(d, fname)
    b = open(path, "rb").read()
    idx = b.find(b"CYS{")
    if idx != -1:
        snippet = b[idx:idx+100]
        try:
            s = snippet.decode('ascii', errors='ignore')
            m = re.search(r'CYS\\{([^}]+)\\}\\s*([0-9T:-]+)', s)
            if m:
                frag = m.group(1)
                ts = m.group(2)
                found.append((fname, ts, frag))
        except:
            pass
print("Found fragments (raw scan):")
for r in sorted(found, key=lambda x: x[1]):
    print(r)
""")

# ---------------- Done ----------------
print("Done.")
print("Wrote solution maps:")
print(" -", solution_map_path)
print(" -", unordered_map_path)
print("Validator:", validator_path)
print("Challenge ZIP:", zip_path)
