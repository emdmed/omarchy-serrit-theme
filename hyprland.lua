-- Serrit: windows drawn like an orrery plate. Hairline borders, square
-- corners, gold only on the focused window, no shadow or blur.
--
-- Omarchy does not load this file for themes installed with
-- `omarchy theme install`, because Lua runs code. It applies only to a theme
-- you link or copy into ~/.config/omarchy/themes yourself. See the README.

local active_border_color = "rgba(dcb662ff)"
local inactive_border_color = "rgba(2f3d3aff)"

hl.config({
  general = {
    border_size = 1,
    col = {
      active_border = active_border_color,
      inactive_border = inactive_border_color,
    },
  },

  group = {
    col = {
      border_active = active_border_color,
      border_inactive = inactive_border_color,
    },
  },

  decoration = {
    rounding = 0,
    shadow = { enabled = false },
    blur = { enabled = false },
  },
})
