#!/usr/bin/env python3
"""Build the Hope Church Winchester blog.

Reads every post in blog-src/posts/*.json and writes:
  Hope Church Homepage Redesign/blog/index.html        (the blog home, /blog/)
  Hope Church Homepage Redesign/blog/<slug>.html       (one page per post, /blog/<slug>)
and refreshes the blog entries in search-index.json and sitemap.xml.

The site header, mobile menu and footer are copied from partners.html at build
time, so the blog always matches the rest of the site. Run it after adding or
editing a post:

    python3 blog-src/build.py

See blog-src/README.md for how to add a post.
"""
import datetime
import glob
import html
import json
import math
import os
import re
import sys

from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "Hope Church Homepage Redesign")
POSTS_DIR = os.path.join(ROOT, "blog-src", "posts")
OUT_DIR = os.path.join(SITE, "blog")
DOMAIN = "https://hopewinchester.org"

CATEGORIES = {
    "city": {"label": "Hope for the City", "short": "City"},
    "nations": {"label": "Hope for the Nations", "short": "Nations"},
    "disciples": {"label": "Hope for Disciples", "short": "Disciples"},
}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def esc(s):
    return html.escape(s or "", quote=True)


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


# --------------------------------------------------------------------------
# Site chrome, lifted from an existing page so it never drifts.
# --------------------------------------------------------------------------
def load_chrome():
    s = open(os.path.join(SITE, "partners.html"), encoding="utf-8").read()
    head = s[: s.index("<title>")]
    body_start = s.index("<body>") + len("<body>")
    top = s.index('<div id="top"></div>')
    nav = s[body_start:top] + '<div id="top"></div>'
    footer = s[s.index("<footer"):]
    # The nav lives in every page; point its Blog link at the new blog.
    nav = re.sub(r'<a href="https://hopeinactionwinchester\.squarespace\.com/blog"[^>]*>Blog</a>',
                 '<a href="blog/">Blog</a>', nav)
    footer = re.sub(r'<a href="https://hopeinactionwinchester\.squarespace\.com/blog"([^>]*?) target="_blank" rel="noopener noreferrer"',
                    r'<a href="blog/"\1', footer)
    assets = '\n'.join(re.findall(r'<link rel="stylesheet" href="(?:site|nav-dd)\.css[^>]*>|<script src="(?:site|nav-dd)\.js[^>]*></script>', s))
    return head, nav, footer, assets


def page(head, nav, footer, assets, *, title, description, canonical, image, body, og_type="website", extra_head=""):
    full_title = f"{title} | Hope Church Winchester"
    seo = f"""<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
{assets}
<link rel="stylesheet" href="blog/blog.css?v=3">
<!-- SEO -->
<link rel="canonical" href="{esc(canonical)}">
<meta name="theme-color" content="#0D1B3E">
<meta name="robots" content="index, follow">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Hope Church Winchester">
<meta property="og:locale" content="en_GB">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(full_title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(image)}">
{extra_head}<!-- /SEO -->
</head>
<body>"""
    # Blog pages live in /blog/, so every relative link (fonts, images, scripts,
    # nav) must resolve from the site root. <base> has to come before any URL.
    head = head.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/">', 1)
    assert '<base href="/">' in head
    return head + seo + nav + body + footer


# --------------------------------------------------------------------------
# Post content
# --------------------------------------------------------------------------
HEADING_MAP = {"h1": "h2", "h2": "h2", "h3": "h2", "h4": "h3", "h5": "h3", "h6": "h3"}
ALLOWED = {"p", "h2", "h3", "a", "em", "strong", "ul", "ol", "li", "blockquote", "br"}


def clean_html(fragment):
    soup = BeautifulSoup(fragment, "html.parser")
    for tag in soup.find_all(True):
        if tag.name in HEADING_MAP:
            tag.name = HEADING_MAP[tag.name]
        if tag.name not in ALLOWED:
            tag.unwrap()
            continue
        href = tag.get("href") if tag.name == "a" else None
        tag.attrs = {}
        if href:
            href = href.strip().rstrip("?")
            tag["href"] = href
            if href.startswith("http") and "hopewinchester.org" not in href:
                tag["target"] = "_blank"
                tag["rel"] = "noopener noreferrer"
    out = str(soup)
    out = re.sub(r"<p>\s*(<br/?>\s*)*</p>", "", out)
    out = out.replace("<br/>", "<br>")
    return out.strip()


