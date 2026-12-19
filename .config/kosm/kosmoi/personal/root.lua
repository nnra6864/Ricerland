-- My own kosmos: a look on the base kosmos, plus what is personal: the keyboard, the editor,
-- where things live on this machine, and how the desktop behaves. `kosmos` wears Krystallos
-- (`kosm apply personal`), `light` its light look (`personal.light`); the groups everforest.lua,
-- catppuccin.lua and og_steam.lua wear Everforest's six styles, Catppuccin's four flavors and
-- OG Steam's two through `wearing`; `image` takes its colors and look from a picture, a random
-- wallpaper by default (`--colors-only true`: only its colors); `themed` wears any theme a script
-- gives it (nord.lua).

-- Keyboard layouts in switching order, each with an optional XKB variant.
local keyboard = { layouts = {
    { layout = "us_srb" },
    { layout = "ru" },
    { layout = "rs", variant = "latin" },
    { layout = "rs" },
} }

-- Where Steam keeps the games, for the game apps.
local steam_library = "~/Data/SteamLibrary/steamapps/common"

-- Counter-Strike 2 is left out for now: its font file makes Steam validate the game.
local chosen_apps = { except = { "counter_strike_2" } }

-- Where my wallpapers live.
local wallpapers_folder = "~/Pictures/Backgrounds/"

-- Each look's wallpaper, from my backgrounds. Light looks share the one bright picture.
local wallpapers = {
    krystallos = wallpapers_folder .. "Kyanos/Misty_Cloudy_Mountain.jxl",
    everforest = wallpapers_folder .. "EnchantingForestCampingBonfire.jxl",
    catppuccin = wallpapers_folder .. "CatppuccinCityLandscape.jxl",
    og_steam = wallpapers_folder .. "CS_1.6_Menu.jxl",
    light = wallpapers_folder .. "Frost/SnowyNordicMountains.jxl",
}

-- A list to try in an icon change below.
local example_colors = { "#2e8799", "#a3c5cc" }

-- My changes to each look's icons, run after the look's own, in the theme worn.
local icons = {
    -- Krystallos' icons. To try a mode:
    -- set.all = { theme = theme, colors = { only = example_colors }, mode = { blend = 0.5 } }
    krystallos = function(set, theme) end,
    -- Everforest's icons. To try a mode:
    -- set.all = { theme = theme, colors = { except = { "yellow", "orange" } }, mode = "hue" }
    everforest = function(set, theme) end,
    -- Catppuccin's icons. To try a mode:
    -- set.all = { theme = theme, colors = { only = example_colors }, mode = "nearest", grays = "match" }
    catppuccin = function(set, theme) end,
    -- OG Steam's icons. To try a mode:
    -- set.all = { theme = theme, colors = { only = example_colors }, mode = { blend = 0.5 } }
    og_steam = function(set, theme) end,
}

local rounding_curve = { x1 = 0, y1 = 0.75, x2 = 0.25, y2 = 1 }
local gaps_curve = { x1 = 0, y1 = 0.5,  x2 = 1,    y2 = 0.5 }
local border_curve   = { x1 = 0, y1 = 0.5,  x2 = 1,    y2 = 0.5 }
local padding_curve  = { x1 = 0, y1 = 0.75, x2 = 0.25, y2 = 1 }
local shadow_curve   = { x1 = 1, y1 = 0.5,  x2 = 1,    y2 = 0.5 }
local glow_curve     = { x1 = 0, y1 = 0.5,  x2 = 1,    y2 = 0.5 }

