# Blog

The blog at **hopewinchester.org/blog/** is built from the files in this folder.
Nothing here is published directly: `build.py` turns the posts into web pages
inside `Hope Church Homepage Redesign/blog/`, which is what goes live.

## Adding a post

1. **Photos.** Save each photo (max 1600px wide) as both `.jpg` and `.webp` in
   `Hope Church Homepage Redesign/assets/blog/<slug>/`, named `cover`, `01`, `02` …
   Check every photo against the safeguarding policy first: no children, and
   nothing that could identify someone receiving support.
2. **Post file.** Copy an existing file in `posts/` to `posts/<slug>.json` and edit it:

   | Field | What it is |
   |---|---|
   | `slug` | The web address: `hope-beyond-debt` → hopewinchester.org/blog/hope-beyond-debt |
   | `title` | Post title |
   | `date` | `YYYY-MM-DD` |
   | `author` | Writer's name |
   | `category` | `city`, `nations` or `disciples` (our pillars) |
   | `excerpt` | One or two sentences for cards, search and link previews |
   | `cover` | `{"src": "assets/blog/<slug>/cover", "w": …, "h": …, "alt": "…"}`, or `null` for the logo tile |
   | `body` | A list of blocks (below) |
   | `draft` | Optional. `true` keeps the post off the site |

   Body blocks:
   - `{"type": "html", "html": "<p>…</p><h3>…</h3>"}`: text. Paragraphs, headings, links, bold, italics, lists and quotes are kept; anything else is stripped.
   - `{"type": "img", "src": "assets/blog/<slug>/01", "w": 1600, "h": 900, "alt": "…", "caption": "…"}`
   - `{"type": "video", "youtube": "<video id>", "title": "…"}`
   - `{"type": "hr"}`: a dividing line
3. **Build:** `python3 blog-src/build.py` (needs Python 3 with `beautifulsoup4`).
   This writes the post page, refreshes the blog home page, and adds the post to
   site search and the sitemap.
4. **Publish:** commit and push to `main`. The site redeploys in about a minute.

The header, menu and footer are copied from `partners.html` on every build, so
changes to the site navigation flow through to the blog automatically. Styles
are in `Hope Church Homepage Redesign/blog/blog.css`.

## Moved from Squarespace (December 2026)

The 11 posts were copied from hopeinactionwinchester.squarespace.com. Each post
file keeps its old address in `old_url`. Set these redirects in Squarespace
(Settings → Developer tools → URL mappings) so old links keep working:

```
/blog -> https://hopewinchester.org/blog/ 301
/blog/cap -> https://hopewinchester.org/blog/hope-beyond-debt 301
/blog/compassion -> https://hopewinchester.org/blog/changing-a-childs-story 301
/blog/anc -> https://hopewinchester.org/blog/five-years-of-all-nations-cafe 301
/blog/the-ark -> https://hopewinchester.org/blog/inside-the-ark 301
/blog/street-pastors -> https://hopewinchester.org/blog/six-years-on-the-streets 301
/blog/leaders-conf -> https://hopewinchester.org/blog/multiplying-leaders 301
/blog/wpcc -> https://hopewinchester.org/blog/support-without-judgement 301
/blog/hope-street-cafe-interview -> https://hopewinchester.org/blog/more-than-soup 301
/blog/a-church-on-wheels -> https://hopewinchester.org/blog/the-gospel-on-wheels 301
/blog/strenchtneing-the-church-beyond-these-walls -> https://hopewinchester.org/blog/strengthening-the-church 301
/blog/why-community-groups-matter -> https://hopewinchester.org/blog/living-life-together 301
/blog/category/Hope+For+The+City -> https://hopewinchester.org/blog/?theme=city 301
/blog/category/Hope+For+The+Nations -> https://hopewinchester.org/blog/?theme=nations 301
/blog/category/Hope+For+Disciples -> https://hopewinchester.org/blog/?theme=disciples 301
/home -> https://hopewinchester.org/blog/ 301
/ -> https://hopewinchester.org/blog/ 301
```

Redirects only work while the Squarespace plan is active.