def picture(src, alt, w, h, cls="", eager=False):
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ""
    return (f'<picture{c}><source type="image/webp" srcset="{src}.webp">'
            f'<img src="{src}.jpg" alt="{esc(alt)}" width="{w}" height="{h}" {load} decoding="async"></picture>')


def render_body(post):
    parts = []
    for b in post["body"]:
        t = b["type"]
        if t == "html":
            parts.append(clean_html(b["html"]))
        elif t == "img":
            alt = b.get("alt") or f"Photo from ‘{post['title']}’"
            cap = f'<figcaption>{esc(b["caption"])}</figcaption>' if b.get("caption") else ""
            parts.append(f'<figure>{picture(b["src"], alt, b["w"], b["h"])}{cap}</figure>')
        elif t == "video":
            title = b.get("title") or "Video"
            parts.append(
                f'<figure class="bl-video"><iframe src="https://www.youtube-nocookie.com/embed/{esc(b["youtube"])}" '
                f'title="{esc(title)}" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
                f'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></figure>')
        elif t == "hr":
            parts.append("<hr>")
    return "\n".join(parts)


def word_count(post):
    txt = " ".join(BeautifulSoup(b["html"], "html.parser").get_text(" ") for b in post["body"] if b["type"] == "html")
    return len(txt.split())


def read_time(post):
    return max(1, math.ceil(word_count(post) / 230))


def plain_text(post):
    return " ".join(BeautifulSoup(b["html"], "html.parser").get_text(" ", strip=True)
                    for b in post["body"] if b["type"] == "html")


# --------------------------------------------------------------------------
# Cards
# --------------------------------------------------------------------------
def card_media(post, eager=False):
    c = post.get("cover")
    if c:
        return picture(c["src"], c.get("alt") or "", c["w"], c["h"], cls="bl-card-img", eager=eager)
    # No photo yet: a branded tile with the logo, so the grid still looks complete.
    return (f'<div class="bl-card-img bl-card-fallback" aria-hidden="true">'
            f'<img src="assets/logo-white.png" alt="" width="160" height="32" loading="lazy"></div>')


