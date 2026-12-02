#!/usr/bin/env python3
"""Add a blog post to this site.

Usage: python3 new_post.py YYYY-MM-DD slug "Title" "One-sentence excerpt" body.html

body.html holds the post body as HTML (<p>, <h2>, <ul>, <a> only).
Writes blog/<date>-<slug>.html, adds the post to the lists on index.html and
blog/index.html (newest first), and rebuilds feed.xml and sitemap.xml.
Run "python3 new_post.py --rebuild" to regenerate the lists, feed and sitemap only.
"""
import sys, os, re, html, datetime, glob

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = dict(l.split('=',1) for l in open(os.path.join(ROOT,'site.cfg')).read().split('\n') if '=' in l)
BASE = CFG['base_url'].rstrip('/') + '/'

COMMENTS = open(os.path.join(ROOT,'_comments.html')).read() if os.path.exists(os.path.join(ROOT,'_comments.html')) else ''

def head(root, title, desc):
    h = open(os.path.join(ROOT,'_head.html')).read().replace('{root}', root)
    h = re.sub(r'<title>.*?</title>', f'<title>{html.escape(title)}</title>', h)
    h = re.sub(r'<meta property="og:url" content="[^"]*">\n?', '', h)
    h = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{html.escape(title)}">', h)
    h = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{html.escape(desc)}">', h)
    return re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(desc)}">', h)

def item(date, href, title, excerpt, img=None):
    d = datetime.date.fromisoformat(date)
    if img:
        img = re.sub(r'/\d+px-', '/330px-', img, count=1) if 'wikimedia.org/wikipedia/commons/thumb/' in img else img  # small thumb for lists
        return (f'<article class="post-item has-thumb"><img class="pi-thumb" src="{html.escape(img)}" alt="" loading="lazy"><time datetime="{date}">{d.strftime("%b %-d, %Y")}</time>'
                f'<h3><a href="{href}">{html.escape(title)}</a></h3><p>{html.escape(excerpt)}</p></article>')
    return (f'<article class="post-item"><time datetime="{date}">{d.strftime("%b %-d, %Y")}</time>'
            f'<h3><a href="{href}">{html.escape(title)}</a></h3><p>{html.escape(excerpt)}</p></article>')

def read_post(path):
    """Pull date, title, excerpt and hero image out of a generated post page."""
    s = open(path).read()
    fname = os.path.basename(path)
    date = fname[:10]
    t = re.search(r'<h1>(.*?)</h1>', s, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', s)
    i = re.search(r'<figure class="ph hero"><img src="([^"]*)"', s)
    un = html.unescape
    return dict(date=date, fname=fname, title=un(t.group(1)) if t else fname,
                excerpt=un(d.group(1)) if d else '', img=un(i.group(1)) if i else None)

def all_posts():
    """Every post in blog/, newest first (file names start with YYYY-MM-DD)."""
    files = [p for p in glob.glob(os.path.join(ROOT,'blog','*.html')) if not p.endswith('index.html')]
    return [read_post(p) for p in sorted(files, key=os.path.basename, reverse=True)]

def write_list(path, prefix, posts, limit=None):
    """Rebuild the list between POSTS:START/END from the post files, so no post is ever dropped."""
    if limit: posts = posts[:limit]
    entries = [item(p['date'], prefix + p['fname'], p['title'], p['excerpt'], p['img']) for p in posts]
    s = open(path).read()
    m = re.search(r'(<!-- POSTS:START -->)(.*?)(<!-- POSTS:END -->)', s, re.S)
    s = s[:m.start()] + m.group(1) + '\n' + '\n'.join(entries) + '\n' + m.group(3) + s[m.end():]
    open(path, 'w').write(s)

def rfc822(date, fname=''):
    m = re.search(r'-(\d{2})(\d{2})\.html$', fname)  # sightings slugs end in HHMM (UTC)
    h, mi = (int(m.group(1)), int(m.group(2))) if m and int(m.group(1)) < 24 and int(m.group(2)) < 60 else (12, 0)
    d = datetime.datetime.fromisoformat(date).replace(hour=h, minute=mi, tzinfo=datetime.timezone.utc)
    return d.strftime('%a, %d %b %Y %H:%M:%S +0000')

def feed(posts, limit=30):
    """Write feed.xml (RSS 2.0) with the newest posts."""
    esc = html.escape
    items = ''.join(
        f'<item><title>{esc(p["title"])}</title><link>{BASE}blog/{p["fname"]}</link>'
        f'<guid isPermaLink="true">{BASE}blog/{p["fname"]}</guid><pubDate>{rfc822(p["date"], p["fname"])}</pubDate>'
        f'<description>{esc(p["excerpt"])}</description>'
        + (f'<enclosure url="{esc(p["img"])}" type="image/jpeg" length="0"/>' if p['img'] else '') +
        '</item>\n' for p in posts[:limit])
    last = rfc822(posts[0]['date'], posts[0]['fname']) if posts else ''
    out = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
           f'<title>{esc(CFG["site_name"])} | {esc(CFG["blog_name"])}</title><link>{BASE}blog/</link>'
           f'<atom:link href="{BASE}feed.xml" rel="self" type="application/rss+xml"/>'
           f'<description>Daily UAP, drone and cryptid sightings, rated for how verifiable they are.</description>'
           f'<language>en-us</language><lastBuildDate>{last}</lastBuildDate>\n' + items + '</channel></rss>\n')
    open(os.path.join(ROOT,'feed.xml'),'w').write(out)

