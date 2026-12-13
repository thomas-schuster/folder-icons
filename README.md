# folder-icons

Give your favorite folders distinct icons in the Finder sidebar. The folders themselves stay unchanged.

![Finder sidebar preview: three identical folders change into code, layers and terminal icons.](finder-preview.gif)

## Get started

On an **Apple Silicon Mac with macOS 13 or later**, install the Command Line Tools if needed (`xcode-select --install`).

1. Drag an existing folder into **Favorites** in Finder.
2. Edit [folders.json](folders.json) to match your folder and icon. The default is `~/development`.
3. From the project directory, run `./build.py`. Finder restarts to show the changes.

The script installs a small, locally signed Finder Sync app per entry in `~/Applications/FolderIcons/`. You don't need to keep an app open.

## Choose an icon

| Icon | Icon | Icon |
| --- | --- | --- |
| <img src="icons/development.png" width="26" alt=""> [development](icons/development.png) | <img src="icons/terminal.png" width="26" alt=""> [terminal](icons/terminal.png) | <img src="icons/git.png" width="26" alt=""> [git](icons/git.png) |
| <img src="icons/database.png" width="26" alt=""> [database](icons/database.png) | <img src="icons/server.png" width="26" alt=""> [server](icons/server.png) | <img src="icons/cloud.png" width="26" alt=""> [cloud](icons/cloud.png) |
| <img src="icons/projects.png" width="26" alt=""> [projects](icons/projects.png) | <img src="icons/layers.png" width="26" alt=""> [layers](icons/layers.png) | <img src="icons/archive.png" width="26" alt=""> [archive](icons/archive.png) |
| <img src="icons/university.png" width="26" alt=""> [university](icons/university.png) | <img src="icons/research.png" width="26" alt=""> [research](icons/research.png) | <img src="icons/lectures.png" width="26" alt=""> [lectures](icons/lectures.png) |
| <img src="icons/books.png" width="26" alt=""> [books](icons/books.png) | <img src="icons/music.png" width="26" alt=""> [music](icons/music.png) | <img src="icons/photography.png" width="26" alt=""> [photography](icons/photography.png) |
| <img src="icons/design.png" width="26" alt=""> [design](icons/design.png) | <img src="icons/gaming.png" width="26" alt=""> [gaming](icons/gaming.png) | <img src="icons/home.png" width="26" alt=""> [home](icons/home.png) |
| <img src="icons/work.png" width="26" alt=""> [work](icons/work.png) | <img src="icons/finance.png" width="26" alt=""> [finance](icons/finance.png) | <img src="icons/travel.png" width="26" alt=""> [travel](icons/travel.png) |

You can also add a square PNG with a transparent background to [icons/](icons/). Editable SVGs are included.

For a flat sidebar icon, set `symbol` to an SF Symbol name such as `chevron.left.forwardslash.chevron.right`. The PNG remains the app icon and fallback. Remove `symbol` to use only the PNG, which Finder may display on a rounded tile.

## Use more than one icon

Give each entry a unique `id` (letters, digits and hyphens). List each folder only once. Use `~/` or an absolute path.

```json
[
  { "id": "development", "icon": "icons/development.png", "symbol": "chevron.left.forwardslash.chevron.right", "folders": ["~/development"] },
  { "id": "projects", "icon": "icons/layers.png", "folders": ["~/Projects", "~/Design"] }
]
```

Run `./build.py` again to apply changes. Unchanged apps are left alone. Removing an entry removes its app, not your folders.

- `./build.py --no-restart` leaves Finder running. Relaunch it manually if needed.
- `./build.py --uninstall` removes all apps managed by this script.

If an icon is missing, check that the Finder extension is enabled in System Settings. Another sync app may already manage that folder.

## AI disclosure

AI coding agents helped develop this project. The 21 icons were created with OpenAI’s GPT-6.3 Astra as editable SVGs and exported as transparent PNGs.

## License

The code and original icons are available under the [MIT License](LICENSE).
