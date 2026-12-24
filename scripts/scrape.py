import os
import re
import json
import time
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT_DIR = r"D:\agent-works\right-hire-msite\datamites-clone"
RAW_DIR = os.path.join(OUT_DIR, "src", "data", "raw")
PAGES_DIR = os.path.join(OUT_DIR, "src", "pages")
PUBLIC_CSS = os.path.join(OUT_DIR, "public", "resource", "css")
PUBLIC_JS = os.path.join(OUT_DIR, "public", "resource", "js")

for d in (RAW_DIR, PAGES_DIR, PUBLIC_CSS, PUBLIC_JS):
    os.makedirs(d, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), resp.geturl(), resp.status

def download_file(url, dest):
    try:
        data, _, status = fetch(url, timeout=30)
        with open(dest, "wb") as f:
            f.write(data)
        return True, len(data), status
    except Exception as e:
        return False, 0, str(e)

def slug_from_path(path):
    p = path.strip("/")
    if not p:
        return "index"
    return p.replace("/", "__")

def absolutize_assets(html, base_origin="https://datamites.com"):
    """Convert root-relative asset URLs (images/fonts/pdfs/etc.) to https://datamites.com/...
    while keeping internal page navigation links root-relative for local Astro routing."""
    # Fix src="/..." (images, scripts, videos, iframes)
    def repl_src(m):
        attr = m.group(1)
        quote = m.group(2)
        val = m.group(3)
        if val.startswith("//"):
            return f'{attr}={quote}https:{val}{quote}'
        if val.startswith("/") and not val.startswith("/resource/css/") and not val.startswith("/resource/js/"):
            return f'{attr}={quote}{base_origin}{val}{quote}'
        return m.group(0)

    html = re.sub(r'\b(src|data-src|poster|laz-img|data-original|data-bg)=([\'"])(/[^\'"]*)\2', repl_src, html, flags=re.I)

    # Fix srcset="/..."
    def repl_srcset(m):
        quote = m.group(1)
        val = m.group(2)
        parts = []
        for part in val.split(","):
            p = part.strip()
            if p.startswith("//"):
                parts.append("https:" + p)
            elif p.startswith("/"):
                parts.append(base_origin + p)
            else:
                parts.append(p)
        return f'srcset={quote}{", ".join(parts)}{quote}'

    html = re.sub(r'\bsrcset=([\'"])([^\'"]+)\1', repl_srcset, html, flags=re.I)

    # Fix CSS url(/...) in inline styles
    def repl_css_url(m):
        q = m.group(1) or ""
        val = m.group(2)
        if val.startswith("//"):
            return f"url({q}https:{val}{q})"
        if val.startswith("/"):
            return f"url({q}{base_origin}{val}{q})"
        return m.group(0)

    html = re.sub(r'url\(\s*([\'"]?)(/[^\'"\)]+)\1\s*\)', repl_css_url, html, flags=re.I)

    # Rewrite absolute https://datamites.com/<page> links to root-relative /<page>
    # EXCEPT for asset extensions
    def repl_href(m):
        quote = m.group(1)
        val = m.group(2)
        if val.startswith("https://datamites.com"):
            rest = val[len("https://datamites.com"):]
            if not re.search(r'\.(css|js|png|jpg|jpeg|webp|svg|gif|ico|woff2?|ttf|eot|pdf|xml|json)(\?|$)', rest, re.I):
                if not rest:
                    rest = "/"
                return f'href={quote}{rest}{quote}'
        if val.startswith("http://datamites.com"):
            rest = val[len("http://datamites.com"):]
            if not re.search(r'\.(css|js|png|jpg|jpeg|webp|svg|gif|ico|woff2?|pdf|xml|json)(\?|$)', rest, re.I):
                if not rest:
                    rest = "/"
                return f'href={quote}{rest}{quote}'
        return m.group(0)

    html = re.sub(r'\bhref=([\'"])([^\'"]+)\1', repl_href, html, flags=re.I)
    return html

def strip_tracking_scripts(html):
    # Remove GTM / GA / Clarity / Freshworks chat widgets / inline script noise that slows local preview or errors
    patterns = [
        r'<script[^>]*googletagmanager\.com[^>]*>.*?</script>',
        r'<script[^>]*google-analytics\.com[^>]*>.*?</script>',
        r'<script[^>]*connect\.facebook\.net[^>]*>.*?</script>',
        r'<script[^>]*clarity\.ms[^>]*>.*?</script>',
        r'<script[^>]*fw-cdn\.com[^>]*>.*?</script>',
        r'<script[^>]*>[^<]*googletagmanager[^<]*</script>',
        r'<noscript[^>]*>.*?googletagmanager.*?</noscript>',
    ]
    for p in patterns:
        html = re.sub(p, '', html, flags=re.I | re.S)
    return html

