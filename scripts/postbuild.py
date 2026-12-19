#!/usr/bin/env python3
"""Keep Insights URLs on their existing trailing-slash canonicals.

build.format 'file' emits dist/insights.html and dist/insights/<slug>.html.
Cloudflare Pages serves <name>.html at /<name> and <dir>/index.html at /<dir>/,
so move the Insights outputs into directory form:
  dist/insights.html        -> dist/insights/index.html
  dist/insights/<slug>.html -> dist/insights/<slug>/index.html
/platform and /platform/architecture stay as flat .html files (no trailing slash).
"""
import os
import shutil
import sys

dist = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dist")
ins = os.path.join(dist, "insights")
if not os.path.isdir(ins):
    sys.exit("postbuild: dist/insights/ missing")

flat_index = os.path.join(dist, "insights.html")
if os.path.isfile(flat_index):
    shutil.move(flat_index, os.path.join(ins, "index.html"))

moved = 0
for name in sorted(os.listdir(ins)):
    if name.endswith(".html") and name != "index.html":
        slug = name[: -len(".html")]
        target_dir = os.path.join(ins, slug)
        os.makedirs(target_dir, exist_ok=True)
        shutil.move(os.path.join(ins, name), os.path.join(target_dir, "index.html"))
        moved += 1

if not os.path.isfile(os.path.join(ins, "index.html")):
    sys.exit("postbuild: dist/insights/index.html missing")
print(f"postbuild: insights index in directory form, {moved} posts moved")
