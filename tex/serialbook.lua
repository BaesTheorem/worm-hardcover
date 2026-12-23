-- serialbook.lua: font functions for serialbook.cls (LuaLaTeX).

-- The old-style figure one of EB Garamond has the shape of a small capital I,
-- so "1.1" reads as "I.I". The font has a one with a flag, but no font
-- feature selects it. This feature does.
fonts.handlers.otf.addfeature{
  name = 'serialone', type = 'substitution',
  data = { ['one.osf'] = 'one.01', ['one.tosf'] = 'one.tosf01' },
}

-- Fonts that supply a character when EB Garamond does not have it: other
-- scripts, arrows, geometric shapes, mathematical signs. DejaVu Sans is last:
-- it has the emoticons (U+1F600 to U+1F64F) as plain outlines, which print in
-- black.
luaotfload.add_fallback('serialfallback', {
  'file:LibertinusSerif-Regular.otf:mode=node;',
  'file:STIXTwoText-Regular.otf:mode=node;',
  'file:STIXTwoMath-Regular.otf:mode=node;',
  'file:NewCM10-Book.otf:mode=node;',
  'file:FreeSerif.otf:mode=node;',
  'file:DejaVuSans.ttf:mode=node;',
})
