"""Title, search/share tags and visit counter for the <head> of every public page.

Texts come from book.json: "site" (addresses, name) and "seo" (benefit, description) of each page.
"""
import html


def head(site, path, name, seo):
    """path: page address inside the book ('' for the home page). name: page name, seo: its book.json texts."""
    e = lambda s: html.escape(str(s), quote=True)
    title = e(f'{name} – {seo["benefit"]}')
    desc, url = e(seo['description']), e(site['url'] + path)
    return f'''<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{e(site["name"])}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="twitter:card" content="summary">
<script data-goatcounter="{e(site["goatcounter"])}" async src="https://gc.zgo.at/count.js"></script>'''


def public_strings(site):
    """The only places where the owner's name may appear on the site (publish.py skips them in its privacy scan)."""
    return [site['home'], f'<meta property="og:site_name" content="{html.escape(site["name"], quote=True)}">']
