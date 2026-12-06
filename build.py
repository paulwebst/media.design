#!/usr/bin/env python3
"""Builds the site into _site/.

You normally don't run this yourself: GitHub runs it automatically every time
something changes in the repo (see .github/workflows/deploy.yml).

To preview on your own computer:
    pip install markdown pyyaml pillow
    python3 build.py
    python3 -m http.server -d _site 8000     then open http://localhost:8000
"""
import html
import os
import re
import shutil

import markdown
import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "_site")
SITE = yaml.safe_load(open(os.path.join(ROOT, "site.yml"), encoding="utf-8"))


# ---------- helpers ----------

def esc(s):
    return html.escape(str(s or ""), quote=True)


def img_size(path):
    try:
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def load_page(path):
    raw = open(path, encoding="utf-8").read()
    meta, body = {}, raw
    if raw.startswith("---"):
        _, fm, body = raw.split("---", 2)
        meta = yaml.safe_load(fm) or {}
    meta["body"] = body.strip()
    meta.setdefault("slug", os.path.splitext(os.path.basename(path))[0])
    return meta


def media_tag(src, prefix, alt="", cls="", lazy=True):
    """<img> or <video> for a file in images/."""
    full = os.path.join(ROOT, "images", src)
    url = f"{prefix}images/{src}"
    if src.endswith(".mp4"):
        return (f'<video class="{cls}" src="{url}" controls playsinline preload="metadata"></video>')
    size = img_size(full)
    wh = f' width="{size[0]}" height="{size[1]}"' if size else ""
    load = ' loading="lazy" decoding="async"' if lazy else ""
    return f'<img class="{cls}" src="{url}" alt="{esc(alt)}"{wh}{load}>'


# ---------- custom blocks inside page text ----------
# ```gallery masonry          (or: grid, grid-2, grid-3, strip)
# folder/file.webp | Title | Description
# ```
# ```image wide               (or: medium, small)
# folder/file.webp | Caption
# ```
# ```video                    (or: video grid-2  for a 2-column grid)
# folder/file.mp4 | Caption
# ```
# ```loop
# folder/file.mp4 | Caption     (autoplaying muted loop, for GIF-style clips)
# ```
# ```youtube                  (or: youtube shorts  for vertical Shorts)
# VIDEO_ID | Title | Description
# ```

BLOCK = re.compile(r"```(gallery|image|video|loop|youtube)([^\n]*)\n(.*?)```", re.S)


def render_blocks(text, prefix, slug):
    stash = []

    def rows(body):
        for line in body.strip().splitlines():
            if line.strip():
                parts = [p.strip() for p in line.split("|")]
                parts += [""] * (3 - len(parts))
                src = parts[0] if "/" in parts[0] else f"{slug}/{parts[0]}"
                yield src, parts[1], parts[2]

    def sub(m):
        kind, opts, body = m.group(1), m.group(2).strip(), m.group(3)
        out = ""
        if kind == "gallery":
            layout = opts or "masonry"
            items = []
            for src, title, desc in rows(body):
                cap = ""
                if title or desc:
                    cap = "<figcaption>" + (f"<b>{esc(title)}</b>" if title else "") + \
                          (f"<span>{esc(desc)}</span>" if desc else "") + "</figcaption>"
                items.append(f'<figure>{media_tag(src, prefix, title or desc, "zoom")}{cap}</figure>')
            out = f'<div class="gallery {esc(layout)}">' + "".join(items) + "</div>"
        elif kind == "image":
            size = opts or "wide"
            for src, cap, _ in rows(body):
                c = f"<figcaption>{esc(cap)}</figcaption>" if cap else ""
                out += f'<figure class="single {esc(size)}">{media_tag(src, prefix, cap, "zoom")}{c}</figure>'
        elif kind == "youtube":
            items = []
            for line in body.strip().splitlines():
                if not line.strip():
                    continue
                parts = [p.strip() for p in line.split("|")] + ["", ""]
                vid, title, desc = parts[0], parts[1], parts[2]
                cap = ""
                if title or desc:
                    cap = "<figcaption>" + (f"<b>{esc(title)}</b>" if title else "") + \
                          (f"<span>{esc(desc)}</span>" if desc else "") + "</figcaption>"
                frame = (f'<div class="yt-frame"><iframe src="https://www.youtube-nocookie.com/embed/{esc(vid)}" '
                         f'title="{esc(title or "YouTube video")}" loading="lazy" '
                         'allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
                         'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>')
                items.append(f"<figure>{frame}{cap}</figure>")
            out = f'<div class="yt-grid {esc(opts)}">' + "".join(items) + "</div>"
        elif kind in ("video", "loop"):
            grid = opts.startswith("grid")
            for src, cap, _ in rows(body):
                url = f"{prefix}images/{src}"
                if kind == "loop":
                    tag = f'<video src="{url}" autoplay loop muted playsinline></video>'
                else:
                    poster = src[:-4] + "-poster.webp"
                    pa = f' poster="{prefix}images/{poster}"' if os.path.exists(os.path.join(ROOT, "images", poster)) else ""
                    tag = f'<video src="{url}"{pa} controls playsinline preload="none"></video>'
                c = f"<figcaption>{esc(cap)}</figcaption>" if cap else ""
                out += f'<figure class="{"" if grid else "single "}video">{tag}{c}</figure>'
            if grid:
                out = f'<div class="video-grid {esc(opts)}">{out}</div>'
        stash.append(out)
        return f"\n\nBLOCK{len(stash) - 1}END\n\n"

    text = BLOCK.sub(sub, text)
    rendered = markdown.markdown(text, extensions=["extra", "sane_lists"])
    for i, h in enumerate(stash):
        rendered = rendered.replace(f"<p>BLOCK{i}END</p>", h).replace(f"BLOCK{i}END", h)
    # open outside links in a new tab
    rendered = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', rendered)
    return rendered


