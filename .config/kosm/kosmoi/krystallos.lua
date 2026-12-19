-- Krystallos (κρύσταλλος, ice), the sea of glass like crystal before the Throne (Rev 4:6).

local palettes = {
    dark = {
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
    light = {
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
}

local background_alpha = 0.5

local look = {
    fonts = {
        -- Font and fallbacks
        families = {
            "Maple Mono NFP",
            "Cascadia Code NF",
            "Adwaita Mono",
        },
        size = 13,
    },
    values = {
        border_size = 2,
        borders = {
            active = { role = "accent" },
            inactive = { inactive_role = "secondary" },
        },
        rounding = 10,
        rounding_power = 2.5,
        gaps = {
            inner = 5,
            outer = 10,
        },
        padding = 10,
        shadow = {
            enabled = true,
            range = 10,
            render_power = 3,
            active = { color = palettes.dark.black },
            inactive = { color = palettes.dark.black },
        },
        glow = {
            enabled = false,
            range = 10,
            render_power = 3,
        },
        blur = {
            enabled = true,
            size = 20,
            passes = 4,
        },
        cursor = {
            size = 24,
        },
    },
}

local hyprland = {
    dim_strength = 0.2,
    fluid_jar_alpha = 0.8,
    aurora_alpha = 0.6,
    blur = {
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

local tweaks = {}

function tweaks.hyprland(app, theme)
    local lightness = theme.variations.lightness
    local Gradient = kosm_hyprland.values.Gradient
    app.general.col.nogroup_border_active = Gradient.solid(theme.roles.accent)
    app.general.col.nogroup_border = Gradient.solid(theme.variations.state.inactive:apply(theme.roles.secondary))
    app.decoration.dim_strength = hyprland.dim_strength
    app.decoration.shadow.offset = { x = 0, y = 0 }
    local blur = app.decoration.blur
    for key, value in pairs(hyprland.blur) do blur[key] = value end
    blur.fluid_jar.color = lightness.dark:apply(theme.roles.accent):withAlpha(hyprland.fluid_jar_alpha)
    blur.aurora.color1 = kosm.Color.withAlpha(theme.roles.accent, hyprland.aurora_alpha)
    blur.aurora.color2 = lightness.dark:apply(theme.palette.purple):withAlpha(hyprland.aurora_alpha)
    app.decoration.motion_blur = hyprland.motion_blur
    app.decoration.wobble = hyprland.wobble
    app.misc.splash_font_family = table.concat(look.fonts.families, ", ")
end

function tweaks.kitty(app)
    app.cursor.cursor_trail = 1
    app.cursor.cursor_trail_start_threshold = { horizontal = 0 }
    app.mouse.url_style = "straight"
end

function tweaks.ghostty(app, theme)
    app.cursor_color = { color = theme.roles.foreground }
    app.cursor_style = "block"
end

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

function tweaks.hyprtoolkit(app, theme)
    app.accent_secondary = theme.roles.secondary
end

function tweaks.gtk(app)
    app.settings.gtk_toolbar_style = "icons"
    app.settings.gtk_toolbar_icon_size = "large_toolbar"
    app.settings.gtk_button_images = false
    app.settings.gtk_menu_images = false
end

function tweaks.kde(app, theme)
    for _, set in ipairs({ "window", "view", "button", "selection", "tooltip", "complementary", "header", "header_inactive" }) do
        app[set].decoration_hover = theme.roles.secondary
    end
end

function tweaks.qtct(app, theme)
    if app.disabled ~= nil then app.disabled.accent = theme.variations.state.disabled:apply(theme.roles.accent) end
end

function tweaks.counter_strike(app, theme)
    app.colors.border_dark = theme.roles.secondary
end

function tweaks.blender(app, theme)
    local darker = theme:copy()
    darker.roles.accent = theme.variations.lightness.darker:apply(theme.roles.accent)
    app.widgets = kosm_blender.from(darker).widgets
    app.editors.view_3d.outline_width = 5
end

local function tweak(base, theme)
    for name, change in pairs(tweaks) do
        local app = base[name]
        if app ~= nil then change(app, theme) end
    end
end

local function themeFor(palette, mode, name)
    local theme = kosm.Theme.from({
        palette = palette,
        mode = mode,
        roles = { accent = palette.blue, secondary = palette.cyan, link = palette.cyan },
        code = { number = palette.blue, constant = palette.blue, string = palette.cyan },
    })
    theme.name = name
    theme.background_alpha = background_alpha
    return theme
end

local function lookFor(theme)
    return { theme = theme, fonts = look.fonts, values = look.values }
end

local function wear(look, theme, apps)
    local base = kosm_base.fromTheme(look, theme, apps)
    tweak(base, theme)
    return { base = base }
end

local function from(look)
    return wear(look, look.theme, { except = { "counter_strike", "counter_strike_2", "oh_my_posh" } })
end

--- The base's apps.
local Base = {
    base = kosm.optional(kosm_base.Base),
}

return {
    Base = Base,
    --- The base's `apps` wearing `look`, with Krystallos' changes to single apps, in place of
    --- `kosm_base.from`.
    from = kosm.takes(kosm_base.Look, kosm_base.Apps, function(look, apps) return wear(look, look.theme, apps) end),
    --- The same in `theme` instead of the look's own, as `kosm_base.fromTheme`.
    fromTheme = kosm.takes(kosm_base.Look, kosm.Theme, kosm_base.Apps, wear),
    --- Krystallos' look, for any kosmos built on the base.
    look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(palettes.dark, "dark", "Krystallos")) end),
    --- Krystallos' light look: the same, in its light palette.
    light_look = kosm.value(kosm_base.Look, function() return lookFor(themeFor(palettes.light, "light", "Krystallos Light")) end),
    --- Krystallos alone: its look on the base, nothing personal.
    kosmos = kosm.value(Base, function() return from(krystallos.look()) end),
    --- Krystallos alone, light: `kosm apply krystallos.light`.
    light = kosm.value(Base, function() return from(krystallos.light_look()) end),
}
