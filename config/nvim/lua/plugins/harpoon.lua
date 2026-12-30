-- Harpoon 2 configuration.
-- The <leader>H prefix avoids colliding with LazyVim's default mappings.
return {
  "ThePrimeagen/harpoon",
  branch = "harpoon2",
  dependencies = { "nvim-lua/plenary.nvim" },
  config = function()
    local harpoon = require("harpoon")
    harpoon:setup({
      settings = {
        save_on_toggle = true,
      },
    })
  end,
  keys = (function()
    local keys = {
      {
        "<leader>Ha",
        function()
          require("harpoon"):list():add()
        end,
        desc = "Harpoon: add current file",
      },
      {
        "<leader>Hh",
        function()
          local harpoon = require("harpoon")
          harpoon.ui:toggle_quick_menu(harpoon:list())
        end,
        desc = "Harpoon: toggle quick menu",
      },
      {
        "<leader>Hn",
        function()
          require("harpoon"):list():next()
        end,
        desc = "Harpoon: next file",
      },
      {
        "<leader>Hp",
        function()
          require("harpoon"):list():prev()
        end,
        desc = "Harpoon: previous file",
      },
    }

    for i = 1, 9 do
      table.insert(keys, {
        "<leader>H" .. i,
        function()
          require("harpoon"):list():select(i)
        end,
        desc = "Harpoon: select file " .. i,
      })
    end

    return keys
  end)(),
}