# ---------- page shell ----------

def nav_label(p):
    """Short name for menus and prev/next links (set with `nav:` in a page's top part)."""
    return p.get("nav") or p["title"]


def nav(prefix, projects, current=""):
    def group(name, label):
        links = "".join(
            f'<li><a href="{prefix}{p["slug"]}/"{" aria-current=page" if p["slug"] == current else ""}>{esc(nav_label(p))}</a></li>'
            for p in projects if p.get("group") == name)
        return f'<details class="menu"><summary>{label}</summary><ul>{links}</ul></details>'

    return f"""
<header class="top">
  <a class="brand" href="{prefix}">
    <span class="brand-name">Paul's Design &amp; Media Portfolio</span>
  </a>
  <nav>
    <a href="{prefix}">Home</a>
    {group("proud", "Work I'm Proud Of")}
    {group("other", "Archive")}
    <a href="{prefix}contact/">Contact</a>
    <a class="codelink" href="{esc(SITE["code_site"])}">Code</a>
  </nav>
</header>"""


def footer(prefix):
    s = SITE
    return f"""
<footer class="bottom">
  <div>
    <p class="foot-name">Paul Webster</p>
    <p>CS @ UC Berkeley. Design, video, and photos on this site; code on <a href="{esc(s["code_site"])}">the other one</a>.</p>
  </div>
  <ul class="socials">
    <li><a href="{esc(s["youtube"])}" target="_blank" rel="noopener">YouTube</a></li>
    <li><a href="{esc(s["linkedin"])}" target="_blank" rel="noopener">LinkedIn</a></li>
    <li><a href="{esc(s["github"])}" target="_blank" rel="noopener">GitHub</a></li>
    <li><a href="mailto:{esc(s["email"])}">Email</a></li>
  </ul>
</footer>"""


def shell(title, body, prefix, projects, current="", desc=""):
    full_title = f"{title} | Paul Webster" if title else "Paul Webster | Design & Media"
    d = desc or SITE["description"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(d)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(d)}">
<link rel="icon" href="{prefix}assets/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Nunito+Sans:wght@300;400;600;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}assets/site.css">
</head>
<body class="page-{esc(current) or "home"}">
{nav(prefix, projects, current)}
<main>
{body}
</main>
{footer(prefix)}
<script src="{prefix}assets/site.js" defer></script>
</body>
</html>
"""


# ---------- pages ----------

def card(p, prefix):
    cover = p.get("cover")
    img = media_tag(f'{p["slug"]}/{cover}' if "/" not in cover else cover, prefix, p["title"]) if cover else ""
    sub = f'<span class="card-sub">{esc(p.get("card_note", ""))}</span>' if p.get("card_note") else ""
    fit = " contain" if p.get("cover_fit") == "contain" else ""
    return f'<a class="card" href="{prefix}{p["slug"]}/"><span class="card-img{fit}">{img}</span><span class="card-title">{esc(p["title"])}</span>{sub}</a>'


def band(title_lines, sub, small, art, prefix, alt, tag="h1"):
    title = "<br>".join((f'<span class="red">{esc(t)}</span>' if i == len(title_lines) - 1 and len(title_lines) > 1 else esc(t)) for i, t in enumerate(title_lines))
    small_html = f'<p class="band-small">{esc(small)}</p>' if small else ""
    sub_html = f'<p class="band-sub">{sub}</p>' if sub else ""
    return f"""
