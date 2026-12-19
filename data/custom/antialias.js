// Anti-aliased font support, loaded right after graphics.js.
//
// The generated font (tools/font.js, "Anti-Aliased Font" core option) uses
// glyph values 0-4 (background, foreground, 25%, 50%, 75%) and is wider than
// the 5x12 PuzzleScript font. graphics.js only knows two colours and a fixed
// 5 pixel wide glyph, so we patch it here instead of editing the submodules.

function interpolate_color(left, right, alpha) {
    let leftrgb = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(left);
    let rightrgb = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(right);
    var result = [0, 0, 0];
    for (var i = 0; i < 3; i++) {
        result[i] = Math.round(parseInt(leftrgb[i + 1], 16) + alpha * (parseInt(rightrgb[i + 1], 16) - parseInt(leftrgb[i + 1], 16)));
    }
    return "#" + ((1 << 24) + (result[0] << 16) + (result[1] << 8) + result[2]).toString(16).slice(1);
}

function antialias_text_colors() {
    return [
        state.bgcolor,
        state.fgcolor,
        interpolate_color(state.bgcolor, state.fgcolor, 0.25),
        interpolate_color(state.bgcolor, state.fgcolor, 0.5),
        interpolate_color(state.bgcolor, state.fgcolor, 0.75),
    ];
}

// Text glyphs are drawn with colors === undefined; give them the 5 colour palette.
var antialias_createSprite = createSprite;
createSprite = function(name, spritegrid, colors, padding) {
    if (colors === undefined) {
        colors = antialias_text_colors();
    }
    return antialias_createSprite(name, spritegrid, colors, padding);
};

if (typeof renderSprite === 'function') {
    // PuzzleScriptPlus draws text into a sheet through renderSprite.
    var antialias_renderSprite = renderSprite;
    renderSprite = function(spritectx, spritegrid, colors, padding, x, y) {
        if (colors === undefined) {
            colors = antialias_text_colors();
        }
        return antialias_renderSprite(spritectx, spritegrid, colors, padding, x, y);
    };
}

// canvasResize hardcodes the 5 pixel glyph width (and PuzzleScriptPlus derives
// the height from the string length). Rewrite those lines to measure font['X'].
(function() {
    var src = canvasResize.toString();
    var patched = src
        .replace(/w\s*=\s*5\s*\+\s*1\s*;/,
                 "var xchar = font['X'].split('\\n').map(a=>a.trim()); w = xchar[1].length + 1;")
        .replace(/h\s*=\s*font\['X'\]\.length\s*\/\s*\(w\)\s*\+\s*1\s*;/,
                 "h = xchar.length;");
    if (patched === src || patched.indexOf("w = xchar[1].length + 1;") < 0) {
        print('antialias.js: canvasResize() not recognised, text width not patched');
        return;
    }
    canvasResize = (0, eval)('(' + patched + ')');
})();
