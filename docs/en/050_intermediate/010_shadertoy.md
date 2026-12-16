---
title: Shader Conversion Library
icon: material/update
---

[ShaderToy](https://www.shadertoy.com/) and [fragcoord.xyz](https://fragcoord.xyz/) both host ready-made GLSL fragment shaders, but each uses its own uniforms and entry point. This library **rewrites** either style into a Shader that LÖVE can compile, so porting is a copy-paste.

Path: `Scripts/Libraries/ShaderConverter/`

| File | Responsibility |
|---|---|
| `init.lua` | Entry point: create the Shader, multi-pass project, update uniforms each frame |
| `convert.lua` | Text rewriting (detect the source, wrap the entry point, replace function names) |
| `rules.lua` | Uniform, sampler and rewrite tables; edit here to extend support |

```lua
local shader = ImportFile("ShaderConverter")
```

!!! note "It is not a render pipeline"
    This library only "translates code into a LÖVE Shader" and "feeds uniforms each frame".
    Where to draw and how big is still decided by the sprite's `SetShaders` or your own `setCanvas`.
    For the engine's regular Shader usage, see **[Shaders](./020_shaders.md)**.

`ImportFile("ShaderToy")` still resolves to this library as a deprecated alias, so older projects keep working unchanged.

---

## Which source is it?

`convert()` reads the code and decides on its own. Uniform families carry more weight than the entry point, so a FragCoord shader that still uses `mainImage()` but `u_*` names is treated as FragCoord.

| Signature | Source |
|---|---|
| `iTime`, `iResolution`, `iMouse`, `iChannelN`, `mainImage(out vec4, in vec2)` | `shadertoy` |
| `u_time`, `u_resolution`, `u_mouse`, `u_passN`, `void main()` + `gl_FragCoord` | `fragcoord` |

```lua
shader.detectSource(code)                        -- "shadertoy" / "fragcoord", no conversion
shader.convert(code, { source = "fragcoord" })   -- skip the guess
shader.convert(code, "fragcoord")                -- same thing, short form
local s = shader.convert(code)
print(s.source)                                  -- which one was used
```

!!! warning "A bare `void main()` is not a FragCoord proof"
    Code that only uses `fragColor` and no uniforms scores zero on both sides. The entry point then decides, and `main()` means FragCoord. Force the source when the guess is wrong.

---

## Quickest start

The engine ships three runnable scenes under `Scripts/Scenes/TEST/`: `scene_shader.lua` (ShaderToy), `scene_shader_fragcoord.lua` (a FragCoord shader) and `scene_shader_common.lua` (a Common tab shared by two passes). Paste the code as-is into `convert()`:

```lua
local shader = ImportFile("ShaderConverter")
local s = shader.convert([[
void main()
{
    vec2 uv = gl_FragCoord.xy / u_resolution.xy;
    float pulse = 0.5 + 0.5 * sin(u_time);
    fragColor = vec4(uv.x, uv.y, pulse, 1.0);
}
]])

local bg = Sprites.CreateSprite("px.png", 0)
bg:Scale(640, 480)
bg:SetShaders({s.shader})

function scene.update(dt)
    s:update(dt)      -- must be called every frame, otherwise u_time does not advance
end
```

!!! warning "`s.shader` is the real Shader"
    `convert()` returns a wrapper object. When passing it to `SetShaders` / `love.graphics.setShader`, use its `.shader` field.

---

## Common tab and several passes

fragcoord.xyz splits a project into tabs: **Common** (code prepended to every pass: `#define`, constants, helper functions), **Main** (the visible output) and **pass1** … **passN**. A ShaderToy shader is one string; a FragCoord one usually is not. Pass the shared tab separately instead of gluing strings together yourself:

```lua
local s = shader.convert(mainCode, { common = commonCode })
```

This is plain prepending, nothing more: Common keeps its original position above `effect`, so every `#define`, constant and `float sdBox(...)` stays visible to the pass body, and the entry point is wrapped where it stands. That is exactly what the site compiles, so the converted result behaves the same.

For a whole project, share the tab across every pass:

```lua
local proj = shader.newProject(commonCode)      -- or proj:setCommon(commonCode)

proj:addPass("pass1", pass1Code)                -- becomes u_pass1 for the passes after it
proj:addPass("main",  mainCode)                 -- samples u_pass1; the last pass is drawn

proj:update(dt)
proj:draw()
```

| fragcoord.xyz tab | Where it goes |
|---|---|
| Common | The `common` value: `newProject(common)` or `convert(code, { common = ... })` |
| pass1 | The code of the **first** `addPass` |
| pass2 … passN | The code of each following `addPass`, in order |
| Main | The code of the **last** `addPass`, whatever you name it |

The pass name is only a label for your own bookkeeping; position decides the identity. Which pass reads which buffer is decided inside the shader: only a `texture(u_pass1, uv)` call in the later pass connects the two.

| fragcoord.xyz tab | Where it goes |
|---|---|
| Common | The `common` value: `newProject(common)` or `convert(code, { common = ... })` |
| pass1 | The code of the **first** `addPass` |
| pass2 … passN | The code of each following `addPass`, in order |
| Main | The code of the **last** `addPass`, whatever you name it |

The pass name is only a label for your own bookkeeping; position decides the identity. Which pass reads which buffer is decided inside the shader: only a `texture(u_pass1, uv)` call in the later pass connects the two.

| Uses | Effect |
|---|---|
| `convert(code, { common = ... })` | One shader with Common prepended |
| `newProject(common)` | Every pass added afterwards gets the same Common |
| `proj:setCommon(code)` | Set it later; only affects passes added **after** the call, since a pass is converted when added |
| `s.common` | The stored Common text; `printCode("original")` prints Common + pass body |

!!! warning "Order decides the pass index"
    Passes are numbered by the order they were added: the third `addPass` is `u_pass3`, and the **last** one is the one drawn. Add the auxiliary passes first and Main last, otherwise the indices shift and the wrong pass ends up on screen.

!!! warning "Common is compiled once per pass"
    Like the site, every pass gets its own copy of Common, so a 500-line Common across 5 passes is 5 copies to compile and 5 sets of functions in memory. Keep Common to what the passes share.

!!! warning "Unused declarations are pruned per pass"
    A uniform or sampler that a particular pass never reads is removed by the GLSL compiler, and sending to it throws. The library therefore checks after compiling and drops those names from `s.uniforms` / `s.slots` / `s.tuners` / `s.runtimeFlags`. Consequence: a tuner declared in Common and used only by `pass1` shows up in `proj.passes[1].shaderObj.tuners` but not in the Main pass — that is expected, not a detection failure.

These stay out of Common: `#version`, `precision` and `out vec4 fragColor` are tolerated and stripped, `// layout: side` and other editor hints are harmless comments, but `main()` / `mainImage()` belong in a pass, and the recursive-pass uniforms `u_recursion` / `u_max_recursion` are not modelled.

---

## What it changes for you

### ShaderToy

| Original | Changed to | Reason |
|---|---|---|
| `void mainImage(...) {...}` | `vec4 effect(...) {...}` | Replace with LÖVE's entry function |
| `texture(tex, uv)` | `Texel(tex, uv)` | LÖVE's sampling function has a different name |
| `gl_FragCoord` | `seFragCoord` | LÖVE has no `gl_FragCoord`; the local is declared for you |
| `iChannelResolution[0]` | `iChannelResolution0` | GLSL ES 1.0 cannot index array uniforms like this |
| `precision ... float;` | deleted | LÖVE does not need it, and keeping it actually causes an error |

### FragCoord

| Original | Changed to | Reason |
|---|---|---|
| `void main() {...}` | `vec4 effect(...) {...}` | Replace with LÖVE's entry function |
| `mainImage(out vec4, in vec2)` | `vec4 effect(...) {...}` | Accepted by fragcoord.xyz as well |
| `texture(tex, uv)` / `texture2D(...)` | `Texel(tex, uv)` | LÖVE's sampling function has a different name |
| `texture(tex, uv, bias)` / `textureLod(...)` | `Texel(tex, uv)` | LÖVE has no bias / lod argument; the extra argument is dropped |
| `gl_FragCoord` | `seFragCoord` | Built from `screen_coords` with y flipped up |
| `gl_FragColor` | `fragColor` | ES 1.0 leftover name |
| `#version 300 es` | deleted | LÖVE injects its own preamble |
| `precision ... float;` | deleted | Same reason as above |
| `out vec4 fragColor;` | deleted | The wrapper declares it |
| `uniform vec2 u_resolution;` and friends | deleted | The library declares it once; keeping both is a duplicate definition |
| `return;` inside `main()` | `return fragColor;` | `effect` must return a colour |

Both sources also get `fragColor *= vec4(1.0, 1.0, 1.0, Texel(texture, texture_coords).a);` before the return, so **the result is multiplied by the sprite's alpha**. `px.png` (1×1 white) is the easiest; a sprite with transparent areas multiplies those colours to 0.

---

## Uniforms fed each frame

Only uniforms that actually appear in the code are declared and assigned, so removing an unused variable saves a little work per frame.

### ShaderToy

| Appears in code | Auto-inserted | Auto-assigned each frame |
|---|---|---|
| `iTime` | `extern number iTime;` | Seconds accumulated from `dt` |
| `iTimeDelta` | `extern number iTimeDelta;` | The current `dt` |
| `iResolution` | `extern vec3 iResolution;` | `{CANVAS_WIDTH, CANVAS_HEIGHT, 1}` |
| `iMouse` | `extern vec4 iMouse;` | x, y from `Keyboard.GetMousePosition()` (world space) |
| `iFrame` | `extern int iFrame;` | Frame count, +1 each `update` |
| `iChannel0` ~ `iChannel3` | `extern Image iChannelN;` | See [texture slots](#texture-slots) |
| `iChannelResolution` | `extern vec3 iChannelResolutionN;` | Width/height of each channel's texture |

`iResolution` is always declared, because the wrapper needs it even when the shader body never names it.

### FragCoord

| Appears in code | Auto-inserted | Auto-assigned each frame |
|---|---|---|
| `u_resolution` | `extern vec2 u_resolution;` | `{CANVAS_WIDTH, CANVAS_HEIGHT}` |
| `u_time` | `extern number u_time;` | Seconds accumulated from `dt` |
| `u_time_delta` | `extern number u_time_delta;` | The current `dt` |
| `u_frame` | `extern int u_frame;` | Frame count, +1 each `update` |
| `u_mouse` | `extern vec4 u_mouse;` | `xy` pointer in canvas pixels, y up; `zw` the click position, `(-1, -1)` while the button is up |
| `u_drag` | `extern vec2 u_drag;` | Accumulated offset while the left button is held |
| `u_date` | `extern vec4 u_date;` | `year, month, day, seconds of day` from `os.date` |
| `u_refresh_rate` | `extern number u_refresh_rate;` | Smoothed `1 / dt` |
| `u_scroll` | `extern number u_scroll;` | `s.scroll`, default `0` — the library has no wheel hook |

These are declared (so the shader still compiles) but stay `0`, because a game has no equivalent:

| Uniform | Note |
|---|---|
| `u_camera_pos` / `u_camera_dir` / `u_camera_view` | No interactive 3D camera |
| `u_color_gamut`, `u_recursion`, `u_max_recursion` | Editor-only concepts |
| `u_keyboard`, `u_webcam` | Get a noise placeholder; bind with `setChannel("u_keyboard", img)` |

!!! warning "`u_scroll` needs manual input"
    `update(dt)` has no access to wheel events, so the uniform only follows the `s.scroll` field:
    ```lua
    function love.wheelmoved(dx, dy)
        s.scroll = s.scroll + dy
    end
    ```

### Tuner defaults

fragcoord.xyz stores slider defaults in a trailing comment. The library reads the numbers and sends them once at creation, so a converted shader starts at the values the author saw instead of all zeros:

```glsl
uniform float u_speed; //1.0, [0.0, 6.0]
uniform vec3 u_tint;   //1.0, 0.55, 0.2, [0.0, 1.0]
```

| Rule | Detail |
|---|---|
| Arity | The number of defaults must match the type: 1 for `float` / `int`, 2 for `vec2`, 3 for `vec3`, 4 for `vec4` |
| Range | Everything from `[` onwards is ignored; only the min/max hint |
| Keywords | `plot` / `color` / `disc` / `ring` are editor hints and are ignored |
| After conversion | Still adjustable with `s:setUniform("u_speed", 2.0)` |

A declaration with a URL comment (`uniform sampler2D u_tex; //https://...`) is never fetched — LÖVE has no HTTP client. The slot gets a noise placeholder; bind your own image with `setChannel`.

---

## How fragCoord is computed

**ShaderToy.** `fragCoord` comes from the drawn shape's UV, not from screen coordinates:

```glsl
vec2 fragCoord = vec2(texture_coords.x * iResolution.x,
                      iResolution.y - texture_coords.y * iResolution.y);
```

**FragCoord.** `gl_FragCoord` is redirected to a local built from the canvas pixel position:

```glsl
vec4 seFragCoord = vec4(screen_coords.x, u_resolution.y - screen_coords.y, 0.0, 1.0);
```

!!! warning "Only a shape that fills the whole screen matches the original site"
    `seFragCoord` uses the render target's pixel position, so it is correct for a full-screen quad or a canvas pass. The ShaderToy path multiplies `texture_coords` by the resolution instead, which means the same thing **only** for a sprite covering the canvas. Attach either to a 32×32 sprite and the whole shader is compressed into that 32×32 area.

---

## Texture slots

A slot is a texture the shader samples. ShaderToy numbers them, FragCoord names them, and `setChannel` accepts either form.

| Source | Slots | Placeholder |
|---|---|---|
| ShaderToy | `0` ~ `3` (`iChannelN`) | 256×256 random noise |
| FragCoord | `u_audio`, `u_keyboard`, `u_webcam`, `u_main`, `u_passN` | 256×256 random noise |
| FragCoord | Any `uniform sampler2D <name>` the author declared | 256×256 random noise |

```lua
s:setChannel(0, myImage)          -- ShaderToy channel 0
s:setChannel("u_tex", myImage)    -- FragCoord sampler
s:setTexture("u_tex", myImage)    -- alias
```

`rules.DEFAULT_NOISE_SIZE` sets the placeholder size. Because every declared slot gets a texture, "sample something you never bound" never turns into a black screen or a draw error.

### Host texture channel

When a converted shader is attached to a sprite, `SetShaders` passes that sprite's image to `effect` as the main texture, while a slot denotes an external texture in this library. The two are separate. When a shader samples the sprite's own image through a slot, the `hostChannel` option of `convert` rewrites those samples and `setChannel` is not needed.

```lua
local code = [[
void main()
{
    vec2 uv = gl_FragCoord.xy / u_resolution.xy;
    vec3 c = texture(u_tex, uv).rgb;
    fragColor = vec4(c, 1.0);
}
]]

local s = shader.convert(code, { hostChannel = "u_tex" })
```

| Option | Value | Effect |
|---|---|---|
| `hostChannel` | `0`-`3` or a sampler name | Bind one slot to the host texture |
| `hostChannels` | array | Bind several slots to the host texture |
| `hostFlipY` | `false` | Disable the y flip on sampled UV; enabled by default |

The rewrite runs at conversion time and only replaces the sampling expression:

| Original | Rewritten |
|---|---|
| `texture(iChannel0, uv)` | `Texel(texture, vec2((uv).x, 1.0 - (uv).y))` |

`texture` is the main texture parameter of the converted `effect`, so `Texel` reads the host image. The y flip compensates for `fragCoord` pointing up and `texture_coords` pointing down; set `hostFlipY = false` when UVs are already written in LÖVE coordinates. The UV expression is kept in full, so offset samples and repeated calls keep their behaviour; extra sampling arguments are dropped.

!!! warning "A host channel does not own a texture slot"
    Host channels get no noise placeholder, `update(dt)` sends no texture to them, and `setChannel` / `setAudioChannel` ignore them with a warning. Conversion removes the `extern Image ...;` declaration when the original code has no other reference to that slot. `iChannelResolutionN` is derived from the real channel texture; a host channel has none, so that value is never set.

!!! warning "Rewrite scope"
    The rewrite only sees `texture(name, ...)` calls in the shader body. The rewritten `texture` name refers to a local parameter of `effect` and is not visible inside helper functions; such helpers need the `Image` passed in as an argument. FragCoord helpers that take a `sampler2D` parameter already work, because the parameter is forwarded by name.

### Audio

`setAudioChannel(slot, filepath)` turns audio into a **512×2** texture and feeds it into the shader:

| Row | Content | Value |
|---|---|---|
| Row 0 (y=0) | FFT spectrum | RGB all written the same value `v` |
| Row 1 (y=1) | Waveform | R channel written `wave * 0.5 + 0.5` |

```lua
s:setAudioChannel(0, "Resources/Music/mus_battle.ogg")
s:setAudioChannel("u_audio", "Resources/Music/mus_battle.ogg")
```

!!! warning "Two rows, not a 512×512 history"
    fragcoord.xyz feeds `u_audio` a 512×512 spectrogram (x frequency, y time). This library writes one spectrum row and one waveform row. A shader that reads `u_audio` at several `y` values gets one of those two rows, not a scrolling history.

!!! warning "FFT is a naive O(N²) implementation"
    `simpleFFT` does a double loop over 512 samples, about **260,000** trig operations per frame, and it is **recomputed every frame**. On mobile this is real overhead; do not leave it on constantly on mobile.

---

## Methods of a single Shader

The object returned by `convert(code)` (called `s` below):

| Method | Effect |
|---|---|
| `s:update(dt)` | **Call every frame.** Push uniforms and re-send slot textures |
| `s:apply()` | `setShader(s.shader)` |
| `s:use()` | Alias of `apply()` |
| `s:clear()` | `setShader()` to cancel |
| `s:setChannel(slot, texture)` | Assign a texture to a numbered or named slot |
| `s:setTexture(slot, texture)` | Alias of `setChannel` |
| `s:setAudioChannel(slot, filepath)` | Connect audio to a slot and loop it |
| `s:setUniform(name, value)` | Write a uniform the author declared (a tuner, for example) |
| `s:unload()` | `release()` to free GPU resources |
| `s:printCode(mode, savePath)` | Print/save the converted code, a debugging godsend |
| `s:generateNoiseTexture(size)` | Manually generate a noise texture |

Fields: `s.shader` (the real Shader), `s.source` (`"shadertoy"` / `"fragcoord"`), `s.original` (the pass body as passed in), `s.common` (the shared tab, if any), `s.code` (after conversion), `s.externs` (inserted declarations), `s.runtimeFlags` (which names are actually pushed), `s.uniforms` (tokens bound each frame), `s.slots`, `s.tuners`, `s.hostChannels`, `s.time` / `s.frame` / `s.scroll`.

`shader.detectSource(code)` and `shader.newNoiseTexture(size)` are available on the module itself.

!!! example "When it won't convert, look at the conversion result first"
    ```lua
    s:printCode()                       -- print final GLSL
    s:printCode("original")             -- print original text
    s:printCode("extern")               -- print only inserted declarations
    s:printCode("final", "out.glsl")    -- save to file to study slowly
    ```
    The vast majority of "compile failures" can be spotted at a glance this way: whether some uniform was not detected, or whether a declaration was stripped twice.

---

## Multi-pass project

ShaderToy's "Buffer A / Buffer B / Image" and FragCoord's "pass1 / Main" are both called a **pass** here. The output of the previous pass is fed to the next one automatically: pass j arrives as `iChannel(j-1)` on a ShaderToy pass and as `u_passj` on a FragCoord pass. Either kind can read its own previous frame through `u_main`.

```lua
local proj = shader.newProject()          -- newProject(common) also accepted

proj:addPass("bufferA", codeA)
proj:addPass("image",   codeB)

-- every frame
proj:update(dt)

-- draw (pick your own timing)
proj:draw()
```

| Method | Effect |
|---|---|
| `newProject(common)` | Create a new project; `common` is prepended to every pass |
| `proj:addPass(name, code, options)` | Add a pass; internally creates two canvases each for ping-pong. `options` is passed to `convert` |
| `proj:update(dt)` | Accumulate project time/frame count, and call `update(dt)` on each pass |
| `proj:draw()` | Render all passes in order, and draw the last result to screen |
| `proj:getCanvas()` | The canvas holding the last pass output (blank before the first draw) |
| `proj:setChannel(key, texture)` | Bind a texture to that sampler in every pass that declares it |
| `proj:unload()` | Free all canvases and shaders |

### Putting the result on a picture

!!! danger "A project is not a Shader"
    `newProject()` returns a canvas pipeline, not `love.graphics.Shader`. There is no `.shader` field, so `sprite:SetShaders({proj})` does nothing useful — the sprite has no way to run several canvases. What you can reuse is the **output canvas**:

```lua
-- anywhere you want it: position, rotation, scale
love.graphics.draw(proj:getCanvas(), x, y, 0, 0.5, 0.5)

-- or as a texture inside another shader
local s = shader.convert(otherCode)
s:setChannel("u_tex", proj:getCanvas())
s:update(dt); s:apply(); love.graphics.rectangle("fill", 0, 0, 640, 480); s:clear()
```

The other direction works too — feeding an image **into** a multi-pass chain, so the passes post-process a sprite instead of generating from scratch. Declare the sampler in the passes that need it, then bind once:

```glsl
uniform sampler2D u_src;

void main()
{
    vec2 uv = gl_FragCoord.xy / u_resolution.xy;
    fragColor = vec4(texture(u_src, uv).rgb, 1.0);
}
```

```lua
proj:setChannel("u_src", myImage)
```

!!! warning "Only passes that declare the sampler get it"
    `proj:setChannel` walks every pass and fills the ones whose compiled shader really exposes that name, silently skipping the rest — so a blur pass can read `u_src` while the final pass only reads `u_pass1`. Bind before `update(dt)`; the next `update` sends it.

!!! warning "Multiple passes eat video memory"
    Each pass creates **two** full-screen canvases (`CANVAS_WIDTH × CANVAS_HEIGHT`).
    3 passes means 6 full-screen canvases; weigh that on mobile. Remember to `unload()` when switching scenes.

!!! warning "Unbound passes are noise"
    A pass that samples `u_pass3` while only two passes exist reads the noise placeholder, not an empty canvas. Keep the passes and the `u_passN` indices in step.

---

## Pitfalls and limits

!!! danger "LÖVE only accepts GLSL ES 1.0"
    Shaders that use `textureSize`, integer division, `switch`, `in` / `out` function parameters, structs with samplers, or non-constant loop bounds will **definitely fail to compile**. On ShaderToy, pick older shaders tagged "Sound"/"Buffer" that are simple and have no cubemap; on fragcoord.xyz, prefer single-pass 2D shaders. The conversion drops `#version` and `precision` lines, but it cannot rewrite GLSL ES 3.00 syntax.

!!! warning "Unsupported uniforms are not auto-added"
    Everything in `rules.UNIFORMS` and `rules.SAMPLERS` is inserted automatically; anything else (`iDate`, `iChannelTime`, `iSampleRate`, a FragCoord name this engine does not model) is not. If the code references it, conversion inserts no declaration → compile error "undefined variable". To support one, add the row to `rules.lua` (extern text + token) and a binder in `init.lua`'s `binders` table.

!!! warning "Functions other than the entry point are kept verbatim"
    The conversion only rewrites the `mainImage` / `main` block; all other functions are copied as-is. That is usually good, but if the original has **another** function matching the same shape (a commented-out version, for example) it is rewritten too, causing a duplicate definition.

!!! warning "FragCoord multi-render-target is not supported"
    `fragColor1`, `fragColor2` and non-2D buffers (cubemap, 3D volume) have no LÖVE equivalent here; only a single 2D `fragColor` is written.

!!! danger "Compile failure is an error, not a returned nil"
    `convert()` calls `SE.graphics.newShader` directly, so a syntax error **throws**.
    When loading someone else's shader, always wrap it in `pcall`, otherwise the whole scene fails to start:

    ```lua
    local ok, s = pcall(shader.convert, code)
    if (not ok) then
        print("Shader compile failed: " .. tostring(s))
        return
    end
    ```

!!! warning "`iTime` accumulates dt and is not affected by battle pause"
    Inside `update(dt)`, `self._time = self._time + dt` keeps going up.
    If the pause menu does not call `update`, it stops; if it does, it keeps going. To make the animation follow the game's rhythm, pass in a processed `dt`.

!!! warning "The Y axis is flipped"
    Screen coordinate y is positive downward; both conversions already apply a flip (see the fragCoord formulas above).
    But if the math copied from the site itself relies on "y up", it will visually be upside down — just flip the sign in the formula.
