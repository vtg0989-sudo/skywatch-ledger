# Daily post routine
Each site folder has new_post.py. To add a post:
python3 new_post.py YYYY-MM-DD slug "Title" "Excerpt" body.html
Lists, feed.xml and sitemap.xml are rebuilt from blog/*.html on every post; run `python3 new_post.py --rebuild` to regenerate them alone.
Body HTML: <p>, <h2>, <ul>/<li>, <strong>, <a> only. Cite sources with links.