def extract_head_meta(html):
    t = re.search(r'<title[^>]*>(.*?)</title>', html, re.S | re.I)
    title = re.sub(r'\s+', ' ', t.group(1)).strip() if t else "DataMites Global Training Institute"

    d = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']', html, re.I)
    if not d:
        d = re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']description["\']', html, re.I)
    description = d.group(1).strip() if d else ""

    k = re.search(r'<meta[^>]+name=["\']keywords["\'][^>]+content=["\']([^"\']*)["\']', html, re.I)
    if not k:
        k = re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']keywords["\']', html, re.I)
    keywords = k.group(1).strip() if k else ""

    return title, description, keywords

def extract_inline_styles(html):
    head_m = re.search(r'<head[^>]*>(.*?)</head>', html, re.S | re.I)
    if not head_m:
        return ""
    head = head_m.group(1)
    styles = re.findall(r'<style[^>]*>.*?</style>', head, re.S | re.I)
    joined = "\n".join(styles)
    # Fix relative url(/...) inside inline styles
    def repl_css_url(m):
        q = m.group(1) or ""
        val = m.group(2)
        if val.startswith("//"):
            return f"url({q}https:{val}{q})"
        if val.startswith("/"):
            return f"url({q}https://datamites.com{val}{q})"
        return m.group(0)
    joined = re.sub(r'url\(\s*([\'"]?)(/[^\'"\)]+)\1\s*\)', repl_css_url, joined, flags=re.I)
    return joined

def find_balanced_tag(html, start_idx, tag_name):
    """Find the closing index of a balanced HTML tag starting at start_idx."""
    open_re = re.compile(rf'<{tag_name}\b[^>]*>', re.I)
    close_re = re.compile(rf'</{tag_name}\s*>', re.I)
    pos = start_idx
    depth = 0
    # First tag
    m0 = open_re.match(html, start_idx)
    if not m0:
        return -1
    depth = 1
    pos = m0.end()
    token_re = re.compile(rf'<(/?){tag_name}\b[^>]*>', re.I)
    for m in token_re.finditer(html, pos):
        if m.group(1) == '/':
            depth -= 1
            if depth == 0:
                return m.end()
        else:
            # skip self-closing
            if not m.group(0).rstrip().endswith('/>'):
                depth += 1
    return -1

def extract_body_parts(html):
    body_m = re.search(r'<body[^>]*>(.*)</body>', html, re.S | re.I)
    body = body_m.group(1) if body_m else html
    body = strip_tracking_scripts(body)

    # Extract header
    header_html = ""
    h_start = re.search(r'<header\b', body, re.I)
    if h_start:
        h_end = find_balanced_tag(body, h_start.start(), 'header')
        if h_end != -1:
            header_html = body[h_start.start():h_end]
            body = body[:h_start.start()] + body[h_end:]

    # Extract footer (last <footer> tag)
    footer_html = ""
    f_starts = list(re.finditer(r'<footer\b', body, re.I))
    if f_starts:
        fs = f_starts[-1]
        fe = find_balanced_tag(body, fs.start(), 'footer')
        if fe != -1:
            footer_html = body[fs.start():fe]
            body = body[:fs.start()] + body[fe:]

    return header_html, body, footer_html

