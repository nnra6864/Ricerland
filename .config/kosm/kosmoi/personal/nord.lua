-- Nord (nordtheme.com) on my personal kosmos: Krystallos' fonts and values in Nord's colors.
-- `kosm apply personal.nord`.

local nord = {
    black = "#2e3440", -- Polar Night, nord0
    white = "#eceff4", -- Snow Storm, nord6
    red = "#bf616a", -- Aurora
    orange = "#d08770",
    yellow = "#ebcb8b",
    green = "#a3be8c",
    purple = "#b48ead",
    magenta = "#b48ead",
    cyan = "#88c0d0", -- Frost, the accent
    blue = "#81a1c1",
}

return {
    kosmos = function()
        local t = personal.themed(
            { palette = nord, mode = "dark" },
            "Nord",
            "~/Pictures/Backgrounds/Frost/SnowyNordicMountains.jxl"
        )
        t.base.kitty.fonts.font_size = 14
        return t
    end,
}
