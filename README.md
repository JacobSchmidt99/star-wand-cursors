# Star Wand Cursors & Windows Switcher

A custom **Smooth** and **Stardew Valley–style Pixel** Star Wand cursor pack, plus a zero-dependency **Windows switcher app** that swaps between them on the fly. The whole thing was generated end-to-end with **Grok Bot**: the cursor art and `.cur`/`.ani` files are drawn in Python with Pillow, and the switcher is a small PowerShell + WinForms GUI.

Both styles share the same design: a sunny-yellow star with a warm darker-yellow outline, a pink collar with gold trim, a baby-blue handle, a golden pommel, and twinkling pink sparkles.

## Live Animated Previews

<table>
  <tr>
    <th align="center">✨ Smooth</th>
    <th align="center">🌾 Stardew Valley–style Pixel</th>
  </tr>
  <tr>
    <td align="center"><img src="assets/smooth-preview.gif" alt="Smooth Star Wand animated preview" width="420"></td>
    <td align="center"><img src="assets/pixel-preview.gif" alt="Pixel Star Wand animated preview" width="420"></td>
  </tr>
</table>

## Quick Start (Windows 10/11)

Download **`Maika-Star-Wand-Switcher.zip`** from the [**v1.0.0 Release**](https://github.com/JacobSchmidt99/star-wand-cursors/releases/tag/v1.0.0).

1. **Unzip** the folder anywhere.
2. **Double-click** `Open-Star-Wand-Switcher.bat`. If Windows shows *"Windows protected your PC"*, click **More info → Run anyway**.
3. Click **Apply Smooth**, **Apply Pixel**, or **Restore Windows Default** to switch instantly. No admin rights needed.

Optional: click **Install & Add Desktop Shortcut** to copy the app to `%LOCALAPPDATA%\MaikaStarWand\` and put a Star Wand shortcut on your Desktop.

The switcher backs up your original Windows cursors the first time you switch, so **Restore Windows Default** brings them back.

## Individual Cursor Packs

The release also includes each pack on its own:

- `Maika-Star-Wand-Cursors.zip` (Smooth)
- `Maika-Star-Wand-Pixel-Cursors.zip` (Stardew Valley–style Pixel)

**Windows (manual scheme install):** right-click `Install.inf` and choose **Install**, then go to Settings → Bluetooth & devices → Mouse → Additional mouse settings → **Pointers**, pick *Maika's Star Wand* (or *Maika's Star Wand (Pixel)*), and click **Apply**. See [`packs/smooth/README.txt`](packs/smooth/README.txt) and [`packs/pixel/README.txt`](packs/pixel/README.txt).

**Mac:** macOS can't use `.cur`/`.ani` files. Use the free [Mousecape](https://github.com/alexzielenski/Mousecape) app and drag the transparent PNGs from [`packs/smooth/mac-png/`](packs/smooth/mac-png/) or [`packs/pixel/mac-png/`](packs/pixel/mac-png/) onto the matching cursor slots.

## What's Inside Each Pack

| File | Cursor |
|---|---|
| `star-wand-normal.ani` / `.cur` | Normal Select (animated twinkling sparkles) |
| `star-wand-link.ani` / `.cur` | Link Select |
| `star-wand-busy.ani` | Busy (orbiting sparkles) |
| `star-wand-working.ani` | Working in Background |
| `star-wand-text.cur` | Text Select |
| `star-wand-precision.cur` | Precision Select |
| `star-wand-move.cur` | Move |

## Regenerate from Source

Requires Python 3 and Pillow (`pip install pillow`).

```bash
python3 generators/generate_cursors.py         # Smooth pack
python3 generators/generate_pixel_cursors.py   # Pixel pack
```

Each script writes its cursor files, Mac PNGs, and animated preview next to itself.

## Repository Layout

```
assets/       animated preview GIFs
switcher/     Windows on-the-fly switcher (PowerShell/WinForms)
generators/   Python/Pillow scripts that draw both packs
packs/        Install.inf, README, and Mac PNGs for each pack
```

## License

[MIT](LICENSE) © 2026 Jacob Schmidt
