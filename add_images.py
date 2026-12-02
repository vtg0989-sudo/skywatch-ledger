#!/usr/bin/env python3
"""Add a hero image to existing posts that don't have one, then rebuild the lists.

Usage: python3 add_images.py images.json

images.json maps a post file name in blog/ to a Wikimedia Commons image:
  {"2026-11-29-sightings-2026-11-29-0005.html":
     {"file": "Exact_Commons_file_name.jpg", "credit": "Author", "license": "CC BY-SA 4.0",
      "alt": "Short description of what the image shows", "note": "Illustration"}}
"note" is optional and is added to the caption (use it for illustrations or stand-in photos).
"width" is optional (default 960). Wikimedia only serves standard sizes (330, 500, 960, 1280), and 960 also works for a 960px original.
The image is hotlinked at 960px from Wikimedia, the same way the rest of the site does it,
and list thumbnails use the 330px version. Posts that already have a hero image are skipped.
"""
import sys, os, re, json, html, hashlib, urllib.parse
import new_post

ROOT = os.path.dirname(os.path.abspath(__file__))

def commons_urls(fname, width=960):
    fname = fname.replace(' ', '_')
    h = hashlib.md5(fname.encode('utf-8')).hexdigest()
    q = urllib.parse.quote(fname)
    thumb = f'https://thumb.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{width}px-{q}'
    if fname.lower().endswith('.tif') or fname.lower().endswith('.tiff'):
        thumb += '.jpg'
    page = 'https://commons.wikimedia.org/wiki/File:' + urllib.parse.quote(fname, safe='(),')
    return thumb, page

def add(path, spec):
    s = open(path).read()
    if '<figure class="ph hero">' in s:
        return False
    img, page = commons_urls(spec['file'], spec.get('width', 960))
    e = html.escape
    credit = spec['credit'] + (f' ({spec["note"]})' if spec.get('note') else '')
    fig = (f'<figure class="ph hero"><img src="{e(img)}" alt="{e(spec["alt"])}" loading="lazy">'
           f'<figcaption>{e(credit)} · <a href="{e(page)}" target="_blank" rel="noopener">{e(spec["license"])}</a></figcaption></figure>\n')
    s, n = re.subn(r'(<h1>.*?</h1>\n)', lambda m: m.group(1) + fig, s, count=1, flags=re.S)
    assert n == 1, f'no <h1> in {path}'
    s = re.sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{e(img)}">', s)
    s = re.sub(r'<meta name="twitter:image" content="[^"]*">', f'<meta name="twitter:image" content="{e(img)}">', s)
    open(path, 'w').write(s)
    return True

def main():
    specs = json.load(open(sys.argv[1]))
    for fname, spec in specs.items():
        path = os.path.join(ROOT, 'blog', fname)
        print(('added  ' if add(path, spec) else 'skipped') + ' ' + fname)
    new_post.rebuild()
    print('rebuilt lists, feed and sitemap')

if __name__ == '__main__':
    main()