<section class="band">
  <div class="band-inner">
    <div class="band-text">
      <{tag} class="band-title">{title}</{tag}>
      {sub_html}
      {small_html}
    </div>
    <div class="band-art">{media_tag(art, prefix, alt, "", lazy=False)}</div>
  </div>
</section>"""


def build_home(projects):
    prefix = ""
    home = load_page(os.path.join(ROOT, "content", "_home.md"))
    proud = [p for p in projects if p.get("group") == "proud"]
    other = [p for p in projects if p.get("group") == "other"]
    hero = band(["Paul", "Webster"], "Design, video &amp; photos", "CS @ Berkeley",
                "home/home-band-tiles.webp", prefix,
                "A grid of my work: a photo composite, YouTube thumbnails, logos, posters, and photos", tag="p")
    about = f"""
<section class="about wrap">
  <a class="about-flyer" href="intro-flyer/">{media_tag("intro-flyer/01-meet-paul-intro-flyer.webp", prefix, "My intro flyer")}</a>
  <div class="about-text">{render_blocks(home["body"], prefix, "home")}</div>
</section>"""
    grid1 = "".join(card(p, prefix) for p in proud)
    grid2 = "".join(card(p, prefix) for p in other)
    work = f"""
<section class="wrap">
  <h2 class="section-title">Work I'm Proud Of</h2>
  <div class="cards">{grid1}</div>
  <h2 class="section-title small">Archive <span>(mostly projects from my high school Digital Art and Graphic Design classes)</span></h2>
  <div class="cards small">{grid2}</div>
</section>"""
    write("index.html", shell("", hero + about + work, prefix, projects))


def build_project(p, projects, order):
    prefix = "../"
    i = order.index(p["slug"])
    prev_p = projects[i - 1] if i > 0 else None
    next_p = projects[i + 1] if i + 1 < len(projects) else None
    sub = f'<p class="subtitle">{p["subtitle"]}</p>' if p.get("subtitle") else ""
    pager = '<nav class="pager">'
    if prev_p:
        pager += f'<a href="{prefix}{prev_p["slug"]}/">&larr; {esc(nav_label(prev_p))}</a>'
    else:
        pager += "<span></span>"
    if next_p:
        pager += f'<a href="{prefix}{next_p["slug"]}/">{esc(nav_label(next_p))} &rarr;</a>'
    pager += "</nav>"
    top = ""
    head = f'<h1>{esc(p["title"])}</h1>\n  {sub}'
    if p.get("band"):
        top = band(p.get("band_title", p["title"]).split("|"), p.get("subtitle", ""), "",
                   p["band"], prefix, p.get("band_alt", p["title"]))
        head = ""
    body = top + f"""
<article class="project wrap">
  {head}
  <div class="prose">{render_blocks(p["body"], prefix, p["slug"])}</div>
  {pager}
</article>"""
    write(f'{p["slug"]}/index.html', shell(p["title"], body, prefix, projects, p["slug"], p.get("summary", "")))


def build_simple(name, projects):
    page = load_page(os.path.join(ROOT, "content", f"_{name}.md"))
    prefix = "../"
    body = f"""
<article class="project wrap">
  <h1>{esc(page.get("title", name.title()))}</h1>
  <div class="prose">{render_blocks(page["body"], prefix, name)}</div>
</article>"""
    write(f"{name}/index.html", shell(page.get("title", ""), body, prefix, projects))


def write(rel, text):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    for d in ("assets", "images"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(OUT, d))
    open(os.path.join(OUT, ".nojekyll"), "w").close()

    cdir = os.path.join(ROOT, "content")
    projects = [load_page(os.path.join(cdir, f)) for f in os.listdir(cdir)
                if f.endswith(".md") and not f.startswith("_")]
    projects = [p for p in projects if not p.get("hidden")]
    projects.sort(key=lambda p: (0 if p.get("group") == "proud" else 1, p.get("order", 99)))
    order = [p["slug"] for p in projects]

    build_home(projects)
    for p in projects:
        build_project(p, projects, order)
    build_simple("contact", projects)
    write("404.html", shell("Page not found", '<article class="project wrap"><h1>Page not found</h1>'
                            '<p><a href="/media.design/">Back to the home page</a></p></article>', "/media.design/", projects))
    print(f"Built {len(projects)} project pages into _site/")


if __name__ == "__main__":
    main()
