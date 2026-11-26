# Serrit

A dark Omarchy theme in sepia, old paper and brass, like an old astronomy book. Umber surfaces, warm cream text, a brass accent on borders and the cursor, and muted olive greens, sage and faded blues for everything else.

![Serrit preview](preview.png)

## Install

```sh
omarchy theme install https://github.com/emdmed/omarchy-serrit-theme
```

## What's in it

- `colors.toml`: the full palette. Omarchy generates the terminal, Hyprland, Neovim, btop, Chromium and shell colors from it.
- `shell.toml`: the bar lettered in the plate captions' parchment ink; menus, launcher, notifications and lock screen drawn like the orrery: grey hairline frames, no fills or glow, and brass kept for the live thing (the selected item, the focused window, the lock field while you type).
- `hyprland.lua`: 1px square window borders, brass on the focused window only, no shadow or blur. Omarchy skips Lua from installed themes, so this applies only when you link or copy the theme into `~/.config/omarchy/themes` yourself.
- `neovim.lua`: the full Serrit palette for code (olive greens, faded blues, sage, dusty rose, warm orange) on umber, with brown italic comments and brass kept for the cursor's line number, search hits and the NORMAL mode.
- `btop.theme`: every box in the same hairline, graphs rising from dim ink to paper, brass only for the selected process, key hints and the top of the CPU and process graphs. Temperature still goes to ember when hot.
- `unlock.png`, `preview.png`, `preview-unlock.png`: the wordmark for setups that show one on the lock screen (the current Omarchy lock screen shows the blurred wallpaper instead), and the theme-picker previews.
- `icons.theme`: Yaru sage icons, which sit well next to the olive greens.
- Twelve 3840×2160 wallpapers, all line work on dark umber: the orrery atlas plate; eight centred plates from an old astronomy book (orrery, compass rose, Saturn, phases of the moon, lunar eclipse, armillary sphere, Orion, comet); and three full-page plates (six figures on one ruled page, a full-screen moon-phase calendar, and the Copernican system sweeping in from the corner).

## The sky clock

`scripts/sky.py --install` adds a systemd user timer that turns the wallpaper with the hour while Serrit is your theme: the Copernican plate from sunrise to sunset, tonight's moon from sunset to 23:00 and Orion from 23:00 to sunrise. It uses your system clock and timezone, and takes sunrise and sunset from the location Omarchy uses for the weather (set it with `omarchy-weather-location --set <name> <lat,lon>`; without one it guesses from your IP, and falls back to 07:00 and 18:00 offline). It checks every 10 minutes and right away when the clock or timezone changes. The evening plate is drawn fresh each day, with tonight's phase in gold, the moon's age and the date in Roman numerals. The moon's age comes from the mean lunar cycle, so it can be off by up to about half a day. The timer only changes the wallpaper when a new part of the day starts, so a wallpaper you pick yourself stays until then. `scripts/sky.py --remove` turns it off.

## Redraw the wallpapers

Every wallpaper is drawn from code in the `colors.toml` palette, so editing the palette and rerunning these scripts recolours them all.

### Centered plates

`scripts/centered.py` draws `backgrounds/2-orrery-centered.png` to `9-comet.png` and the full-page plates `15-tabula.png`, `16-calendarium.png` and `17-copernicus.png`, a set of plates from an old astronomy book: one small engraved figure in the middle of a flat umber field, a plate number above (TAB. I. to VIII.), a Latin caption below and engraver's letters on the figure, with one gold mark each. Orion is drawn from catalogue positions. Needs `rsvg-convert` and the Noto Serif font. `-o` sets the output folder, `-s` the size, `--seed` the field stars.

### Orrery

`scripts/orrery.py` draws `backgrounds/1-orrery.png`: an engraved star-atlas plate with a small orrery in a sparse starfield and a faint dotted graticule, over fine wave lines that close up toward the horizon and rise into contour-lined hills. Line work only; gold marks the sun and one body. Needs `rsvg-convert` (librsvg). `--seed` changes the stars, `-s` the size, `-o` the output file.

## Palette

| Role | Hex | Role | Hex |
|---|---|---|---|
| Background | `#1b1612` | Foreground | `#ece0c6` |
| Accent | `#d4a24c` | Selection | `#3a3026` |
| Red | `#d9735e` | Green | `#a7b77a` |
| Yellow | `#d4a24c` | Blue | `#8aa0ad` |
| Magenta | `#b48fa0` | Cyan | `#93b8a6` |

## License

[MIT](LICENSE)
