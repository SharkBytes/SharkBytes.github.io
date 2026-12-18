"""Render the repo-root index.md, wiki/index.md and journals/*.md into combined-site/.

Runs alongside the properdocs build in the deploy workflow so the plain
hub pages get served next to the generated wiki subsites instead of being
overwritten by them.

Each Markdown file may start with simple front matter:

    ---
    title: Page title
    description: One sentence for search results and link previews.
    layout: home            # optional; "home" renders the hero
    cascade: line | line    # home only; the stepped lines under the name
    photo: /images/x.jpg    # home only; a square portrait shown as a circle
    photo_alt: Description  # home only; alt text for the portrait
    ---

Without front matter, the title comes from the page's first heading.
"""

import html
import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
OUTPUT = ROOT / "combined-site"
SITE_URL = "https://sharkbytes.github.io"
SITE_NAME = "Keith Shark"
DEFAULT_DESCRIPTION = (
    "Projects and build journals from Keith Shark's Cascade CMS internship "
    "at the College of Southern Idaho."
)

NAV = [
    ("Projects", "/#projects"),
    ("Docs", "/wiki/"),
    ("AI transcripts", "/ai-usage/"),
    ("GitHub", "https://github.com/SharkBytes"),
]

STYLE = """
:root {
  --paper: #f7f9fb;
  --surface: #ffffff;
  --ink: #13233a;
  --muted: #4b5a6e;
  --line: #d6dee8;
  --current: #0b6a88;
  --current-strong: #084f66;
  --pool: #e3f0f5;
  --display: "Bricolage Grotesque", "Segoe UI", system-ui, sans-serif;
  --text: "Source Serif 4", Georgia, "Times New Roman", serif;
  --measure: 40rem;
  color-scheme: light dark;
}
@media (prefers-color-scheme: dark) {
  :root {
    --paper: #0e1826;
    --surface: #142235;
    --ink: #e4ecf4;
    --muted: #a3b2c4;
    --line: #2a3b52;
    --current: #6cc3df;
    --current-strong: #9ad8ec;
    --pool: #16304a;
  }
}
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font: 400 1.125rem/1.65 var(--text);
  font-optical-sizing: auto;
}
a { color: var(--current); text-underline-offset: 0.18em; text-decoration-thickness: 1px; }
a:hover { color: var(--current-strong); text-decoration-thickness: 2px; }
:focus-visible { outline: 3px solid var(--current); outline-offset: 3px; border-radius: 2px; }

.skip { position: absolute; left: 1rem; top: -3rem; padding: 0.5rem 0.9rem; background: var(--ink); color: var(--paper); z-index: 10; font-family: var(--display); }
.skip:focus { top: 1rem; }

.bar {
  display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between;
  gap: 0.5rem 1.5rem;
  max-width: 64rem; margin: 0 auto; padding: 1.25rem 1rem;
  font-family: var(--display); font-size: 1rem;
}
.bar .mark { font-weight: 700; color: var(--ink); text-decoration: none; letter-spacing: -0.01em; }
.bar ul { display: flex; flex-wrap: wrap; gap: 0.25rem 1.25rem; margin: 0; padding: 0; list-style: none; }
.bar a { text-decoration: none; }
.bar li + li { margin-top: 0; }
.bar ul a { color: var(--muted); }
.bar ul a:hover, .bar ul a[aria-current] { color: var(--ink); text-decoration: underline; text-decoration-color: var(--current); text-decoration-thickness: 2px; }

main { max-width: 64rem; margin: 0 auto; padding: 0 1rem 4rem; }
.prose { max-width: var(--measure); }

h1, h2, h3, h4 { font-family: var(--display); line-height: 1.15; letter-spacing: -0.015em; font-weight: 650; }
h1 { font-size: clamp(2.1rem, 5.5vw, 3.2rem); margin: 2rem 0 1.25rem; font-weight: 750; }
h2 { font-size: clamp(1.45rem, 3vw, 1.85rem); margin: 3rem 0 1rem; }
h3 { font-size: 1.25rem; margin: 2rem 0 0.75rem; }
p, ul, ol { margin: 0 0 1.15rem; }
li + li { margin-top: 0.35rem; }
code { font-size: 0.88em; background: var(--pool); padding: 0.1em 0.35em; border-radius: 4px; overflow-wrap: anywhere; }
pre { background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 1rem; overflow-x: auto; font-size: 0.9rem; line-height: 1.5; }
pre code { background: none; padding: 0; }
blockquote { margin: 1.5rem 0; padding: 0.25rem 0 0.25rem 1.25rem; border-left: 3px solid var(--current); color: var(--muted); }
hr { border: 0; border-top: 1px solid var(--line); margin: 3rem 0; }

/* Generic tables (journals, wiki registry) */
.table-wrap { overflow-x: auto; margin: 0 0 1.5rem; }
table { border-collapse: collapse; width: 100%; font-size: 1rem; }
th, td { text-align: left; vertical-align: top; padding: 0.75rem 1rem 0.75rem 0; border-bottom: 1px solid var(--line); }
th { font-family: var(--display); font-weight: 600; font-size: 0.95rem; color: var(--muted); border-bottom: 2px solid var(--ink); }

/* Home hero: the name, then a short cascade of facts stepping down */
.hero { padding: clamp(2rem, 8vw, 5.5rem) 0 1rem; }
.hero h1 {
  margin: 0 0 1.75rem;
  font-size: clamp(3.1rem, 12vw, 7.25rem);
  font-weight: 800;
  font-stretch: 80%;
  font-variation-settings: "wdth" 80;
  letter-spacing: -0.035em;
  line-height: 0.92;
}
.cascade { margin: 0 0 2.75rem; padding: 0; list-style: none; font-family: var(--display); font-size: clamp(1.05rem, 2.4vw, 1.35rem); line-height: 1.3; }
.cascade li {
  margin: 0 0 0 calc(var(--step) * clamp(1rem, 4.5vw, 3.25rem));
  padding: 0.55rem 0 0.55rem 1rem;
  border-left: 3px solid var(--current);
  color: var(--muted);
}
.cascade li:last-child { color: var(--ink); font-weight: 600; }
.cascade li + li { margin-top: 0; }
/* Home portrait: a plain circle beside the name; above it on narrow screens */
.hero.has-photo {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  grid-template-areas: "name photo" "cascade photo";
  column-gap: clamp(1.5rem, 5vw, 4rem);
  align-items: start;
}
.hero.has-photo h1 { grid-area: name; }
.hero.has-photo .cascade { grid-area: cascade; }
.portrait {
  grid-area: photo;
  display: block;
  width: clamp(11rem, 22vw, 15rem);
  height: auto;
  aspect-ratio: 1;
  object-fit: cover;
  border-radius: 50%;
  border: 0;
  margin-top: 0.5rem;
}
@media (max-width: 640px) {
  .hero.has-photo { grid-template-columns: minmax(0, 1fr); grid-template-areas: "photo" "name" "cascade"; }
  .portrait { width: 8.5rem; margin: 0 0 1.5rem; }
}
.lead { font-size: clamp(1.15rem, 2.2vw, 1.3rem); line-height: 1.6; }

@media (prefers-reduced-motion: no-preference) {
  .cascade li { animation: drop 520ms cubic-bezier(.2,.7,.2,1) both; animation-delay: calc(120ms + var(--step) * 140ms); }
  @keyframes drop { from { opacity: 0; transform: translateY(-0.6rem); } }
}

/* Home projects table */
.home .prose { max-width: 58rem; }
.home .prose > :not(.table-wrap) { max-width: var(--measure); }
.home .table-wrap { overflow: visible; }
.home table { font-size: 1rem; }
.home td { padding: 1.25rem 1.25rem 1.25rem 0; }
.home td:first-child { width: 42%; color: var(--muted); }
.home td:first-child strong { display: block; color: var(--ink); font-family: var(--display); font-size: 1.15rem; font-weight: 650; margin-bottom: 0.25rem; }
.home td:not(:first-child) { font-family: var(--display); font-size: 0.98rem; color: var(--muted); }
.home tbody tr:hover { background: linear-gradient(90deg, var(--pool), transparent 85%); }
@media (max-width: 760px) {
  .home thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  .home table, .home tbody, .home tr, .home td { display: block; width: auto; }
  .home tr { padding: 1.25rem 0; border-bottom: 1px solid var(--line); }
  .home td, .home td:first-child { width: auto; border: 0; padding: 0.2rem 0; }
  .home td:first-child { padding-bottom: 0.6rem; }
  .home tbody tr:hover { background: none; }
}

/* Journals */
.meta { font-family: var(--display); color: var(--muted); font-size: 1rem; margin: -0.5rem 0 2rem; }
.toc { font-family: var(--display); font-size: 1rem; background: var(--surface); border: 1px solid var(--line); border-left: 3px solid var(--current); border-radius: 0 6px 6px 0; padding: 1rem 1.25rem; margin: 0 0 2.5rem; }
.toc h2 { font-size: 1rem; margin: 0 0 0.5rem; color: var(--muted); }
.toc ul { margin: 0; padding: 0; list-style: none; }
.article p { hyphens: auto; }

footer { max-width: 64rem; margin: 0 auto; padding: 2rem 1rem 3rem; border-top: 1px solid var(--line); font-family: var(--display); font-size: 0.95rem; color: var(--muted); }
footer p { margin: 0; }
"""

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{site_name}">
<link rel="canonical" href="{url}">{head_extra}
<link rel="icon" type="image/gif" sizes="16x16" href="/fav16x16.gif">
<link rel="icon" type="image/gif" sizes="32x32" href="/fav32x32.gif">
<link rel="icon" type="image/gif" sizes="48x48" href="/fav48x48.gif">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,400..800&amp;family=Source+Serif+4:ital,opsz,wght@0,8..60,400..700;1,8..60,400&amp;display=swap">
<style>{style}</style>
</head>
<body class="{layout}">
<a class="skip" href="#content">Skip to content</a>
<header class="bar">
  <a class="mark" href="/">{site_name}</a>
  <nav aria-label="Site"><ul>{nav}</ul></nav>