-- How `kosm apply personal.image` takes the colors from the picture.
local image = {
    -- The name programs show for the kosmos.
    name = "Image",
    -- With `--colors-only true`, how opaque the apps' backgrounds are, 0 (clear) to 1. Left out:
    -- Krystallos' own.
    -- background_alpha = 0.5,
    -- Without `--colors-only`, how each value follows what the picture is like: a `range` it
    -- stays in (`{ min = n, max = n }` pins it), a `curve` bending it (`kosm.Curve.ease_out_expo.bezier`,
    -- straight by default) and the traits it is mixed `from`, each `{ weight, low, high }`
    -- (low above high for a trait pushing it down). Left out: kosm_base's defaults, whose
    -- ranges are shown here.
    mapping = {
        -- How opaque backgrounds are: higher for busy pictures, lower for flat or blurry ones,
        -- raised until text reads.
        -- alpha = { range = { min = 0.6, max = 1 } },
        -- Blur in pixels (0 is off) and passes: the least that keeps text readable.
        -- blur_size = { min = 0, max = 10 },
        -- blur_passes = { min = 2, max = 4 },
        -- Rounder for softer and blurrier pictures, square for crisp ones; 2 is a circle for
        -- the power.
        -- Eases out: rises fast for slightly soft pictures, then levels off.
        rounding       = { range = { min = 0, max = 16 }, curve = rounding_curve },
        rounding_power = { range = { min = 2, max = 4 },  curve = rounding_curve },
        -- Smaller for busier pictures.
        gaps_inner = { range = { min = 2, max = 10 }, curve = gaps_curve },
        gaps_outer = { range = { min = 4, max = 20 }, curve = gaps_curve },
        -- Thinner borders, roomier padding and wider, softer shadows for softer pictures.
        border_size = { range = { min = 1, max = 3 }, curve = border_curve },
        padding = { range = { min = 5, max = 20 }, curve = padding_curve },
        shadow_range        = { range = { min = 0, max = 20 }, curve = shadow_curve },
        shadow_render_power = { range = { min = 2, max = 4 },  curve = shadow_curve },
        -- A glow inside windows, wider the more the picture glows (0 is off), in its glow's
        -- color unless `glow_color = false`.
        glow_range        = { range = { min = 0, max = 20 }, curve = glow_curve },
        glow_render_power = { range = { min = 2, max = 4 },  curve = glow_curve },
        -- glow_color = true,
    },
    options = {
        -- "readable", "literal", "vivid" or "muted".
        style = "readable",
        -- "dark" or "light"; left out, light for a picture brighter than `light_above`.
        mode = "dark",
        light_above = 0.6,
        -- Hues the picture lacks: "extracted" (left to mixing), "semantic" (red, yellow and
        -- green made up) or "complete" (all made up).
        fill = "extracted",
        -- Made-up hues' lightness and chroma: "neighbours" or "uniform".
        tone = "neighbours",
        -- How far made-up hues turn toward the accent, 0..1.
        tint = 0,
        fallback_chroma = 0.12,
        -- The accent: "vivid" (share times chroma) or "dominant" (share alone).
        accent_by = "vivid",
        secondary_distance = 60,
        black_percentile = 0.01,
        white_percentile = 0.99,
        minimum_chroma = 0.03,
        minimum_share = 0.01,
        minimum_contrast = 4.5,
        foreground_contrast = 7,
        vivid_chroma = 1.3,
        muted_chroma = 0.6,
    },
}

-- What I change in single apps.
local tweaks = {}

-- A plugin's settings, written only while Hyprland has that plugin loaded: Hyprland rejects
-- the settings of a plugin it doesn't know.
local function plugin(name, settings)
    return {
        path = "plugin." .. name,
        value = kosm.joined({ kosm.raw("hl.plugin." .. name .. " ~= nil and "), settings, kosm.raw(" or nil") }),
    }
end

-- How Hyprland behaves for me on `host` (nil: no machine in particular): the scrolling layout,
-- input, focus and the dynamic cursors plugin; kosm writes it whole into kosm.lua, which
-- hyprland.lua loads.
function tweaks.hyprland(app, look, host)
    app.target = { generate = "~/.config/hypr/kosm.lua" }

    app.general.layout = "scrolling"
    app.general.allow_tearing = true
    app.general.resize_on_border = true
    app.general.extend_border_grab_area = 10
    app.general.snap = { enabled = true, respect_gaps = true }

    app.misc.animate_manual_resizes = true
    app.misc.animate_mouse_windowdragging = true
    app.misc.close_special_on_empty = false
    app.misc.initial_workspace_tracking = "disabled"
    app.misc.middle_click_paste = false
    app.misc.enable_anr_dialog = false

    app.input.repeat_delay = 300
    app.input.accel_profile = "flat"
    app.input.touchpad = { disable_while_typing = false }

    app.scrolling = {
        fullscreen_on_one_column = false,
        column_width = host == "synekdemos" and 1.0 or 0.5,
        focus_fit_method = host == "synekdemos" and "center" or "clamped_center",
        follow_focus = "soft",
        follow_min_visible = 1,
        wrap_focus = false,
        wrap_swapcol = false,
        explicit_column_widths = "0.249, 0.332, 0.499, 0.665, 0.749, 1.0",
    }

    app.binds = { scroll_event_delay = 1, hide_special_on_workspace_change = true }
    app.render = { direct_scanout = "auto", use_fp16 = "enable" }
    app.ecosystem = { no_update_news = true, no_donation_nag = true }

    app.extra = {
        plugin("dynamic_cursors", {
            enabled = true,
            mode = "rotate",
            threshold = 1,
            rotate = { length = look.values.cursor.size or 24, offset = 21 },
            shake = { enabled = false },
            hyprcursor = { enabled = true },
        }),
    }
