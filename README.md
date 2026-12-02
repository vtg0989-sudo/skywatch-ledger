# Daily post routine
Each site folder has new_post.py. To add a post:
python3 new_post.py YYYY-MM-DD slug "Title" "Excerpt" body.html
Lists, feed.xml and sitemap.xml are rebuilt from blog/*.html on every post; run `python3 new_post.py --rebuild` to regenerate them alone.
Add an image to every post: put four more arguments after body.html: the 960px Wikimedia Commons thumbnail URL, the Commons File: page URL, "credit" and "license" (public domain or CC BY / CC BY-SA only). It becomes the post's header image, its social preview and its thumbnail in the lists.
To add images to older posts: python3 add_images.py images.json (see the note at the top of add_images.py).
Body HTML: <p>, <h2>, <ul>/<li>, <strong>, <a> only. Cite sources with links.
