-- Serrit for Neovim: the full Serrit palette for code (olive greens, faded blues,
-- sage, dusty rose, warm orange) on umber, with brass kept for where your
-- attention is: the cursor's line number, search hits and the NORMAL mode.
local gold, deep = "#d4a24c", "#16120f"

return {
  {
    "omacom/aether.nvim",
    branch = "v3",
    name = "aether",
    priority = 1000,
    opts = {
      styles = {
        comments = { italic = true },
        keywords = { italic = false },
      },
      colors = {
        bg = "#1b1612", dark_bg = "#16120f", darker_bg = "#100d0a", lighter_bg = "#25201a",
        fg = "#ece0c6", dark_fg = "#a39580", light_fg = "#cdbfa4", bright_fg = "#f6ead0",
        muted = "#6a5d4c",

        red = "#d9735e", yellow = "#d4a24c", orange = "#e09a5c", green = "#a7b77a",
        cyan = "#93b8a6", blue = "#8aa0ad", magenta = "#b48fa0", brown = "#a07a50",

        bright_red = "#db806a", bright_yellow = "#d7a95b", bright_green = "#afbc83",
        bright_cyan = "#9ebdaa", bright_blue = "#96a8b0", bright_magenta = "#bb99a5",

        accent = gold,
        cursor = gold,
        foreground = "#ece0c6",
        background = "#1b1612",
        selection = "#3a3026",
        selection_foreground = "#ece0c6",
        selection_background = "#3a3026",
      },
      on_highlights = function(hl)
        hl.Comment = { fg = "#867966", italic = true }
        hl.Search = { bg = "#524017", fg = "#f6ead0" }
        hl.IncSearch = { bg = gold, fg = deep, bold = true }
        hl.CursorLineNr = { fg = gold, bold = true }
        hl.LineNr = { fg = "#6a5d4c" }
      end,
    },
  },
  {
    "LazyVim/LazyVim",
    opts = {
      colorscheme = "aether",
    },
  },
}