end

-- How my terminals behave, and Ghostty's smooth cursor shader.
function tweaks.terminals(kitty, ghostty, host)
    kitty.mouse.mouse_hide_wait = { seconds = 0 }
    kitty.window.confirm_os_window_close = { windows = 0 }
    kitty.advanced.shell_integration = { no_cursor = true }

    ghostty.focus_follows_mouse = true
    ghostty.window_decoration = "server"
    ghostty.resize_overlay = "never"
    ghostty.custom_shader = { "./shaders/smooth_cursor.glsl" }
    ghostty.custom_shader_animation = { boolean = host == "synekdemos" and false or true }
end

-- Sounds, the bell and font rendering.
function tweaks.gtk(app)
    app.settings.gtk_sound_theme_name = "freedesktop"
    app.settings.gtk_enable_event_sounds = false
    app.settings.gtk_enable_input_feedback_sounds = false
    app.settings.gtk_error_bell = true
    app.settings.gtk_xft_antialias = true
    app.settings.gtk_xft_hinting = true
    app.settings.gtk_xft_hintstyle = "hintslight"
    app.settings.gtk_xft_rgba = "rgb"
end

-- How much lighter, in OKLCH lightness, each fastfetch usage state is than the one below it.
local state_step = 0.15

-- My fastfetch: the Orthodox logo with the color rows from logo.sh, icon keys, snowflake bars,
-- and boxed System, Hardware and Memory sections.
function tweaks.fastfetch(app)
    app.logo.type = "command_raw"
    app.logo.source = "sh ~/.config/fastfetch/logo.sh"
    app.logo.padding = { top = 7, right = 3, left = 3 }

    app.display.separator = "  ⪧"
    app.display.key = { width = 8, type = "icon", padding_left = 2 }
    app.display.bar.width = 20
    app.display.bar.char = { elapsed = "❆", total = "❄" }
    app.display.percent.type = 3
    -- Bars take the usage state's color, which starts at the keys' accent and lightens per state.
    app.display.bar.color.elapsed = kosm.null
    local accent = app.display.color.keys
    app.display.percent.color = {
        green = accent,
        yellow = kosm.Modifier.apply({ lightness = state_step }, accent),
        red = kosm.Modifier.apply({ lightness = 2 * state_step }, accent),
    }

    app.modules = {
        { type = "title", format = "╭─── {#94}System{#} ────────────────────────────────────────────╮" },
        { type = "os", format = "{2}" },
        { type = "kernel", format = "{2}" },
        { type = "shell", format = "{1}" },
        { type = "terminal", format = "{3}" },
        { type = "wm", format = "{2}" },
        { type = "font", format = "{1}" },
        { type = "cursor", format = "{1} ({2})" },
        { type = "packages", format = "{pacman} pacman, {flatpak-system} flatpak-system, {flatpak-user} flatpak-user" },
        { type = "localip", format = "" },
        { type = "title", format = "├─── {#94}Hardware{#} ──────────────────────────────────────────┤" },
        { type = "display", format = "{6} {1}x{2}@{3}" },
        { type = "host", format = "{2}" },
        { type = "cpu", format = "{1}" },
        { type = "gpu", format = "{1} {2}" },
        { type = "title", format = "├──── {#94}Memory{#} ───────────────────────────────────────────┤" },
        { type = "memory", format = "{4} {1} / {2}" },
        { type = "disk", format = "{13} {1} / {2}" },
        { type = "zpool", format = "" },
        { type = "title", format = "╰─── ≺ {#94}{user-name}{#} ☦ {#94}{host-name}{#} ≻ ─────────────────────────────────────╯" },
    }
end

-- How much darker or lighter, in OKLCH lightness, each shade of my prompt is than the next.
local shade_step = 0.07

