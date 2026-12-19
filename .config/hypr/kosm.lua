hl.env("HYPRCURSOR_THEME", "kosm_cursor")
hl.env("XCURSOR_THEME", "kosm_cursor")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("XCURSOR_SIZE", "24")

return {
    general = {
        border_size = 2,
        gaps_in = 5,
        gaps_out = 10,
        col = {
            inactive_border = "#52706dff",
            active_border = "#2e8799ff",
            nogroup_border = "#52706dff",
            nogroup_border_active = "#2e8799ff",
        },
        layout = "scrolling",
        resize_on_border = true,
        extend_border_grab_area = 10,
        allow_tearing = true,
        snap = {
            enabled = true,
            respect_gaps = true,
        },
    },
    decoration = {
        rounding = 10,
        rounding_power = 2.5,
        shadow = {
            enabled = true,
            range = 10,
            render_power = 3,
            color = "#041c26ff",
            color_inactive = "#041c26ff",
            offset = { 0, 0 },
        },
        glow = {
            enabled = false,
            range = 10,
            render_power = 3,
            color = "#2e8799ff",
            color_inactive = "#52706dff",
        },
        dim_strength = 0.2,
        blur = {
            enabled = true,
            variant = "frost",
            size = 20,
            passes = 4,
            xray = true,
            noise = 0.02,
            contrast = 1,
            brightness = 0.6,
            vibrancy = 1,
            popups = true,
            popups_ignorealpha = 1,
            input_methods = true,
            input_methods_ignorealpha = 1,
            glass = {
                size = 300,
                roughness = 0.5,
            },
            acrylic = {
                clarity = 0.05,
            },
            aurora = {
                intensity = 1,
                color1 = "#2e879999",
                color2 = "#31567a99",
            },
            haze = {
                intensity = 1,
                iridescence = 1,
            },
            ripple = {
                strength = 32,
                width = 64,
            },
            water = {
                radius = 10,
            },
            fluid_jar = {
                color = "#00697bcc",
                speed = 5,
                mass = 5.4,
                precision = 1,
            },
        },
        motion_blur = {
            enabled = true,
        },
        wobble = {
            mesh = 10,
            stiffness = 1000,
            damping = 50,
            intensity = 0.5,
        },
    },
    input = {
        kb_layout = "us_srb,ru,rs,rs",
        kb_variant = ",,latin,",
        repeat_delay = 300,
        accel_profile = "flat",
        touchpad = {
            disable_while_typing = false,
        },
    },
    group = {
        col = {
            border_active = "#7a993dff",
            border_inactive = "#65754bff",
            border_locked_inactive = "#634b3bff",
            border_locked_active = "#995b2eff",
        },
        groupbar = {
            text_color = "#a3c5ccff",
            text_color_inactive = "#9e9e9eff",
            text_color_locked_active = "#a3c5ccff",
            text_color_locked_inactive = "#9e9e9eff",
            col = {
                active = "#7a993dff",
                inactive = "#65754bff",
                locked_active = "#995b2eff",
                locked_inactive = "#634b3bff",
            },
        },
    },
    misc = {
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        col = {
            splash = "#a3c5ccff",
        },
        font_family = "Maple Mono NFP, Cascadia Code NF, Adwaita Mono",
        splash_font_family = "Maple Mono NFP, Cascadia Code NF, Adwaita Mono",
        animate_manual_resizes = true,
        animate_mouse_windowdragging = true,
        background_color = "#041c26ff",
        close_special_on_empty = false,
        initial_workspace_tracking = 0,
        middle_click_paste = false,
        enable_anr_dialog = false,
    },
    binds = {
        scroll_event_delay = 1,
        hide_special_on_workspace_change = true,
    },
    render = {
        direct_scanout = "auto",
        use_fp16 = "enable",
    },
    ecosystem = {
        no_update_news = true,
        no_donation_nag = true,
    },
    scrolling = {
        fullscreen_on_one_column = false,
        column_width = 0.5,
        focus_fit_method = "clamped_center",
        follow_focus = 2,
        follow_min_visible = 1,
        explicit_column_widths = "0.249, 0.332, 0.499, 0.665, 0.749, 1.0",
        wrap_focus = false,
        wrap_swapcol = false,
    },
    plugin = {
        dynamic_cursors = hl.plugin.dynamic_cursors ~= nil and { enabled = true, hyprcursor = { enabled = true }, mode = "rotate", rotate = { length = 24, offset = 21 }, shake = { enabled = false }, threshold = 1 } or nil,
    },
}
