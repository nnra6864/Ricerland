-- Catppuccin (catppuccin/catppuccin), all four flavors: looks for the base kosmos from its
-- published palettes, each with its mauve as the accent. Opaque, as Catppuccin is published.
-- Mocha is the kosmos itself (`kosm apply catppuccin`); Macchiato, Frappé and Latte are its
-- variants (`catppuccin.macchiato`, `catppuccin.frappe`, `catppuccin.latte`).

-- Catppuccin's palettes, as published. Each flavor's teal is its terminal's cyan and its pink
-- its magenta, as Catppuccin's own terminal themes have them; its mauve is the purple and its
-- sky the sky. Sapphire needs no slot of its own: the mix of sky and blue lands where it sits.
-- Latte alone is light, so its black is its text and its white its base.
local palettes = {
    mocha = {
        black = "#1e1e2e",
        white = "#cdd6f4",
        red = "#f38ba8",
        orange = "#fab387",
        yellow = "#f9e2af",
        green = "#a6e3a1",
        teal = "#94e2d5",
        cyan = "#94e2d5",
        sky = "#89dceb",
        blue = "#89b4fa",
        purple = "#cba6f7",
        magenta = "#f5c2e7",
        pink = "#f5c2e7",
    },
    macchiato = {
        black = "#24273a",
        white = "#cad3f5",
        red = "#ed8796",
        orange = "#fab387",
        yellow = "#eed49f",
        green = "#a6da95",
        teal = "#8bd5ca",
        cyan = "#8bd5ca",
        sky = "#91d7e3",
        blue = "#8aadf4",
        purple = "#cba6f7",
        magenta = "#f5bde6",
        pink = "#f5bde6",
    },
    frappe = {
        black = "#303446",
        white = "#c6d0f5",
        red = "#e78284",
        orange = "#ef9f76",
        yellow = "#e5c890",
        green = "#a6d189",
        teal = "#81c8be",
        cyan = "#81c8be",
        sky = "#99d1db",
        blue = "#8caaee",
        purple = "#ca9ee6",
        magenta = "#f4b8e4",
        pink = "#f4b8e4",
    },
    latte = {
        black = "#4c4f69",
        white = "#eff1f5",
        red = "#d20f39",
        orange = "#fe640b",
        yellow = "#df8e1d",
        green = "#40a02b",
        teal = "#179299",
        cyan = "#179299",
        sky = "#04a5e5",
        blue = "#1e66f5",
        purple = "#8839ef",
        magenta = "#ea76cb",
        pink = "#ea76cb",
    },
}

-- The fonts every flavor shares.
local fonts = { families = { "monospace" }, size = 13 }

-- The settings every flavor shares; a value left out is each program's own.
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

-- The look of `flavor` in `mode`: its colors with its mauve as the accent, on `fonts` and
-- `values`.
local function lookFor(flavor, mode, name)
    local theme = kosm.Theme.from({ palette = flavor, mode = mode, roles = { accent = flavor.purple } })
    theme.name = name
    return { theme = theme, fonts = fonts, values = values }
end

-- The `apps` chosen wearing `look` in `theme`; Catppuccin changes no single app.
local function wear(look, theme, apps)
    return { base = kosm_base.fromTheme(look, theme, apps) }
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
    --- The base's `apps` wearing `look` (Catppuccin changes no single app), in place of
    --- `kosm_base.from`.
    from = kosm.takes(kosm_base.Look, kosm_base.Apps, function(look, apps) return wear(look, look.theme, apps) end),
    --- The same in `theme` instead of the look's own, as `kosm_base.fromTheme`.
    fromTheme = kosm.takes(kosm_base.Look, kosm.Theme, kosm_base.Apps, wear),
    --- Mocha's look, Catppuccin's own: the kosmos itself.
    look = kosm.value(kosm_base.Look, function() return lookFor(palettes.mocha, "dark", "Catppuccin Mocha") end),
    --- Macchiato's look.
    macchiato_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.macchiato, "dark", "Catppuccin Macchiato") end),
    --- Frappé's look.
    frappe_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.frappe, "dark", "Catppuccin Frappé") end),
    --- Latte's look, the light one.
    latte_look = kosm.value(kosm_base.Look, function() return lookFor(palettes.latte, "light", "Catppuccin Latte") end),
    --- Catppuccin alone, in Mocha: its look on the base, nothing personal.
    kosmos = kosm.value(Base, function() return from(catppuccin.look()) end),
    --- Catppuccin in Macchiato: `kosm apply catppuccin.macchiato`.
    macchiato = kosm.value(Base, function() return from(catppuccin.macchiato_look()) end),
    --- Catppuccin in Frappé: `kosm apply catppuccin.frappe`.
    frappe = kosm.value(Base, function() return from(catppuccin.frappe_look()) end),
    --- Catppuccin in Latte: `kosm apply catppuccin.latte`.
    latte = kosm.value(Base, function() return from(catppuccin.latte_look()) end),
}
