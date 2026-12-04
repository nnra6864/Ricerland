-- Catppuccin's four flavors on my base: `personal.catppuccin` (Mocha),
-- `personal.catppuccin.macchiato`, `personal.catppuccin.frappe` and `personal.catppuccin.latte`.
return {
    kosmos = function() return personal.wearing(catppuccin.look(), "catppuccin") end,
    macchiato = function() return personal.wearing(catppuccin.macchiato_look(), "catppuccin") end,
    frappe = function() return personal.wearing(catppuccin.frappe_look(), "catppuccin") end,
    latte = function() return personal.wearing(catppuccin.latte_look(), "catppuccin") end,
}
