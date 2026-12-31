# Browse studies and demonstrations on one computer

Use this template when several pages and Markdown studies need shared navigation.
The local site keeps a list of links on the left and shows the selected page on the right.

> Serve my gallery demonstration and study locally. Keep the navigation visible when I switch pages.

Bring Node.js, a trusted directory of material, a home page and a list of page names and paths.
The [skill](SKILL.md) contains example code. The directory does not include a ready-to-run server or site.

## Assemble a small site

1. Create `serve.mjs` from the server example in the skill.
2. Put it in the directory you want to serve. Keep private files outside that directory.
3. Create `index.html` with a navigation list, a top bar and an embedded page.
4. Use one route table for navigation, the selected page and the separate-tab button.
5. Add a Markdown reader. Restrict document paths to local Markdown files and escape markup before rendering.
6. Run `node serve.mjs` in the site directory.
7. Open [the local site](http://127.0.0.1:8300/) on that computer.

For example, use these entries in the route table.

| Address ending | File to display |
| --- | --- |
| `#/` | `home.html` |
| `#/gallery` | `gallery/index.html` |
| `#/study` | `read.html?doc=studies/gallery.md` |

The part after `#` selects a page. The reader opens the file named by `doc`.

## Check the result

- Open `http://127.0.0.1:8300/#/study` in a new tab. Confirm that the study appears immediately.
- Switch to the gallery and use the browser's Back button. The study should return.
- Narrow the window below 900 pixels. Check that the navigation folds away after selection.
- If you include video, move to the middle. The server must support requests for part of a file.
- Press Control+C in the terminal to stop the server.

Keep this example on the local computer. Review file access and links before using any unfamiliar content.
Use your existing framework when it already serves these pages.
See the [research guide](../README.md) for source and date requirements.
