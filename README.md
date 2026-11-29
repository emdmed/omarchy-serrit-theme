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
- Nine 3840×2160 wallpapers, all line work on dark umber: a live chart of the sky (`0-sky.png`, the default), seven centred plates from an old astronomy book (orrery, Saturn, phases of the moon, lunar eclipse, armillary sphere, Orion, comet) and one full-page plate, the Copernican system sweeping in from the corner.

## The sky clock

`0-sky.png` is a chart of the sky above you. `scripts/sky.py --install` puts it up and adds a systemd user timer that redraws it every 10 minutes (and right away when the clock or timezone changes), so it moves with the sky. The chart is a round engraved star map with the zenith in the middle, north up and east left. It shows the stars down to magnitude 5 and the constellation lines above your horizon, the brighter constellations named in Latin, the planets (Mercury to Saturn), and the Sun in gold and the Moon in its phase. Each planet is drawn as it looks, in its own colour, so none passes for a star: Mercury, Venus and Mars in their phase inside a hairline ring, Jupiter with its belts and moons, Saturn with its rings open as far as they are that day. They sit along the ecliptic, the dashed line. The date and hour are in Roman numerals. Four of the plates follow the clock in the same way: the orrery puts Mercury, Venus, Mars and Jupiter at their true places around the Sun, the armillary sphere moves the Sun along the ecliptic, the lunation rings today's phase in gold, and on the Copernican plate each planet crosses the part of its orbit that is on the page once per orbit, at its real pace, with the Moon beside the Earth in its phase. (Only a quarter of each orbit fits on that page, so there a planet's place shows how far through its year it is, not its true direction.) The timer never switches wallpapers: it only redraws the one on screen when it is one of these, so a wallpaper you pick yourself stays. The `0-sky.png` that ships with the theme is a snapshot; the timer replaces it with your own sky. Positions come from a low-precision ephemeris (Paul Schlyter's method) and are good to a few tenths of a degree. Stars and constellations come from [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD 3-Clause), trimmed into `scripts/sky.json`. It uses your system clock and timezone, and the location Omarchy uses for the weather (set it with `omarchy-weather-location --set <name> <lat,lon>`; without one it guesses from your IP, and leaves the sky chart as it is offline; the other plates need no location). `scripts/sky.py --remove` turns it off.

## Redraw the wallpapers

Every wallpaper is drawn from code in the `colors.toml` palette, so editing the palette and rerunning these scripts recolours them all.

### Centered plates

`scripts/centered.py` draws `backgrounds/2-orrery-centered.png` to `9-comet.png` and the full-page plate `17-copernicus.png`, a set of plates from an old astronomy book: one small engraved figure in the middle of a flat umber field, a plate number above (TAB. I. to VII.), a Latin caption below and engraver's letters on the figure, with one gold mark each. Orion is drawn from catalogue positions. Needs `rsvg-convert` and the Noto Serif font. `-o` sets the output folder, `-s` the size, `--seed` the field stars.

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