def main():
    print("1. Loading sitemap and homepage...")
    sm_path = os.path.join(os.environ["TEMP"], "dm_sitemap.xml")
    home_path = os.path.join(os.environ["TEMP"], "dm_home.html")

    with open(sm_path, "r", encoding="utf-8", errors="ignore") as f:
        sm_text = f.read()
    with open(home_path, "r", encoding="utf-8", errors="ignore") as f:
        home_html = f.read()

    # Download core CSS and JS
    print("2. Downloading core CSS and JS...")
    assets = [
        ("https://datamites.com/resource/css/styles-all.css", os.path.join(PUBLIC_CSS, "styles-all.css")),
        ("https://datamites.com/resource/js/jquery.min.js", os.path.join(PUBLIC_JS, "jquery.min.js")),
        ("https://d3ilbtxij3aepc.cloudfront.net/js/v1/javascript-all.js", os.path.join(PUBLIC_JS, "javascript-all.js")),
        ("https://d3ilbtxij3aepc.cloudfront.net/js/v1/main.js", os.path.join(PUBLIC_JS, "main.js")),
    ]
    for url, dest in assets:
        ok, size, info = download_file(url, dest)
        print(f"   {'OK' if ok else 'ERR'} {os.path.basename(dest)} ({size} bytes) [{info}]")

    # Rewrite relative URLs inside styles-all.css to https://datamites.com/resource/...
    css_file = os.path.join(PUBLIC_CSS, "styles-all.css")
    if os.path.exists(css_file):
        with open(css_file, "r", encoding="utf-8", errors="ignore") as f:
            css = f.read()
        def fix_css_url(m):
            q = m.group(1) or ""
            val = m.group(2).strip()
            if val.startswith(("http://", "https://", "data:", "#")):
                return m.group(0)
            if val.startswith("//"):
                return f"url({q}https:{val}{q})"
            if val.startswith("/"):
                return f"url({q}https://datamites.com{val}{q})"
            resolved = urllib.parse.urljoin("https://datamites.com/resource/css/styles-all.css", val)
            return f"url({q}{resolved}{q})"
        css = re.sub(r'url\(\s*([\'"]?)([^\'"\)]+)\1\s*\)', fix_css_url, css, flags=re.I)
        with open(css_file, "w", encoding="utf-8") as f:
            f.write(css)
        print("   Rewrote relative URLs in styles-all.css")

    # Extract shared head styles, header, footer from homepage
    print("3. Extracting shared header, footer, and head styles from homepage...")
    home_head_styles = extract_inline_styles(home_html)
    home_header, home_main, home_footer = extract_body_parts(home_html)

    # Remove external script src referencing datamites/cloudfront inside main so Layout loads them once
    def clean_duplicate_scripts(h):
        h = re.sub(r'<script[^>]+src=["\'][^"\']*(jquery\.min\.js|javascript-all\.js|main\.js|fw-cdn\.com)[^"\']*["\'][^>]*>\s*</script>', '', h, flags=re.I)
        return h

    with open(os.path.join(RAW_DIR, "head-styles.html"), "w", encoding="utf-8") as f:
        f.write(home_head_styles)
    with open(os.path.join(RAW_DIR, "header.html"), "w", encoding="utf-8") as f:
        f.write(absolutize_assets(clean_duplicate_scripts(home_header)))
    with open(os.path.join(RAW_DIR, "footer.html"), "w", encoding="utf-8") as f:
        f.write(absolutize_assets(clean_duplicate_scripts(home_footer)))

    # Build target page list (all core non-city, non-individual-webinar pages)
    urls = re.findall(r'<loc>(.*?)</loc>', sm_text)
    home_links = set()
    for h in re.findall(r'href=["\']([^"\']+)["\']', home_html, re.I):
        h = h.strip()
        if h.startswith("/") or h.startswith("https://datamites.com"):
            clean = h.replace("https://datamites.com", "").split("#")[0].split("?")[0]
            if clean and not re.search(r'\.(css|js|png|jpg|jpeg|webp|svg|ico|woff2?|pdf|xml|json)$', clean, re.I):
                if not clean.endswith("/"):
                    clean += "/"
                home_links.add(clean)

    city_re = re.compile(r'(-course-training-|-course-in-|-training-in-|-courses-in-|-institute-in-|-certification-(?:bangalore|pune|hyderabad|chennai|mumbai|ahmedabad|coimbatore|delhi|kolkata|noida|chandigarh|nagpur|bhubaneswar|kochi|dehradun|gurgaon|indore|jaipur|lucknow|patna|surat|vadodara|vizag|visakhapatnam)$)')

    target_paths = set()
    for u in urls:
        p = u.replace("https://datamites.com", "").split("#")[0].split("?")[0]
        if not p.startswith("/"): p = "/" + p
        if not p.endswith("/"): p += "/"
        if city_re.search(p.rstrip("/")):
            continue
        if p.startswith("/webinars/") and p != "/webinars/":
            continue
        target_paths.add(p)

    for p in home_links:
        if not city_re.search(p.rstrip("/")):
            target_paths.add(p)

    target_paths = sorted(target_paths)
    print(f"4. Scraping {len(target_paths)} core pages...")

    manifest = []
    def process_path(path):
        url = "https://datamites.com" + path
        slug = slug_from_path(path)
        try:
            if path == "/":
                raw_html = home_html
                status = 200
            else:
                data, final_url, status = fetch(url, timeout=25)
                raw_html = data.decode("utf-8", errors="ignore")
            title, desc, kw = extract_head_meta(raw_html)
            _, main_html, _ = extract_body_parts(raw_html)
            # Also capture any page-specific inline <style> blocks not on homepage
            page_styles = ""
            if path != "/":
                ps = extract_inline_styles(raw_html)
                if ps and ps != home_head_styles:
                    page_styles = ps
            main_html = absolutize_assets(clean_duplicate_scripts(main_html))
            out_file = os.path.join(RAW_DIR, f"page__{slug}.html")
            with open(out_file, "w", encoding="utf-8") as f:
                if page_styles:
                    f.write(page_styles + "\n")
                f.write(main_html)
            return {
                "path": path,
                "slug": slug,
                "title": title,
                "description": desc,
                "keywords": kw,
                "status": status,
                "bytes": len(main_html),
                "ok": True,
            }
        except Exception as e:
            return {"path": path, "slug": slug, "ok": False, "error": str(e)}

    ok_count = 0
    err_list = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(process_path, p): p for p in target_paths}
        for i, fut in enumerate(as_completed(futs), 1):
            res = fut.result()
            if res["ok"]:
                ok_count += 1
                manifest.append(res)
            else:
                err_list.append(res)
            if i % 15 == 0 or i == len(target_paths):
                print(f"   Progress: {i}/{len(target_paths)} (ok={ok_count}, err={len(err_list)})")

    manifest.sort(key=lambda x: x["path"])
    with open(os.path.join(RAW_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"\nDONE! Scraped {ok_count}/{len(target_paths)} pages. Errors: {len(err_list)}")
    for e in err_list:
        print(f"   ERR {e['path']}: {e['error']}")

if __name__ == "__main__":
    main()
