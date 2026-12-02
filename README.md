# Paul Webster: Design & Media portfolio

Live at **https://paulwebst.github.io/media.design/**

Every time you change something here on GitHub, the site rebuilds and goes live by itself in about a minute (you can watch it under the **Actions** tab).

## Where things are

| What | Where |
|---|---|
| Each project page | `content/<page-name>.md` |
| Home page text | `content/_home.md` |
| Contact page | `content/_contact.md` |
| Images and videos | `images/<page-name>/` |
| Email, YouTube, LinkedIn links | `site.yml` |
| Colors and fonts | `assets/site.css` (the `:root` block at the top) |

## Change some text

1. Open the page's file in `content/`, click the pencil icon.
2. Edit the text (normal writing; `## Heading` makes a section heading, `**bold**` makes bold).
3. Click **Commit changes**. Done.

## Add a new project

1. Upload your images: go to `images/`, click **Add file > Upload files**, and type a new folder name first, like `images/my-new-project/`.
   Keep images under about 2000 px wide (export as .webp or .jpg) so the site stays fast. Videos: under 100 MB, or put them on YouTube.
2. Copy any file in `content/` (like `custom-font.md`), rename it `my-new-project.md`, and change the top part:

```
---
title: My New Project
group: proud          # "proud" = Work I'm Proud Of, "other" = Archive
nav: My Project       # optional short name for the menus
order: 3              # position in its list (smaller = earlier)
cover: my-cover.webp  # the image used on the home page card
subtitle: Class project, 2027   # optional little yellow tag under the title
---
```

3. Write the text, and add images with these blocks:

````
```image wide
my-image.webp | Caption under it
```

```gallery masonry
photo-1.webp | Title | Description
photo-2.webp | Title | Description
```

```video
my-video.mp4 | Caption
```
````

YouTube videos (use the ID from the video link, add `shorts` for vertical Shorts):

````
```youtube
VIDEO_ID | Title | Description
```
````

Image sizes: `wide`, `medium`, `small`. Gallery layouts: `masonry`, `grid`, `grid-2`, `grid-3`, `strip` (side-scrolling). Titles and descriptions are optional.

## Hide a page without deleting it

Add `hidden: true` to the top part of its file.

## Preview on your own computer (optional)

```
pip install markdown pyyaml pillow
python3 build.py
python3 -m http.server -d _site 8000
```

Then open http://localhost:8000