def sightings_json():
    """Build map/sightings.json from _sightings-log.md (see the format note at the top of that file)."""
    import json
    path = os.path.join(ROOT, '_sightings-log.md')
    if not os.path.exists(path): return
    out = []
    for line in open(path).read().split('\n'):
        if not line.startswith('- '): continue
        f = [x.strip() for x in line[2:].split(' | ')]
        if len(f) < 3: continue
        f += [''] * (9 - len(f))
        date, title, src, rating, cat, ll, place, status, post = f[:9]
        lat = lon = None
        if ll:
            try: lat, lon = (round(float(v), 4) for v in ll.split(','))
            except ValueError: pass
        if post and not os.path.exists(os.path.join(ROOT, 'blog', post)): post = ''
        out.append(dict(date=date, title=title, source=src, rating=rating or None, category=cat or 'uap',
                        lat=lat, lon=lon, place=place, status=status or 'unresolved', post=post or None))
    out.sort(key=lambda x: x['date'], reverse=True)
    os.makedirs(os.path.join(ROOT, 'map'), exist_ok=True)
    open(os.path.join(ROOT, 'map', 'sightings.json'), 'w').write(json.dumps(out, ensure_ascii=False, indent=0))

def rebuild():
    posts = all_posts()
    write_list(os.path.join(ROOT,'index.html'), 'blog/', posts, limit=5)
    write_list(os.path.join(ROOT,'blog','index.html'), '', posts)
    feed(posts)
    sightings_json()
    sitemap()

def sitemap():
    urls = ['', 'is-it-a-ufo/', 'timeline/', 'evidence/', 'evidence/whistleblowers/', 'evidence/releases/', 'craft-types/', 'shop/', 'arcade/', 'blog/', 'map/', 'forum/', 'privacy.html', 'terms.html'] + sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT,'blog','*.html')) if not p.endswith('index.html'))
    open(os.path.join(ROOT,'sitemap.xml'),'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{BASE}{u}</loc></url>\n' for u in urls) + '</urlset>\n')

def main():
    if sys.argv[1:] == ['--rebuild']:
        rebuild(); print('rebuilt lists, feed and sitemap'); return
    date, slug, title, excerpt, body_file = sys.argv[1:6]
    # Optional IMAGE: image_url file_page_url "credit" "license"  (public domain or CC images from Wikimedia Commons)
    img = sys.argv[6:10] if len(sys.argv) >= 10 else None
    datetime.date.fromisoformat(date)
    assert re.fullmatch(r'[a-z0-9-]+', slug), 'slug: lowercase letters, digits, hyphens'
    body = open(body_file).read().strip()
    fname = f'{date}-{slug}.html'
    d = datetime.date.fromisoformat(date)
    page = (head('../', f'{title} | {CFG["site_name"]}', excerpt) +
      f'<div class="wrap post-page"><nav class="crumbs"><a href="../">{html.escape(CFG["site_name"])}</a> / <a href="./">{html.escape(CFG["blog_name"])}</a></nav>\n'
      f'<article class="post"><time datetime="{date}">{d.strftime("%b %-d, %Y")}</time><h1>{html.escape(title)}</h1>\n' + (f'<figure class="ph hero"><img src="{html.escape(img[0])}" alt="" loading="lazy"><figcaption>{html.escape(img[2])} · <a href="{html.escape(img[1])}" target="_blank" rel="noopener">{html.escape(img[3])}</a></figcaption></figure>\n' if img else '') + f'{body}\n</article>\n' +
      COMMENTS +
      f'<p class="back"><a href="./">More from the {html.escape(CFG["blog_name"].lower())}</a></p></div>\n'
      + open(os.path.join(ROOT,'_footer.html')).read().replace('{root}','../') + '</body>\n</html>\n')
    if img:
        page = re.sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{html.escape(img[0])}">', page)
        page = re.sub(r'<meta name="twitter:image" content="[^"]*">', f'<meta name="twitter:image" content="{html.escape(img[0])}">', page)
    open(os.path.join(ROOT,'blog',fname),'w').write(page)
    rebuild()
    print('added', fname)

if __name__ == '__main__': main()
