# Embedding and hosting

The file beenmap builds is a normal, self-contained HTML page with the map shapes and your data inside it. It loads nothing from the internet, so anywhere that can serve an `.html` file can host it, and it opens fine straight from your disk too.

## As a page on your site

```bash
beenmap build places.yaml -o travels.html
```

Upload `travels.html` next to your other pages and link to it:

```html
<a href="travels.html">Places I've been</a>
```

## Inside an existing page (iframe)

This works in any plain HTML page, and in most site builders that allow custom HTML:

```html
<iframe src="travels.html" title="Places I've been"
        style="width:100%; height:600px; border:0;" loading="lazy"></iframe>
```

To make the embed responsive:

```html
<div style="position:relative; width:100%; height:70vh; min-height:380px;">
  <iframe src="travels.html" title="Places I've been" loading="lazy"
          style="position:absolute; inset:0; width:100%; height:100%; border:0;"></iframe>
</div>
```

For a small map in a blog post or an "About me" section, build a version without the sidebar:

```bash
beenmap build places.yaml -o travels-mini.html --no-sidebar
```

Below 700px wide, such as on a phone, the map takes most of the space and the title and stats shrink to a bar under it. A "Show list" button opens the list of places. Tapping a visited district opens the list filtered to that district. The full version therefore also works inside a narrow iframe.

The mouse wheel zooms the map while the pointer is over it. On a long page with an embedded map, visitors scroll past it by keeping the pointer outside the frame. The zoom buttons work everywhere, including touch screens.

## GitHub Pages

1. Build into the folder that Pages serves, for example `docs/`:
   ```bash
   beenmap build places.yaml -o docs/index.html
   ```
2. Commit and push.
3. In the repository, go to Settings > Pages and pick the `main` branch and the `/docs` folder.

Your map will be live at `https://YOUR-USERNAME.github.io/REPO/`.

## Other hosts

Netlify, Vercel, Cloudflare Pages and any cPanel or shared hosting all work the same way: upload the HTML file. No build command is needed on the host.

## Photos

`photo` can be a full URL or a path **relative to the HTML file**:

```text
mysite/
  travels.html
  photos/
    swayambhunath.jpg     ->  photo: photos/swayambhunath.jpg
```

Keep photos small (around 800px wide is plenty) so the page stays fast. beenmap doesn't copy or resize photos for you. Photos are the only thing the page loads from outside the HTML file.

## File size

| Map | Typical page size |
|---|---|
| `nepal` | about 150 KB |
| `world` | about 350 KB |

Most static hosts compress HTML when they serve it, which roughly halves those numbers. For custom maps, see the simplification tips in [custom maps](custom-maps.md).

## Credits

Each page shows a small credit for the boundary data in the corner of the map. Please keep it, because the data licences ask for attribution.