-- `color` lightened by `steps` steps, darkened when negative, its chroma scaled with its
-- lightness so darker shades are duller and lighter ones richer.
local function shade(color, steps)
    local lightness = color.lightness + shade_step * steps
    return color:with({ lightness = lightness, chroma = color.chroma * lightness / color.lightness })
end

-- The theme's foreground or background, whichever reads better on `background`.
local function textOn(theme, background)
    return kosm.Modifier.apply({ contrast = { dark = theme.roles.background, light = theme.roles.foreground } }, background)
end

-- Each prompt background's palette name; each comes with `on-<name>`, its text color.
local background_names = { "accent-dark", "accent-light", "accent-lighter", "git-changed", "git-diverged", "git-ahead", "git-behind" }

-- The prompt's own palette names: each background with `on-<name>`, its text color, plus
-- `on-accent` for the app's own `accent`, and `root`.
local function paletteFor(theme)
    local accent = theme.roles.accent
    local palette = theme.palette
    local backgrounds = {
        shade(accent, -1),
        shade(accent, 1),
        shade(accent, 2),
        shade(palette.cyan, -1),
        shade(palette.purple, -1),
        shade(palette.green, -1),
        shade(palette.yellow, -1),
    }
    local entries = {}
    for index, name in ipairs(background_names) do
        table.insert(entries, { name = name, color = backgrounds[index] })
        table.insert(entries, { name = "on-" .. name, color = textOn(theme, backgrounds[index]) })
    end
    -- Root's red sits on the accent, so it is darkened further when that text is dark.
    local light_text_on_accent = textOn(theme, accent).lightness > accent.lightness
    table.insert(entries, { name = "on-accent", color = textOn(theme, accent) })
    table.insert(entries, { name = "root", color = shade(theme.roles.error, light_text_on_accent and -1 or -3) })
    return entries
end

-- My prompt: time, OS, user and host, path and git as diamonds in shades of the accent going
-- lighter left to right, git's state in darkened palette colors, and the user in a darker
-- error color when root. Each segment's text is the foreground or the background, whichever
-- reads better on that segment's color.
function tweaks.oh_my_posh(app, theme)
    app.file = "~/.config/oh-my-posh/kosm.json"
    app.streaming = kosm.null
    app.final_space = true
    app.console_title_template = "{{if .Root}} \u{26a1} {{end}}{{.Folder | replace \"~\" \"\u{f015}\"}} @ {{.HostName}}"
    app.custom = paletteFor(theme)
    app.blocks = { { segments = {
        {
            type = "time",
            style = "diamond",
            foreground = { palette = "on-accent-dark" },
            background = { palette = "accent-dark" },
            leading_diamond = "\u{e0b6}",
            trailing_diamond = "\u{e0b0}",
            template = "\u{1f570}  \u{e0b1} {{ .CurrentDate | date .Format }} ",
            options = { { path = "time_format", value = "15:04:05" } },
        },
        {
            type = "os",
            style = "diamond",
            foreground = { palette = "on-accent" },
            background = { palette = "accent" },
            leading_diamond = "\u{e0d7}",
            template = " {{ .Icon }} \u{e0b1} ",
        },
        {
            type = "session",
            style = "diamond",
            foreground = { palette = "on-accent" },
            foreground_templates = { "{{ if .Root }}p:root{{ end }}" },
            background = { palette = "accent" },
            trailing_diamond = "\u{e0b0}",
            template = "{{ if .SSHSession }}\u{eba9} {{ end }}{{ .UserName }} \u{2626} {{ .HostName }} ",
        },
        {
            type = "path",
            style = "diamond",
            foreground = { palette = "on-accent-light" },
            background = { palette = "accent-light" },
            leading_diamond = "\u{e0d7}",
            trailing_diamond = "\u{e0b0}",
            template = " {{ .Path }} ",
            options = {
                { path = "folder_icon", value = "\u{f114} " },
                { path = "folder_separator_icon", value = " \u{e0b1} " },
                { path = "home_icon", value = "\u{eb06}" },
                { path = "style", value = "unique" },
                { path = "max_depth", value = 1 },
            },
        },
        {
            type = "git",
            style = "diamond",
            foreground = { palette = "on-accent-lighter" },
            foreground_templates = {
                "{{ if or (.Working.Changed) (.Staging.Changed) }}p:on-git-changed{{ end }}",
                "{{ if and (gt .Ahead 0) (gt .Behind 0) }}p:on-git-diverged{{ end }}",
                "{{ if gt .Ahead 0 }}p:on-git-ahead{{ end }}",
                "{{ if gt .Behind 0 }}p:on-git-behind{{ end }}",
            },
            background = { palette = "accent-lighter" },
            background_templates = {
                "{{ if or (.Working.Changed) (.Staging.Changed) }}p:git-changed{{ end }}",
                "{{ if and (gt .Ahead 0) (gt .Behind 0) }}p:git-diverged{{ end }}",
                "{{ if gt .Ahead 0 }}p:git-ahead{{ end }}",
                "{{ if gt .Behind 0 }}p:git-behind{{ end }}",
            },
            powerline_symbol = "\u{e0b0}",
            leading_diamond = "\u{e0d7}",
            trailing_diamond = "\u{e0b0}",
            template = " {{ .UpstreamIcon }} \u{e0b1} {{ .HEAD }}{{ if .Staging.Changed }} \u{e0b1} \u{f046} {{ .Staging.String }}{{ end }}{{ if and (.Working.Changed) (.Staging.Changed) }} \u{e0b1} |{{ end }}{{ if .Working.Changed }} \u{e0b1} \u{f044} {{ .Working.String }}{{ end }}{{ if gt .StashCount 0 }} \u{e0b1} \u{eb4b} {{ .StashCount }}{{ end }} ",
            options = {
                { path = "fetch_stash_count", value = true },
                { path = "fetch_status", value = true },
                { path = "fetch_upstream_icon", value = true },
            },
        },
    } } }
