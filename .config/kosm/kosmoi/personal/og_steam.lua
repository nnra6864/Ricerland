-- OG Steam's four styles on my base, the first client's olive and maize: `personal.og_steam`
-- flat and opaque as the client was, in Steam's colors only; `personal.og_steam.full` with
-- muted real hues for everything Steam lacked; `.glass` and `.full_glass` the same, translucent.
return {
    kosmos = function() return personal.wearing(og_steam.look(), "og_steam") end,
    glass = function() return personal.wearing(og_steam.glass_look(), "og_steam") end,
    full = function() return personal.wearing(og_steam.full_look(), "og_steam") end,
    full_glass = function() return personal.wearing(og_steam.full_glass_look(), "og_steam") end,
}
