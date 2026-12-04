-- Everforest's six styles on my base: `personal.everforest` (dark medium),
-- `personal.everforest.hard`, ..., `personal.everforest.light_soft`.
return {
    kosmos = function() return personal.wearing(everforest.look(), "everforest") end,
    hard = function() return personal.wearing(everforest.hard_look(), "everforest") end,
    soft = function() return personal.wearing(everforest.soft_look(), "everforest") end,
    light = function() return personal.wearing(everforest.light_look(), "everforest") end,
    light_hard = function() return personal.wearing(everforest.light_hard_look(), "everforest") end,
    light_soft = function() return personal.wearing(everforest.light_soft_look(), "everforest") end,
}
