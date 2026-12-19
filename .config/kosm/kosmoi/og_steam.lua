-- OG Steam: the first Steam client's own look - olive panels, maize selections, one-pixel
-- beveled borders, square corners, flat and opaque - for the base kosmos. The values come
-- first, and `tweaks` holds what OG Steam changes in each app. Two palettes:
-- `kosm apply og_steam` is the client as it was, every color the skin's own verbatim, so
-- there is no real red or blue; `kosm apply og_steam.full` adds the hues a desktop needs (red
-- errors, blue info, a whole terminal palette) muted to sit with the olive and maize. Each has
-- a translucent counterpart: `og_steam.glass` and `og_steam.full_glass`.

-- The original Steam skin's colors, verbatim: the olive desktop of Steam's first years, with
-- maize selections and beveled one-pixel borders (the skin's own variables).
local steam = {
    -- Raised panels: hover and lighter surfaces.
    light_green_bg = "#5a6a50",
    -- Panels' background.
    green_bg = "#4c5844",
    -- The client's and sunken panels' background.
    dark_green_bg = "#3e4637",
    -- The bevel's bright edge.
    border_bright = "#808080",
    -- The bevel's dark edge.
    border_dark = "#282e22",
    -- Text.
    off_white = "#d8ded3",
    -- Selections and highlights.
    maize = "#c4b550",
    -- Highlights' pressed background.
    maize_bg = "#91863c",
    -- Secondary text.
    label = "#a0aa95",
    -- Dimmed list text.
    dim_list_text = "#758666",
    -- Disabled text on raised panels.
    disabled_text_1 = "#75806f",
    -- Disabled text on sunken panels.
    disabled_text_2 = "#282e22",
    -- Online, complete and full states.
    full_green = "#7ea64b",
}

-- Everything OG Steam's look sets. Edit values here; the functions below only hand them to the
-- apps.
local values = {
    -- The true palette: every hue is one of Steam's own colors, the nearest in meaning, so
    -- nothing on the desktop is a color the client never showed. Reds and oranges are the
    -- pressed maize, blues the secondary text, purples the dimmed list text.
    palette = {
        black = steam.dark_green_bg,
        white = steam.off_white,
        red = steam.maize_bg,
        orange = steam.maize_bg,
        yellow = steam.maize,
        lime = steam.maize_bg,
        green = steam.full_green,
        teal = steam.full_green,
        cyan = steam.label,
        sky = steam.label,
        blue = steam.label,
        purple = steam.dim_list_text,
        magenta = steam.dim_list_text,
        pink = steam.maize_bg,
    },
    -- The full palette: Steam's maize and full green, and every other hue a real one at about
    -- their lightness (OKLCH 0.63..0.72) and a lower chroma, so it reads as its color without
    -- leaving the client's muted olive world.
    full_palette = {
        black = steam.dark_green_bg,
        white = steam.off_white,
        red = "oklch(0.63 0.13 30)",
        orange = "oklch(0.70 0.12 62)",
        yellow = steam.maize,
        lime = "oklch(0.72 0.12 115)",
        green = steam.full_green,
        teal = "oklch(0.68 0.08 170)",
        cyan = "oklch(0.72 0.07 200)",
        sky = "oklch(0.70 0.07 230)",
        blue = "oklch(0.65 0.08 255)",
        purple = "oklch(0.65 0.08 300)",
        magenta = "oklch(0.66 0.09 335)",
        pink = "oklch(0.70 0.09 5)",
    },
    mode = "dark",
    -- Alpha of every app's background, where its program can show one. The client's panels
    -- were opaque, and so is the faithful default; the glass looks lower it for a glassy
    -- desktop.
    background_alpha = 1,
    -- The translucent counterparts: `kosm apply og_steam.glass` and `og_steam.full_glass`.
    glass = { background_alpha = 0.5 },
    -- Alpha of Hyprland's fluid jar blur color.
    fluid_jar_alpha = 0.8,
    -- Alpha of Hyprland's aurora blur colors.
    aurora_alpha = 0.6,
    font = {
        -- The first is the main font; apps that support fallbacks get the rest too.
        families = { "Maple Mono NFP", "Cascadia Code NF", "Adwaita Mono" },
        size = 13,
    },
    -- The window frame ran about two pixels - chunkier than the one-pixel bevels inside its
    -- panels - with square corners (`border-radius: 0`).
    border = {
        size = 2,
        -- The focused window's frame, menus, the launcher and notifications: the bevel's bright
        -- edge. Hyprland bevels it with the dark edge too (tweaks.hyprland).
        active = steam.border_bright,
        -- Unfocused windows' frames: the bevel's dark edge.
        inactive = steam.border_dark,
        rounding = 0,
        rounding_power = 2,
    },
    -- Steam's lists and panels sat close together; the gaps stay tight.
    gaps = { inner = 3, outer = 6 },
    -- Space between a terminal's text and its window edge, in pixels.
    padding = 10,
    -- No name: the cursor app's theme, Bibata in the look's colors.
    cursor = { size = 24 },
    -- How translucent windows blur what is behind them: whether at all, how far in pixels and how
    -- many passes, for every app that blurs; only `og_steam.glass` is translucent.
    blur_behind = { enabled = true, size = 20, passes = 4 },
    dimming = { strength = 0.2 },
    -- The client had no drop shadows; neither does its desktop. Raise the range for a modern one.
    shadow = { range = 0, render_power = 4 },
    -- Nor a glow; raise the range for one, in the frame's colors: the bright edge when
    -- focused, the dark one otherwise.
    glow = { range = 0, render_power = 4 },
    -- Hyprland's blur; its colors come from Steam's own (tweaks.hyprland).
    blur = {
        -- Whether, how far and how often to blur come from `blur_behind`, through the base.
        popups = true,
        input_methods = true,
        popups_ignorealpha = 1,
        input_methods_ignorealpha = 1,
        xray = true,
        variant = "frost",
        noise = 0.02,
        contrast = 1,
        brightness = 0.6,
        vibrancy = 1,
        glass = { size = 300, roughness = 0.5 },
        acrylic = { clarity = 0.05 },
        ripple = { strength = 32, width = 64 },
        water = { radius = 10 },
        fluid_jar = { speed = 5, mass = 5.4, precision = 1 },
        aurora = { intensity = 1 },
        haze = { intensity = 1, iridescence = 1 },
    },
    motion_blur = { enabled = true },
    wobble = { mesh = 10, stiffness = 1000, damping = 50, intensity = 0.5 },
}

-- What OG Steam changes in each app, in the look's theme.
local tweaks = {}

-- The most colors a Hyprland gradient holds.
local gradient_colors = 10

-- A Hyprland gradient of `colors` in order, at `angle` degrees (Hyprland's default without one).
local function gradient(colors, angle)
    local slots = {}
    for index = 1, gradient_colors do slots[index] = colors[index] or kosm.null end
    return { colors = slots, angle = angle or kosm.null, extra_colors = 0 }
end

-- Steam beveled every window with two border colors: the focused window's border is the
-- bevel's bright edge on its top and left, the dark one on its bottom and right. Hyprland
-- blends a gradient's stops evenly and weighs the angle's axes after stretching each to the
-- window, so the trick is two tricks: five stops of each color, for a cut as hard as its ten
-- colors allow, and 30 deg - where the sine is a half, the axes weigh even and the cut runs
-- from corner to corner on every shape of window. The frame snaps, never animates; no glow
-- and no shadow (`values`). The blur is colored from the maize and the panel green. Hyprland
-- renders text with Pango, which takes a comma separated list of fallbacks.
function tweaks.hyprland(app)
    local bright, dark_edge = steam.border_bright, steam.border_dark
    local raised = gradient({ bright, bright, bright, bright, bright, dark_edge, dark_edge, dark_edge, dark_edge, dark_edge }, 30)
    local dark = gradient({ dark_edge })
    app.general.col.active_border = raised
    app.general.col.nogroup_border_active = raised
    app.general.col.nogroup_border = dark
    app.animation = {
        { leaf = "border", enabled = false },
        { leaf = "border_angle", enabled = false },
    }
    app.decoration.dim_strength = values.dimming.strength
    app.decoration.shadow.color = dark
    app.decoration.shadow.color_inactive = dark
    app.decoration.shadow.offset = { x = 0, y = 0 }
    local blur = app.decoration.blur
    -- The base set whether, how far and how often to blur; keep them under the look's blur.
    local enabled, size, passes = blur.enabled, blur.size, blur.passes
    app.decoration.blur = values.blur
    local function kept(value)
        if value == nil then return kosm.null end
        return value
    end
    blur.enabled, blur.size, blur.passes = kept(enabled), kept(size), kept(passes)
    blur.fluid_jar.color = kosm.Color.withAlpha(steam.maize_bg, values.fluid_jar_alpha)
    blur.aurora.color1 = kosm.Color.withAlpha(steam.maize, values.aurora_alpha)
    blur.aurora.color2 = kosm.Color.withAlpha(steam.green_bg, values.aurora_alpha)
    app.decoration.motion_blur = values.motion_blur
    app.decoration.wobble = values.wobble
    app.misc.disable_hyprland_logo = true
    app.misc.disable_splash_rendering = true
    app.misc.splash_font_family = table.concat(values.font.families, ", ")
end

-- The focused window's border is the maize, the others the shared bevel's dark edge; the
-- cursor leaves a trail.
function tweaks.kitty(app)
    app.window.active_border_color = { color = steam.maize }
    app.cursor.cursor_trail = 1
    app.cursor.cursor_trail_start_threshold = { horizontal = 0 }
    app.mouse.url_style = "straight"
end

function tweaks.ghostty(app, theme)
    app.cursor_color = { color = theme.roles.foreground }
    app.cursor_style = "block"
end

-- Buttons sit flat on the translucent background, and the accent of Zen's own CSS is the
-- maize; the profile's accent stays the theme's.
function tweaks.zen(app, theme)
    app.button = theme:asBackground(theme.roles.background)
    app.accent = theme.roles.accent
    local profile = app.profile
    if profile ~= nil then
        profile.prefs.zen.theme.gradient.value = false
        profile.prefs.zen.view.grey_out_inactive_windows = false
        profile.format.color = kosm.ColorFormat.hex8
    end
end

function tweaks.foot(app)
    app.cursor.style = "beam"
end

function tweaks.equibop(app, theme)
    app.colors.outline = theme.roles.accent
end

-- In Steam's own friends list online was plain text and in-game the maize.
function tweaks.adwsteamgtk(app)
    app.colors.user_online = steam.off_white
end

-- The second accent is Steam's full green; headings step down from large to the font size.
function tweaks.hyprtoolkit(app)
    app.accent_secondary = steam.full_green
    app.h1_size = 25
    app.h2_size = 16
    app.h3_size = values.font.size
    app.font_size = 11
    app.small_font_size = 9
end

-- Toolbars show large icons only, and buttons and menus no images.
function tweaks.gtk(app)
    app.settings.gtk_toolbar_style = "icons"
    app.settings.gtk_toolbar_icon_size = "large_toolbar"
    app.settings.gtk_button_images = false
    app.settings.gtk_menu_images = false
end

-- Hover outlines are Steam's raised panel color.
function tweaks.kde(app)
    for _, set in ipairs({ "window", "view", "button", "selection", "tooltip", "complementary", "header", "header_inactive" }) do
        app[set].decoration_hover = steam.light_green_bg
    end
end

-- The disabled accent is dimmed like the rest of the disabled colors.
function tweaks.qtct(app, theme)
    if app.disabled ~= nil then app.disabled.accent = theme.variations.state.disabled:apply(theme.roles.accent) end
end

-- Selections are the maize; other borders are the bevel's dark edge.
function tweaks.counter_strike(app)
    app.colors.border_dark = steam.border_dark
end

-- Blender fills pressed buttons, sliders and highlighted menu items with the accent, so the
-- widgets take a darker accent, dark enough for the light text on them. Everything else keeps
-- the base's app: the accent itself for outlines, the text cursor and active items in editors,
-- and the shared rounding and shadow. The outline around selected objects is a pixel wider
-- than the 1-pixel borders, so it reads in the viewport. It darkens the accent of the theme it
-- is given, so it runs last.
function tweaks.blender(app, theme)
    theme.roles.accent = theme.variations.lightness.darker:apply(theme.roles.accent)
    app.widgets = kosm_blender.from(theme).widgets
    app.editors.view_3d.outline_width = 5
end

-- The apps in the order their tweaks run.
local tweaked_apps = { "hyprland", "kitty", "ghostty", "zen", "foot", "equibop", "adwsteamgtk", "hyprtoolkit", "gtk", "kde", "qtct", "counter_strike", "blender" }

-- Each app the base holds, changed by its tweak in `theme`, which blender may change.
local function tweak(base, theme)
    for _, name in ipairs(tweaked_apps) do
        local app = base[name]
        if app ~= nil then tweaks[name](app, theme) end
    end
end

-- `palette` in `mode` with the maize as the accent and Steam's full green as the second
-- highlight, over backgrounds of `background_alpha`. The third highlight is the secondary
-- text, not the magenta, which the true palette dims.
local function themeFor(palette, mode, name, background_alpha)
    local theme = kosm.Theme.from({
        palette = palette,
        mode = mode,
        roles = { accent = palette.yellow, secondary = palette.green, tertiary = steam.label, link = palette.green },
        -- Maize and full green instead of the default orange and green.
        code = { number = palette.yellow, constant = palette.yellow, string = palette.green },
    })
    theme.name = name
    theme.background_alpha = background_alpha
    return theme
end

-- OG Steam's look in `theme`: its fonts, shared values and app changes.
local function lookFor(theme)
    return {
        theme = theme,
        fonts = { families = values.font.families, size = values.font.size },
        values = {
            border_size = values.border.size,
            borders = { active = { color = values.border.active }, inactive = { color = values.border.inactive } },
            rounding = values.border.rounding,
            rounding_power = values.border.rounding_power,
            gaps = { inner = values.gaps.inner, outer = values.gaps.outer },
            padding = values.padding,
            shadow = { range = values.shadow.range, render_power = values.shadow.render_power },
            glow = { range = values.glow.range, render_power = values.glow.render_power },
            cursor = values.cursor,
            blur = values.blur_behind,
        },
    }
end

-- The `apps` chosen wearing `look` in `theme`, then OG Steam's changes to single apps.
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
    --- The base's `apps` wearing `look`, with OG Steam's changes to single apps, in place of
    --- `kosm_base.from`.
    from = kosm.takes(kosm_base.Look, kosm_base.Apps, function(look, apps) return wear(look, look.theme, apps) end),
    --- The same in `theme` instead of the look's own, as `kosm_base.fromTheme`.
    fromTheme = kosm.takes(kosm_base.Look, kosm.Theme, kosm_base.Apps, wear),
    --- OG Steam's look, for any kosmos built on the base.
    look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(values.palette, values.mode, "OG Steam", values.background_alpha)) end),
    --- OG Steam's look in glass: the same, translucent.
    glass_look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(values.palette, values.mode, "OG Steam Glass", values.glass.background_alpha)) end),
    --- OG Steam's full look: Steam's colors plus muted real hues for everything Steam lacked.
    full_look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(values.full_palette, values.mode, "OG Steam Full", values.background_alpha)) end),
    --- OG Steam's full look in glass: the same, translucent.
    full_glass_look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(values.full_palette, values.mode, "OG Steam Full Glass", values.glass.background_alpha)) end),
    --- OG Steam alone: its look on the base, nothing personal.
    kosmos = kosm.value(Base, function() return from(og_steam.look()) end),
    --- OG Steam in glass: `kosm apply og_steam.glass`.
    glass = kosm.value(Base, function() return from(og_steam.glass_look()) end),
    --- OG Steam with the full palette: `kosm apply og_steam.full`.
    full = kosm.value(Base, function() return from(og_steam.full_look()) end),
    --- OG Steam with the full palette, in glass: `kosm apply og_steam.full_glass`.
    full_glass = kosm.value(Base, function() return from(og_steam.full_glass_look()) end),
}