</header>
<main id="content">
{body}
</main>
<footer>
  <p>Built from Markdown in <a href="https://github.com/SharkBytes/SharkBytes.github.io">SharkBytes.github.io</a>.</p>
</footer>
</body>
</html>
"""

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
FIRST_H1 = re.compile(r"^#\s+(.+?)\s*#*\s*$", re.M)


def split_front_matter(text: str) -> tuple[dict, str]:
    match = FRONT_MATTER.match(text)
    if not match:
        return {}, text
    meta = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip():
            meta[key.strip().lower()] = value.strip()
    return meta, text[match.end():]


def wrap_tables(body: str) -> str:
    return body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")


def nav_html(current: str) -> str:
    items = []
    for label, href in NAV:
        here = ' aria-current="page"' if href == current else ""
        items.append(f'<li><a href="{href}"{here}>{html.escape(label)}</a></li>')
    return "".join(items)


def toc_html(tokens: list) -> str:
    """A contents box for long pages: one link per second-level heading."""
    h2s = [t for top in tokens for t in ([top] if top["level"] == 2 else top.get("children", [])) if t["level"] == 2]
    if len(h2s) < 3:
        return ""
    links = "".join(f'<li><a href="#{t["id"]}">{t["name"]}</a></li>' for t in h2s)
    return f'<nav class="toc" aria-labelledby="toc-title"><h2 id="toc-title">Contents</h2><ul>{links}</ul></nav>'


def render(md_path: Path, out_path: Path, url_path: str, fallback_title: str, kind: str = "page") -> None:
    meta, text = split_front_matter(md_path.read_text(encoding="utf-8"))
    layout = meta.get("layout", kind)
    head_extra = ""

    heading_match = FIRST_H1.search(text)
    heading = heading_match.group(1) if heading_match else None
    title = meta.get("title") or heading or fallback_title

    md = markdown.Markdown(extensions=["tables", "toc", "sane_lists"])
    if layout == "home" and heading_match:
        # The hero renders the name itself, so drop the Markdown H1.
        text = text[: heading_match.start()] + text[heading_match.end():]
    body = wrap_tables(md.convert(text))

    if layout == "home":
        steps = [s.strip() for s in meta.get("cascade", "").split("|") if s.strip()]
        cascade = "".join(f'<li style="--step:{i}">{html.escape(s)}</li>' for i, s in enumerate(steps))
        # The first paragraph after the hero is the intro; give it lead styling.
        body = body.replace("<p>", '<p class="lead">', 1)
        photo = meta.get("photo", "")
        hero_class = "hero has-photo" if photo else "hero"
        hero = f'<section class="{hero_class}" aria-labelledby="name"><h1 id="name">{html.escape(heading or title)}</h1>'
        if cascade:
            hero += f'<ul class="cascade" aria-label="About">{cascade}</ul>'
        if photo:
            small = photo.replace("-640.", "-320.")
            srcset = f' srcset="{html.escape(small)} 320w, {html.escape(photo)} 640w" sizes="(max-width: 640px) 8.5rem, 15rem"' if small != photo else ""
            hero += (f'<img class="portrait" src="{html.escape(photo)}"{srcset} width="640" height="640"'
                     f' alt="{html.escape(meta.get("photo_alt", ""))}" fetchpriority="high">')
            head_extra = f'\n<meta property="og:image" content="{html.escape(SITE_URL + photo)}">'
        hero += "</section>"
        body = f'{hero}<div class="prose">{body}</div>'
    elif layout == "journal":
        toc = toc_html(md.toc_tokens)
        if toc:
            body = body.replace("</h1>", f"</h1>\n{toc}", 1)
        body = f'<article class="prose article">{body}</article>'
    else:
        body = f'<div class="prose">{body}</div>'

    page_title = title if title == SITE_NAME else f"{title} | {SITE_NAME}"
    current = "/" if url_path == "/" else ("/wiki/" if url_path.startswith("/wiki") else "")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        TEMPLATE.format(
            title=html.escape(page_title),
            description=html.escape(meta.get("description", DEFAULT_DESCRIPTION)),
            og_type="article" if layout == "journal" else "website",
            url=html.escape(SITE_URL + url_path),
            site_name=html.escape(SITE_NAME),
            style=STYLE,
            layout=html.escape(layout),
            nav=nav_html(current),
            body=body,
            head_extra=head_extra,
        ),
        encoding="utf-8",
    )


def render_journals() -> None:
    journals_dir = ROOT / "journals"
    if not journals_dir.is_dir():
        return
    for md_path in journals_dir.glob("*.md"):
        fallback = md_path.stem.replace("-", " ").title()
        render(md_path, OUTPUT / "journals" / f"{md_path.stem}.html",
               f"/journals/{md_path.stem}.html", fallback, kind="journal")


if __name__ == "__main__":
    render(ROOT / "index.md", OUTPUT / "index.html", "/", SITE_NAME)
    render(ROOT / "wiki" / "index.md", OUTPUT / "wiki" / "index.html", "/wiki/", "Wiki Registry")
    render_journals()
    for icon in ROOT.glob("fav*.gif"):
        shutil.copy(icon, OUTPUT / icon.name)
    if (ROOT / "images").is_dir():
        shutil.copytree(ROOT / "images", OUTPUT / "images", dirs_exist_ok=True)
