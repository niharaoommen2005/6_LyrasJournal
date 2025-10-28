#!/usr/bin/env python3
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
            m = re.search(r'CYS\{([^}]+)\}\s*([0-9T:-]+)', s)
            if m:
                frag = m.group(1)
                ts = m.group(2)
                found.append((fname, ts, frag))
        except:
            pass
print("Found fragments (raw scan):")
for r in sorted(found, key=lambda x: x[1]):
    print(r)