def card(post, featured=False, eager=False):
    cat = CATEGORIES[post["category"]]
    cls = "bl-card bl-card-featured lift" if featured else "bl-card lift"
    excerpt = f'<p class="bl-card-excerpt">{esc(post["excerpt"])}</p>' if post.get("excerpt") else ""
    return f"""<a class="{cls}" href="blog/{post['slug']}" data-cat="{post['category']}">
  <div class="bl-card-media">{card_media(post, eager)}</div>
  <div class="bl-card-body">
    <div class="bl-eyebrow bl-cat-{post['category']}">{cat['label']}</div>
    <h3 class="bl-card-title">{esc(post['title'])}</h3>
    {excerpt}
    <div class="bl-meta">{esc(post['author'])} &middot; {nice_date(post['date'])}</div>
  </div>
</a>"""


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def build_index(posts, chrome):
    head, nav, footer, assets = chrome
    featured, rest = posts[0], posts[1:]
    chips = ['<button type="button" class="bl-chip" data-filter="all" aria-pressed="true">All stories</button>']
    for key, c in CATEGORIES.items():
        if any(p["category"] == key for p in posts):
            chips.append(f'<button type="button" class="bl-chip" data-filter="{key}" aria-pressed="false">{c["label"]}</button>')
    hero = "assets/blog/hero"
    body = f"""<section class="bl-hero" data-hero>
  <div class="bl-hero-bg" data-hero-bg="" style="background-image: url('{hero}.jpg'); background-image: image-set(url('{hero}.webp') type('image/webp'), url('{hero}.jpg') type('image/jpeg'));"></div>
  <div class="bl-hero-shade" aria-hidden="true"></div>
  <div class="bl-wrap">
    <div class="bl-kicker">Stories from Hope</div>
    <h1 class="bl-h1">Hope in<br><span>action.</span></h1>
    <p class="bl-lede">Stories of faith, friendship and practical love from Hope Church, across Winchester, the UK and around the world.</p>
  </div>
</section>
<section class="bl-section">
  <div class="bl-wrap">
    <div class="bl-chips" role="group" aria-label="Filter stories by theme">{''.join(chips)}</div>
    <div class="bl-featured" data-cat="{featured['category']}">{card(featured, featured=True, eager=True)}</div>
    <div class="bl-grid" data-bloglist>
{chr(10).join(card(p) for p in rest)}
    </div>
    <p class="bl-empty" hidden>No stories in this theme yet.</p>
  </div>
</section>
<script>
(function () {{
  var chips = document.querySelectorAll(".bl-chip");
  var items = document.querySelectorAll(".bl-featured, .bl-grid > .bl-card");
  var empty = document.querySelector(".bl-empty");
  function apply(f) {{
    var shown = 0;
    items.forEach(function (el) {{
      var on = f === "all" || el.getAttribute("data-cat") === f;
      el.hidden = !on; if (on) shown++;
    }});
    chips.forEach(function (c) {{ c.setAttribute("aria-pressed", c.getAttribute("data-filter") === f ? "true" : "false"); }});
    if (empty) empty.hidden = shown > 0;
  }}
  chips.forEach(function (c) {{
    c.addEventListener("click", function () {{
      var f = c.getAttribute("data-filter");
      apply(f);
      try {{ history.replaceState(null, "", f === "all" ? "blog/" : "blog/?theme=" + f); }} catch (e) {{}}
    }});
  }});
  var m = /[?&]theme=(city|nations|disciples)/.exec(location.search);
  if (m) apply(m[1]);
}})();
</script>
"""
    img = featured.get("cover") or next((p["cover"] for p in posts if p.get("cover")), None)
    return page(head, nav, footer, assets,
                title="Blog",
                description="Stories of faith, friendship and practical love from Hope Church Winchester, in our city, our nation and around the world.",
                canonical=f"{DOMAIN}/blog/",
                image=f"{DOMAIN}/{img['src']}.jpg" if img else f"{DOMAIN}/assets/logo-white.png",
                body=body)


def build_post(post, posts, chrome):
    head, nav, footer, assets = chrome
    cat = CATEGORIES[post["category"]]
    others = [p for p in posts if p["slug"] != post["slug"]]
    more = [p for p in others if p["category"] == post["category"]][:3]
    more += [p for p in others if p not in more][: 3 - len(more)]
    cover = post.get("cover")
    cover_html = f'<div class="bl-cover">{picture(cover["src"], cover.get("alt") or "", cover["w"], cover["h"], eager=True)}</div>' if cover else ""
    body = f"""<section class="bl-post-head" data-hero>
  <div class="bl-wrap bl-narrow">
    <a class="bl-back" href="blog/">&larr; All stories</a>
    <a class="bl-eyebrow bl-on-dark" href="blog/?theme={post['category']}">{cat['label']}</a>
    <h1 class="bl-post-title">{esc(post['title'])}</h1>
    <div class="bl-post-meta">By {esc(post['author'])} &middot; <time datetime="{post['date']}">{nice_date(post['date'])}</time> &middot; {read_time(post)} min read</div>
  </div>
</section>
<article class="bl-article{' bl-has-cover' if cover else ''}">
  {cover_html}
  <div class="bl-prose">
{render_body(post)}
  </div>
</article>
<section class="bl-more">
  <div class="bl-wrap">
    <div class="bl-more-head"><h2>More stories</h2><a href="blog/">See all stories &rarr;</a></div>
    <div class="bl-grid">
{chr(10).join(card(p) for p in more)}
    </div>
  </div>
</section>
"""
    ld = {
        "@context": "https://schema.org", "@type": "BlogPosting",
        "headline": post["title"], "datePublished": post["date"],
        "author": {"@type": "Person", "name": post["author"]},
        "publisher": {"@type": "Organization", "name": "Hope Church Winchester"},
        "mainEntityOfPage": f"{DOMAIN}/blog/{post['slug']}",
    }
    if cover:
        ld["image"] = f"{DOMAIN}/{cover['src']}.jpg"
    extra = f'<meta property="article:published_time" content="{post["date"]}">\n' \
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
    img = cover or next((p["cover"] for p in posts if p.get("cover")), None)
    return page(head, nav, footer, assets,
                title=post["title"],
                description=post.get("excerpt") or post["title"],
                canonical=f"{DOMAIN}/blog/{post['slug']}",
                image=f"{DOMAIN}/{img['src']}.jpg" if img else f"{DOMAIN}/assets/logo-white.png",
                body=body, og_type="article", extra_head=extra)