end

function tweaks.zen(app)
    app.tab_bar_width = 500
    app.compact_sidebar = { fill = "solid" }
end

function tweaks.nvim(app)
    local line = app.terminal.br_black
    app.groups = {
        -- The focused picker's cursor line stands out like the completion menu's selection.
        { name = "SnacksPickerListCursorLine", highlight = { link = "PmenuSel" } },
        -- The pinned context is transparent like the code, so a line marks where it ends.
        { name = "TreesitterContextBottom", highlight = { underline = true, sp = line } },
        { name = "TreesitterContextLineNumberBottom", highlight = { underline = true, sp = line } },
    }
end

-- My settings of single apps in `theme` on `host`, the look's icons through `tweakIcons`, and
-- `wallpaper` on every monitor.
local function personalize(base, look, theme, tweakIcons, wallpaper, host)
    local beautyline = kosm.get(base, "icons.icons.beautyline")
    if beautyline ~= nil then tweakIcons(beautyline, theme) end
    tweaks.hyprland(base.hyprland, look, host)
    tweaks.terminals(base.kitty, base.ghostty, host)
    tweaks.gtk(base.gtk)
    tweaks.fastfetch(base.fastfetch)
    tweaks.oh_my_posh(base.oh_my_posh, theme)
    tweaks.zen(base.zen)
    tweaks.nvim(base.nvim)
    base.qtct.qt6ct.style = "Breeze"
    base.hyprpaper.splash = false
    base.hyprpaper.wallpapers = { { path = wallpaper } }
    base.counter_strike.file = steam_library .. "/Half-Life/valve/resource/TrackerScheme.res"
    if base.counter_strike_2 ~= nil then
        base.counter_strike_2.file = steam_library .. "/Counter-Strike Global Offensive/game/core/panorama/fonts/conf.d/42-repl-global.conf"
    end
end

-- `base` with my keyboard and editor.
local function setMySettings(base)
    base:setSettings({ keyboard = keyboard, editor = "nvim" })
end

-- The base in `look` through its package `wearer` (`krystallos`), with my keyboard and editor,
-- then my settings of single apps on `host`, of the look's icons and its wallpaper.
local function wearing(look, wearer, tweakIcons, wallpaper, host)
    local base = wearer.from(look, chosen_apps).base
    setMySettings(base)
    personalize(base, look, look.theme, tweakIcons, wallpaper, host)
    return { base = base }
end

-- The base in `look` with the theme built from `input`, named `name`, then the same as
-- `wearing`, with Krystallos' icons.
local function wearingTheme(look, input, name, background_alpha, wallpaper, host)
    local theme = kosm.Theme.from(input)
    theme.name = name
    theme.background_alpha = background_alpha or look.theme.background_alpha
    local base = krystallos.fromTheme(look, theme, chosen_apps).base
    setMySettings(base)
    personalize(base, look, theme, icons.krystallos, wallpaper, host)
    return { base = base }
end

