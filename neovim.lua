-- Serrit for Neovim: the full Serrit palette for code (forest greens, river blues,
-- lichen teal, heather, warm orange) on slate, with gold kept for where your
-- attention is: the cursor's line number, search hits and the NORMAL mode.
local gold, deep = "#dcb662", "#101719"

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
        bg = "#141b1e", dark_bg = "#101719", darker_bg = "#0b1012", lighter_bg = "#1d2629",
        fg = "#e8e2d0", dark_fg = "#9aa29b", light_fg = "#c9c3b2", bright_fg = "#f1ebda",
        muted = "#56625f",

        red = "#e3836f", yellow = "#dcb662", orange = "#e4b56e", green = "#a6c78e",
        cyan = "#93c3b8", blue = "#7fa7b8", magenta = "#b99ac2", brown = "#9c7f5a",

        bright_red = "#f0998a", bright_yellow = "#ecc97c", bright_green = "#bcd9a4",
        bright_cyan = "#aed6cd", bright_blue = "#9cc0cf", bright_magenta = "#cdb2d4",

        accent = gold,
        cursor = gold,
        foreground = "#e8e2d0",
        background = "#141b1e",
        selection = "#2f3d3a",
        selection_foreground = "#e8e2d0",
        selection_background = "#2f3d3a",
      },
      on_highlights = function(hl)
        hl.Comment = { fg = "#78837e", italic = true }
        hl.Search = { bg = "#504a32", fg = "#f1ebda" }
        hl.IncSearch = { bg = gold, fg = deep, bold = true }
        hl.CursorLineNr = { fg = gold, bold = true }
        hl.LineNr = { fg = "#56625f" }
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