# --------------------------------------------------------------------------
# Search index + sitemap
# --------------------------------------------------------------------------
def update_search(posts):
    path = os.path.join(SITE, "search-index.json")
    raw = open(path, encoding="utf-8").read()
    data = json.loads(raw)
    data = [e for e in data if not str(e.get("url", "")).startswith("/blog")]
    data.append({
        "url": "/blog/", "title": "Blog | Hope Church Winchester",
        "description": "Stories of faith, friendship and practical love from Hope Church Winchester.",
        "headings": ["Hope in action"] + [p["title"] for p in posts],
        "content": "Blog stories " + " ".join(f"{p['title']} {p.get('excerpt', '')}" for p in posts),
    })
    for p in posts:
        data.append({
            "url": f"/blog/{p['slug']}", "title": f"{p['title']} | Hope Church Winchester",
            "description": p.get("excerpt", ""),
            "headings": [p["title"], CATEGORIES[p["category"]]["label"], p["author"]],
            "content": plain_text(p),
        })
    open(path, "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=2) + ("\n" if raw.endswith("\n") else ""))


def update_sitemap(posts):
    path = os.path.join(SITE, "sitemap.xml")
    if not os.path.exists(path):
        return
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"\s*<url>\s*<loc>[^<]*/blog/[^<]*</loc>.*?</url>", "", s, flags=re.S)
    base = re.search(r"<loc>(https?://[^/<]+)", s)
    base = base.group(1) if base else DOMAIN
    entries = [f"  <url>\n    <loc>{base}/blog/</loc>\n    <lastmod>{posts[0]['date']}</lastmod>\n  </url>"]
    for p in posts:
        entries.append(f"  <url>\n    <loc>{base}/blog/{p['slug']}</loc>\n    <lastmod>{p['date']}</lastmod>\n  </url>")
    s = s.replace("</urlset>", "\n".join(entries) + "\n</urlset>")
    open(path, "w", encoding="utf-8").write(s)


def main():
    posts = [json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(POSTS_DIR, "*.json"))]
    posts = [p for p in posts if not p.get("draft")]
    posts.sort(key=lambda p: p["date"], reverse=True)
    for p in posts:
        assert p["category"] in CATEGORIES, f"{p['slug']}: unknown category {p['category']}"
        datetime.date.fromisoformat(p["date"])
    chrome = load_chrome()
    os.makedirs(OUT_DIR, exist_ok=True)
    keep = {"index.html", "blog.css"}
    for p in posts:
        keep.add(p["slug"] + ".html")
        open(os.path.join(OUT_DIR, p["slug"] + ".html"), "w", encoding="utf-8").write(build_post(p, posts, chrome))
    open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8").write(build_index(posts, chrome))
    for f in os.listdir(OUT_DIR):
        if f.endswith(".html") and f not in keep:
            os.remove(os.path.join(OUT_DIR, f))
            print("removed old page", f)
    update_search(posts)
    update_sitemap(posts)
    print(f"Built blog: {len(posts)} posts")


if __name__ == "__main__":
    sys.exit(main())
