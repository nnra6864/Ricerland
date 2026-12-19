-- Everforest (sainnhe/everforest), all six styles: looks for the base kosmos from its published
-- palettes, each with its green as the accent. Opaque, as Everforest is published. Dark medium
-- is the kosmos itself (`kosm apply everforest`); the others are its variants (`everforest.hard`,
-- `everforest.soft`, `everforest.light`, `everforest.light_hard`, `everforest.light_soft`).

-- Everforest's palettes, as published: hard, medium and soft change only the background. Its
-- aqua is the terminal's cyan, its purple also the terminal's magenta. Light's black is its
-- foreground and its white its background.
local function darkStyle(background)
    return {
        black = background,
        white = "#d3c6aa",
        red = "#e67e80",
        orange = "#e69875",
        yellow = "#dbbc7f",
        green = "#a7c080",
        cyan = "#83c092",
        blue = "#7fbbb3",
        purple = "#d699b6",
        magenta = "#d699b6",
    }
end

local function lightStyle(background)
    return {
        black = "#5c6a72",
        white = background,
        red = "#f85552",
        orange = "#f57d26",
        yellow = "#dfa000",
        green = "#8da101",
        cyan = "#35a77c",
        blue = "#3a94c5",
        purple = "#df69ba",
        magenta = "#df69ba",
    }
end

local palettes = {
    hard = darkStyle("#272e33"),
    medium = darkStyle("#2d353b"),
    soft = darkStyle("#333c43"),
    light_hard = lightStyle("#fffbef"),
    light_medium = lightStyle("#fdf6e3"),
    light_soft = lightStyle("#f3ead3"),
}

-- The fonts every style shares.
local fonts = { families = { "monospace" }, size = 13 }

-- The settings every style shares; a value left out is each program's own.
local values = {
    -- Window borders' width in pixels.
    -- border_size = 1,
    -- Border colors; left out: the accent, and dimmed from it for unfocused windows.
    -- borders = { active = { role = "accent" }, inactive = { role = "secondary" } },
    -- Corner radius in pixels; 0 is square.
    rounding = 0,
    -- How round corners are, 2 being a circle (Hyprland).
    -- rounding_power = 2,
    -- Space between windows and around them, in pixels.
    -- gaps = { inner = 5, outer = 10 },
    -- Space between a terminal's text and its window edge, in pixels.
    -- padding = 10,
    -- How far shadows reach in pixels, and how fast they fade (1 to 4).
    -- shadow = { range = 10, render_power = 4 },
    -- How translucent windows blur what is behind them: how far in pixels (0 is off) and how
    -- many passes.
    -- blur = { size = 8, passes = 2 },
}

-- Every icon in Everforest's accent, flat: one solid color, grays and shading included.
local function tweak(base, theme)
    local beautyline = kosm.get(base, "icons.icons.beautyline")
    if beautyline == nil then return end
    beautyline.all = { theme = theme, colors = { roles = { "accent" } }, mode = "nearest", grays = "match" }
end

-- The look of `style` in `mode`: its colors with its green as the accent and flat icons, on
-- `fonts` and `values`.
local function lookFor(style, mode, name)
    local theme = kosm.Theme.from({ palette = style, mode = mode, roles = { accent = style.green } })
    theme.name = name
    return { theme = theme, fonts = fonts, values = values }
end

-- The `apps` chosen wearing `look` in `theme`, then its flat icons.
local function wear(look, theme, apps)
    local base = kosm_base.fromTheme(look, theme, apps)
    tweak(base, theme)
    return { base = base }
end

-- The apps left out need paths or files of a particular machine.
local function from(look)
    return wear(look, look.theme, { except = { "counter_strike", "counter_strike_2", "oh_my_posh" } })
end

--- The base's apps.
local Base = {
    base = kosm.optional(kosm_base.Base),
}

return {
    Base = Base,
    --- The base's `apps` wearing `look`, with Everforest's changes to single apps, in place of
    --- `kosm_base.from`.
    from = kosm.takes(kosm_base.Look, kosm_base.Apps, function(look, apps) return wear(look, look.theme, apps) end),
    --- The same in `theme` instead of the look's own, as `kosm_base.fromTheme`.
    fromTheme = kosm.takes(kosm_base.Look, kosm.Theme, kosm_base.Apps, wear),
    --- Dark medium's look, Everforest's default: the kosmos itself.
    look = kosm.value(kosm_base.Look, function() return lookFor(palettes.medium, "dark", "Everforest") end),
    --- Dark hard's look.
    hard_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.hard, "dark", "Everforest Hard") end),
    --- Dark soft's look.
    soft_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.soft, "dark", "Everforest Soft") end),
    --- Light medium's look.
    light_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.light_medium, "light", "Everforest Light") end),
    --- Light hard's look.
    light_hard_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.light_hard, "light", "Everforest Light Hard") end),
    --- Light soft's look.
    light_soft_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.light_soft, "light", "Everforest Light Soft") end),
    --- Everforest alone, in dark medium: its look on the base, nothing personal.
    kosmos = kosm.value(Base, function() return from(everforest.look()) end),
    --- Everforest in dark hard: `kosm apply everforest.hard`.
    hard = kosm.value(Base, function() return from(everforest.hard_look()) end),
    --- Everforest in dark soft: `kosm apply everforest.soft`.
    soft = kosm.value(Base, function() return from(everforest.soft_look()) end),
    --- Everforest in light medium: `kosm apply everforest.light`.
    light = kosm.value(Base, function() return from(everforest.light_look()) end),
    --- Everforest in light hard: `kosm apply everforest.light_hard`.
    light_hard = kosm.value(Base, function() return from(everforest.light_hard_look()) end),
    --- Everforest in light soft: `kosm apply everforest.light_soft`.
    light_soft = kosm.value(Base, function() return from(everforest.light_soft_look()) end),
}