-- Krystallos' look for a theme in `mode`.
local function krystallosIn(mode)
    if mode == "light" then return krystallos.light_look() end
    return krystallos.look()
end

-- Krystallos' look with its colors, translucency, blur, shapes and glow taken from `picture`,
-- as `image.mapping` says, named `image.name`.
local function lookFromImage(picture)
    local input = picture:themeInput(image.options)
    local look = kosm_base.Look.fromImage(krystallosIn(input.mode), picture, image.options, image.mapping)
    look.theme.name = image.name
    return look
end

--- The base's apps.
local Base = {
    base = kosm.optional(kosm_base.Base),
}

-- My machines, as kosm.enum names them.
local hosts = { "nous", "egregoros", "ergasterion", "synekdemos" }

--- The machine kosm runs on: `--host <name>` applies as if on another one.
local HostParams = {
    --- The machine, filled from its hostname.
    host = kosm.enum(hosts)("nous"),
}

--- `--wallpaper <file or folder>` takes the look from another picture; `--colors-only true`
--- takes only its colors.
local Params = {
    --- The machine, filled from its hostname.
    host = kosm.enum(hosts)("nous"),
    --- The picture the look comes from, and the wallpaper. A folder: a random picture in it or
    --- its subfolders, a new one on every apply.
    wallpaper = kosm.default(kosm.Image, { path = wallpapers_folder }),
    --- Take only the colors from the picture, keeping Krystallos' translucency, blur and shapes.
    colors_only = kosm.boolean(false),
}

--- `--on <kosmos>` builds on another of my kosmoi.
local FrozenParams = {
    --- The kosmos this one builds on.
    on = kosm.kosmos(Base, "personal.nord"),
}

return {
    Base = Base,
    Params = Params,
    HostParams = HostParams,
    FrozenParams = FrozenParams,
    --- Krystallos on my base: `kosm apply personal`.
    kosmos = kosm.takes(HostParams, function(params)
        return wearing(krystallos.look(), krystallos, icons.krystallos, wallpapers.krystallos, params.host)
    end),
    --- Krystallos' light look on my base: `kosm apply personal.light`.
    light = kosm.takes(HostParams, function(params)
        return wearing(krystallos.light_look(), krystallos, icons.krystallos, wallpapers.light, params.host)
    end),
    --- `look` on my base, with the icons and wallpaper of the looks named `name` (`everforest`,
    --- `catppuccin`, `og_steam`), the bright picture for a light look. For the groups:
    --- `personal.wearing(everforest.hard_look(), "everforest")`.
    wearing = kosm.takes(kosm_base.Look, kosm.text, function(look, name)
        local wallpaper = look.theme.mode == "light" and wallpapers.light or wallpapers[name]
        local wearer = ({ everforest = everforest, catppuccin = catppuccin, og_steam = og_steam })[name]
        if wearer == nil then error("personal.wearing: no look package named '" .. name .. "'") end
        return wearing(look, wearer, icons[name], wallpaper)
    end),
    --- Krystallos' fonts with colors, translucency, blur and shapes taken from a picture, by
    --- default a random one of my wallpapers: `kosm apply personal.image`. `--colors-only true`
    --- keeps Krystallos' values and takes only the colors.
    image = kosm.takes(Params, function(params)
        if params.colors_only then
            local input = params.wallpaper:themeInput(image.options)
            return wearingTheme(krystallosIn(input.mode), input, image.name, image.background_alpha, params.wallpaper.path, params.host)
        end
        return wearing(lookFromImage(params.wallpaper), krystallos, icons.krystallos, params.wallpaper.path, params.host)
    end),
    --- Krystallos' fonts and values in the theme built from `input`, named `name`, with
    --- `wallpaper` on every monitor; Krystallos' light look for a light theme. For scripts:
    --- `personal.themed({ palette = ..., mode = "dark" }, "Nord", "~/Pictures/nord.png")`.
    themed = kosm.takes(kosm.Theme.Input, kosm.text, kosm.text, function(input, name, wallpaper)
        return wearingTheme(krystallosIn(input.mode), input, name, nil, wallpaper)
    end),
    --- Nord (`personal.nord`, a script) with a smaller kitty font: `kosm apply personal.frozen`.
    --- `--on <kosmos>` builds on another of my kosmoi.
    frozen = kosm.takes(FrozenParams, function(params)
        local tree = params.on:tree()
        tree.base.kitty.fonts.font_size = 11
        return tree
    end),
}
