-- Krystallos (κρύσταλλος, ice): the sea of glass like crystal before the Throne (Rev 4:6).
-- A look for the base kosmos: its palette with the blue as the accent and the cyan as the
-- second highlight, translucent backgrounds, its fonts and shared values. The values come
-- first; `tweaks` holds what Krystallos changes in each app. `kosm apply krystallos` is dark,
-- `kosm apply krystallos.light` its light counterpart.

-- Everything Krystallos' look sets. Edit values here; the functions below only hand them to the
-- apps.
local values = {
    palette = {
        black = "#041c26",
        white = "#a3c5cc",
        red = "#993d48",
        orange = "#995b2e",
        yellow = "#7a993d",
        green = "#3d9960",
        cyan = "#2e9990",
        blue = "#2e8799",
        purple = "#4d7399",
        magenta = "#845c99",
    },
    mode = "dark",
    -- Krystallos' light palette: the light mode swaps black and white, so the deep blue-black
    -- is the text and the ice its background, raised to OKLCH lightness 0.93. Every hue is 0.12
    -- darker, chroma and hue kept, so it stays readable on the light background.
    light_palette = {
        black = "#041c26",
        white = "#d8ecf1",
        red = "#721829",
        orange = "#743903",
        yellow = "#587510",
        green = "#08743e",
        cyan = "#00756d",
        blue = "#006375",
        purple = "#2c5175",
        magenta = "#613a74",
    },
    -- Alpha of every app's background, where its program can show one.
    background_alpha = 0.5,
    -- Alpha of Hyprland's fluid jar blur color.
    fluid_jar_alpha = 0.8,
    -- Alpha of Hyprland's aurora blur colors.
    aurora_alpha = 0.6,
    font = {
        -- The first is the main font; apps that support fallbacks get the rest too.
        families = { "Maple Mono NFP", "Cascadia Code NF", "Adwaita Mono" },
        size = 13,
    },
    border = { size = 2, rounding = 10, rounding_power = 2.5 },
    gaps = { inner = 5, outer = 10 },
    -- Space between a terminal's text and its window edge, in pixels.
    padding = 10,
    -- No name: the cursor app's theme, Bibata in the look's colors.
    cursor = { size = 24 },
    -- How translucent windows blur what is behind them: whether at all, how far in pixels and how
    -- many passes, for every app that blurs.
    blur_behind = { enabled = true, size = 20, passes = 4 },
    dimming = { strength = 0.2 },
    shadow = { range = 5, render_power = 4 },
    glow = { range = 5, render_power = 4 },
    -- Hyprland's blur; its colors come from the roles (tweaks.hyprland).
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

-- What Krystallos changes in each app, in the look's theme.
local tweaks = {}

-- The most colors a Hyprland gradient holds.
local gradient_colors = 10

-- A Hyprland gradient of `colors` in order, at `angle` degrees (Hyprland's default without one).
local function gradient(colors, angle)
    local slots = {}
    for index = 1, gradient_colors do slots[index] = colors[index] or kosm.null end
    return { colors = slots, angle = angle or kosm.null, extra_colors = 0 }
end

-- Shadows and windows that can't be grouped are the accent when focused, the others the
-- second highlight dimmed, like the shared borders and glow; the blur is colored from the accent and a dark
-- purple. Hyprland renders text with Pango, which takes a comma separated list of fallbacks.
function tweaks.hyprland(app, theme)
    local lightness = theme.variations.lightness
    local active = gradient({ theme.roles.accent })
    local inactive = gradient({ theme.variations.state.inactive:apply(theme.roles.secondary) })
    app.general.col.nogroup_border_active = active
    app.general.col.nogroup_border = inactive
    app.decoration.dim_strength = values.dimming.strength
    app.decoration.shadow.color = active
    app.decoration.shadow.color_inactive = inactive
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
    blur.fluid_jar.color = lightness.dark:apply(theme.roles.accent):withAlpha(values.fluid_jar_alpha)
    blur.aurora.color1 = kosm.Color.withAlpha(theme.roles.accent, values.aurora_alpha)
    blur.aurora.color2 = lightness.dark:apply(theme.palette.purple):withAlpha(values.aurora_alpha)
    app.decoration.motion_blur = values.motion_blur
    app.decoration.wobble = values.wobble
    app.misc.splash_font_family = table.concat(values.font.families, ", ")
end

-- The cursor leaves a trail.
function tweaks.kitty(app)
    app.cursor.cursor_trail = 1
    app.cursor.cursor_trail_start_threshold = { horizontal = 0 }
    app.mouse.url_style = "straight"
end

function tweaks.ghostty(app, theme)
    app.cursor_color = { color = theme.roles.foreground }
    app.cursor_style = "block"
end

-- Buttons sit flat on the translucent background, and the accent of Zen's own CSS is the
-- foreground; the profile's accent stays the theme's.
function tweaks.zen(app, theme)
    app.button = theme:asBackground(theme.roles.background)
    app.accent = theme.roles.foreground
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

function tweaks.adwsteamgtk(app, theme)
    app.colors.user_online = theme.roles.accent
end

-- The second accent is the second highlight; the font sizes are the base's.
function tweaks.hyprtoolkit(app, theme)
    app.accent_secondary = theme.roles.secondary
end

-- Toolbars show large icons only, and buttons and menus no images.
function tweaks.gtk(app)
    app.settings.gtk_toolbar_style = "icons"
    app.settings.gtk_toolbar_icon_size = "large_toolbar"
    app.settings.gtk_button_images = false
    app.settings.gtk_menu_images = false
end

-- Hover outlines are the second highlight.
function tweaks.kde(app, theme)
    for _, set in ipairs({ "window", "view", "button", "selection", "tooltip", "complementary", "header", "header_inactive" }) do
        app[set].decoration_hover = theme.roles.secondary
    end
end

-- The disabled accent is dimmed like the rest of the disabled colors.
function tweaks.qtct(app, theme)
    if app.disabled ~= nil then app.disabled.accent = theme.variations.state.disabled:apply(theme.roles.accent) end
end

-- Selections are the accent; other borders are the second highlight.
function tweaks.counter_strike(app, theme)
    app.colors.border_dark = theme.roles.secondary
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

-- Each app the base holds, changed by its tweak in the look's theme; the look is a copy for
-- this call, so blender may change its theme.
local function tweak(base, look)
    for _, name in ipairs(tweaked_apps) do
        local app = base[name]
        if app ~= nil then tweaks[name](app, look.theme) end
    end
end

-- `palette` in `mode` with the blue as the accent and the cyan as the second highlight.
local function themeFor(palette, mode, name)
    local theme = kosm.Theme.from({
        palette = palette,
        mode = mode,
        roles = { accent = palette.blue, secondary = palette.cyan, link = palette.cyan },
        -- Blue and cyan instead of the default orange and green.
        code = { number = palette.blue, constant = palette.blue, string = palette.cyan },
    })
    theme.name = name
    theme.background_alpha = values.background_alpha
    return theme
end

-- Krystallos' look in `theme`: its fonts, shared values and app changes.
local function lookFor(theme)
    return {
        theme = theme,
        fonts = { families = values.font.families, size = values.font.size },
        values = {
            border_size = values.border.size,
            -- Focused windows, menus, the launcher and notifications in the accent, the others
            -- in the second highlight, dimmed so they read as unfocused.
            borders = { active = { role = "accent" }, inactive = { inactive_role = "secondary" } },
            rounding = values.border.rounding,
            rounding_power = values.border.rounding_power,
            gaps = { inner = values.gaps.inner, outer = values.gaps.outer },
            padding = values.padding,
            shadow = { range = values.shadow.range, render_power = values.shadow.render_power },
            -- In the borders' colors, the accent when focused and the second highlight otherwise.
            glow = { range = values.glow.range, render_power = values.glow.render_power },
            cursor = values.cursor,
            blur = values.blur_behind,
        },
        tweak = tweak,
    }
end

-- The apps left out need paths or files of a particular machine.
local function from(look)
    return { base = kosm_base.from(look, { except = { "counter_strike", "counter_strike_2", "ohmyposh" } }) }
end

--- The base's apps.
local Base = {
    base = kosm.optional(kosm_base.Base),
}

return {
    Base = Base,
    --- Krystallos' look, for any kosmos built on the base.
    look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(values.palette, values.mode, "Krystallos")) end),
    --- Krystallos' light look: the same, in its light palette.
    light_look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(values.light_palette, "light", "Krystallos Light")) end),
    --- Krystallos alone: its look on the base, nothing personal.
    kosmos = kosm.value(Base, function() return from(krystallos.look()) end),
    --- Krystallos alone, light: `kosm apply krystallos.light`.
    light = kosm.value(Base, function() return from(krystallos.light_look()) end),
}
