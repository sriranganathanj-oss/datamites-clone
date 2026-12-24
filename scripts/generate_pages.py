import os
import json

OUT_DIR = r"D:\agent-works\right-hire-msite\datamites-clone"
RAW_DIR = os.path.join(OUT_DIR, "src", "data", "raw")
PAGES_DIR = os.path.join(OUT_DIR, "src", "pages")

def astro_str(s):
    return json.dumps(s or "", ensure_ascii=False)

def main():
    manifest_path = os.path.join(RAW_DIR, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    created = 0
    for item in manifest:
        path = item["path"].strip("/")
        slug = item["slug"]
        title = item.get("title", "")
        desc = item.get("description", "")
        kw = item.get("keywords", "")

        if not path:
            page_dir = PAGES_DIR
            rel_prefix = ".."
        else:
            page_dir = os.path.join(PAGES_DIR, *path.split("/"))
            depth = len(path.split("/")) + 1
            rel_prefix = "/".join([".."] * depth)

        os.makedirs(page_dir, exist_ok=True)
        out_file = os.path.join(page_dir, "index.astro")

        content = f"""---
import Layout from '{rel_prefix}/layouts/Layout.astro';
import pageHtml from '{rel_prefix}/data/raw/page__{slug}.html?raw';
---
<Layout
  title={{{astro_str(title)}}}
  description={{{astro_str(desc)}}}
  keywords={{{astro_str(kw)}}}
>
  <Fragment set:html={{pageHtml}} />
</Layout>
"""
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(content)
        created += 1

    print(f"Generated {created} Astro pages in {PAGES_DIR}")

if __name__ == "__main__":
    main()
