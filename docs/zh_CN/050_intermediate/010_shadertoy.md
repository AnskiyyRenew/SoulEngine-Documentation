---
title: Shader 转换库
icon: material/update
---

[ShaderToy](https://www.shadertoy.com/) 与 [fragcoord.xyz](https://fragcoord.xyz/) 上都有大量现成的 GLSL 片元着色器，
但两站的 uniform 与入口函数各不相同。该库把两种写法**自动改写**成 LÖVE 可编译的 Shader，无需手工搬运。

路径： `Scripts/Libraries/ShaderConverter/`

| 文件 | 职责 |
|---|---|
| `init.lua` | 入口：创建 Shader、多 Pass 工程、每帧更新 uniform |
| `convert.lua` | 文本改写（判断来源、包裹入口函数、替换函数名） |
| `rules.lua` | uniform / 采样器 / 改写规则表，在此处扩展支持的写法 |

```lua
local shader = ImportFile("ShaderConverter")
```

!!! note "它不是渲染管线"
    该库只负责"把代码翻译成 LÖVE Shader"与"每帧更新 uniform"。
    绘制位置与尺寸仍由贴图的 `SetShaders` 或自定义的 `setCanvas` 决定。
    引擎常规的 Shader 用法见 **[着色器](./020_shaders.md)** 。

`ImportFile("ShaderToy")` 仍会解析到该库（已弃用的别名），旧工程无需改动即可继续运行。

---

## 代码来自哪个站？

`convert()` 会自己判断。uniform 家族的权重高于入口函数，因此用 `mainImage()` 但配 `u_*` 名字的代码仍判为 FragCoord。

| 特征 | 来源 |
|---|---|
| `iTime` 、 `iResolution` 、 `iMouse` 、 `iChannelN` 、 `mainImage(out vec4, in vec2)` | `shadertoy` |
| `u_time` 、 `u_resolution` 、 `u_mouse` 、 `u_passN` 、 `void main()` + `gl_FragCoord` | `fragcoord` |

```lua
shader.detectSource(code)                        -- 只判断，不转换，返回 "shadertoy" / "fragcoord"
shader.convert(code, { source = "fragcoord" })   -- 跳过判断，直接指定
shader.convert(code, "fragcoord")                -- 同上，简写
local s = shader.convert(code)
print(s.source)                                  -- 实际使用了哪一套规则
```

!!! warning "只有 `void main()` 不足以证明是 FragCoord"
    只用 `fragColor`、不引用任何 uniform 的代码两边都得零分，此时由入口函数决定，出现 `main()` 即判为 FragCoord。
    判断不符预期时请显式指定 `source` 。

---

## 快速上手

引擎在 `Scripts/Scenes/TEST/` 下内置三份可直接运行的测试场景： `scene_shader.lua` （ShaderToy）、
`scene_shader_fragcoord.lua` （单个 FragCoord 着色器）与 `scene_shader_common.lua` （Common 段 + 两个 pass）。
把代码原样传入 `convert()` 即可：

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
    s:update(dt)      -- 必须每帧调用，否则 u_time 不动
end
```

!!! warning "`s.shader` 为实际 Shader"
    `convert()` 返回的是包装对象，传给 `SetShaders` / `love.graphics.setShader` 时
    要用它的 `.shader` 字段。

---

## Common + 多 Pass：多段代码怎么给

fragcoord.xyz 把项目拆成几个页签：**Common**（前置到每个 pass 的公共代码， `#define` 、常量、自定义函数都放这里）、
**Main**（最终输出）、以及 **pass1** … **passN**。ShaderToy 的着色器是一整段字符串，FragCoord 的通常不是。
不要自己拼字符串，把公共段单独传进去：

```lua
local s = shader.convert(mainCode, { common = commonCode })
```

它做的事就是"前置拼接"：Common 保持原位置排在 `effect` 之前，因此其中的 `#define` 、常量和
`float sdBox(...)` 对 pass 正文可见，入口函数则在原位被包装。这与网站实际编译的内容一致，转换结果行为也一致。

整个工程共享同一个公共段时：

```lua
local proj = shader.newProject(commonCode)      -- 或者之后 proj:setCommon(commonCode)

proj:addPass("pass1", pass1Code)                -- 它在后面的 pass 里叫 u_pass1
proj:addPass("main",  mainCode)                 -- 代码里采样 u_pass1；最后一个 pass 上屏

proj:update(dt)
proj:draw()
```

| fragcoord.xyz 页签 | 传到哪里 |
|---|---|
| Common | `common` 的值： `newProject(common)` 或 `convert(code, { common = ... })` |
| pass1 | **第一次** `addPass` 的代码 |
| pass2 … passN | 之后每次 `addPass` 的代码，按顺序 |
| Main | **最后一次** `addPass` 的代码，名字随你取 |

pass 的名字只是给自己看的标签，位置才决定身份。谁读谁由着色器正文决定：只有后面那个 pass 里写了 `texture(u_pass1, uv)` ，两者才真正连上。

| fragcoord.xyz 页签 | 传到哪里 |
|---|---|
| Common | `common` 的值： `newProject(common)` 或 `convert(code, { common = ... })` |
| pass1 | **第一次** `addPass` 的代码 |
| pass2 … passN | 之后每次 `addPass` 的代码，按顺序 |
| Main | **最后一次** `addPass` 的代码，名字随你取 |

pass 的名字只是给自己看的标签，位置才决定身份。谁读谁由着色器正文决定：只有后面那个 pass 里写了 `texture(u_pass1, uv)` ，两者才真正连上。

| 用法 | 作用 |
|---|---|
| `convert(code, { common = ... })` | 单个 Shader，前置 Common |
| `newProject(common)` | 之后加的每个 pass 都用同一份 Common |
| `proj:setCommon(code)` | 事后设置；只对**之后**加的 pass 生效，因为 pass 在 `addPass` 时就已完成转换 |
| `s.common` | 保存的 Common 文本； `printCode("original")` 会把 Common + pass 正文一起打印 |

!!! warning "顺序决定 pass 下标"
    pass 按加入顺序编号：第三个 `addPass` 就是 `u_pass3` ，**最后一个**才是画到屏幕的那个。
    先加辅助 pass、最后加 Main，否则下标会整体错位、上屏的也不是你以为的那个 pass。

!!! warning "Common 是按 pass 各编译一份"
    与网站一致，每个 pass 都会得到一份 Common 的副本：500 行 Common 配 5 个 pass，就是 5 份要编译、
    5 份函数在显存/内存里。Common 只放各 pass 真正共用的东西。

!!! warning "本 pass 用不到的声明会被剔掉"
    GLSL 编译器会删掉某个 pass 从未读取的 uniform / sampler，而向不存在的 uniform 发送会抛错。
    库在编译后逐个检查，把这些名字从 `s.uniforms` / `s.slots` / `s.tuners` / `s.runtimeFlags` 里移除。
    结果就是：Common 里声明、只有 `pass1` 用到的滑块会出现在 `proj.passes[1].shaderObj.tuners` ，
    而 Main 的 tuners 里没有它——这是预期行为，不是没检测到。

不该放进 Common 的东西： `#version` 、 `precision` 、 `out vec4 fragColor` 会被容忍并删除，
`// layout: side` 这类编辑器提示是无害注释；但 `main()` / `mainImage()` 属于某个 pass，
递归 pass 的 `u_recursion` / `u_max_recursion` 本库未建模。

---

## 改写的内容

### ShaderToy

| 原写法 | 改成 | 原因 |
|---|---|---|
| `void mainImage(...) {...}` | `vec4 effect(...) {...}` | 换成 LÖVE 的入口函数 |
| `texture(tex, uv)` | `Texel(tex, uv)` | LÖVE 的采样函数名不同 |
| `gl_FragCoord` | `seFragCoord` | LÖVE 没有 `gl_FragCoord` ，该局部变量由库声明 |
| `iChannelResolution[0]` | `iChannelResolution0` | GLSL ES 1.0 不支持数组 uniform 这样索引 |
| `precision ... float;` | 删除 | LÖVE 不需要，留着反而报错 |

### FragCoord

| 原写法 | 改成 | 原因 |
|---|---|---|
| `void main() {...}` | `vec4 effect(...) {...}` | 换成 LÖVE 的入口函数 |
| `mainImage(out vec4, in vec2)` | `vec4 effect(...) {...}` | fragcoord.xyz 也接受这种写法 |
| `texture(tex, uv)` / `texture2D(...)` | `Texel(tex, uv)` | LÖVE 的采样函数名不同 |
| `texture(tex, uv, bias)` / `textureLod(...)` | `Texel(tex, uv)` | LÖVE 没有 bias / lod 参数，多出的实参被丢弃 |
| `gl_FragCoord` | `seFragCoord` | 由 `screen_coords` 换算并翻转 y 轴 |
| `gl_FragColor` | `fragColor` | ES 1.0 时代的旧名字 |
| `#version 300 es` | 删除 | LÖVE 会注入自己的前置声明 |
| `precision ... float;` | 删除 | 同上 |
| `out vec4 fragColor;` | 删除 | 包装函数已声明 |
| `uniform vec2 u_resolution;` 一类声明 | 删除 | 库只声明一次，两边都留即为重复定义 |
| `main()` 里的 `return;` | `return fragColor;` | `effect` 必须返回颜色 |

两种来源在结尾都会插入 `fragColor *= vec4(1.0, 1.0, 1.0, Texel(texture, texture_coords).a);` ：
**结果会乘上贴图的 alpha**。使用 `px.png` （1×1 白色贴图）可避免该影响；贴图有透明区域时，
那些地方的颜色会被乘成 0。

---

## 每帧自动赋值的 uniform

只有真正出现在代码里的 uniform 才会插入声明并赋值，因此删除无用变量可减少一部分每帧开销。

### ShaderToy

| 代码里出现了 | 自动插入 | 每帧自动赋值 |
|---|---|---|
| `iTime` | `extern number iTime;` | 累加 `dt` 的秒数 |
| `iTimeDelta` | `extern number iTimeDelta;` | 当前 `dt` |
| `iResolution` | `extern vec3 iResolution;` | `{CANVAS_WIDTH, CANVAS_HEIGHT, 1}` |
| `iMouse` | `extern vec4 iMouse;` | `Keyboard.GetMousePosition()` 的世界坐标 x、y |
| `iFrame` | `extern int iFrame;` | 帧数，每次 `update` 加 1 |
| `iChannel0` ~ `iChannel3` | `extern Image iChannelN;` | 见下文「纹理槽」一节 |
| `iChannelResolution` | `extern vec3 iChannelResolutionN;` | 各通道贴图的宽高 |

`iResolution` 一律会声明，因为即使代码正文不引用它，包装函数算 `fragCoord` 时也要用。

### FragCoord

| 代码里出现了 | 自动插入 | 每帧自动赋值 |
|---|---|---|
| `u_resolution` | `extern vec2 u_resolution;` | `{CANVAS_WIDTH, CANVAS_HEIGHT}` |
| `u_time` | `extern number u_time;` | 累加 `dt` 的秒数 |
| `u_time_delta` | `extern number u_time_delta;` | 当前 `dt` |
| `u_frame` | `extern int u_frame;` | 帧数，每次 `update` 加 1 |
| `u_mouse` | `extern vec4 u_mouse;` | `xy` 为画布像素坐标（y 向上）；`zw` 为按下位置，未按下时为 `(-1, -1)` |
| `u_drag` | `extern vec2 u_drag;` | 左键按住期间累计的位移 |
| `u_date` | `extern vec4 u_date;` | 由 `os.date` 取到的 `年, 月, 日, 当日秒数` |
| `u_refresh_rate` | `extern number u_refresh_rate;` | 平滑后的 `1 / dt` |
| `u_scroll` | `extern number u_scroll;` | 字段 `s.scroll` ，默认 `0` —— 库不接管滚轮事件 |

下面这些会插入声明（保证能编译），但值恒为 `0` ，因为游戏里没有对应物：

| Uniform | 说明 |
|---|---|
| `u_camera_pos` / `u_camera_dir` / `u_camera_view` | 没有可交互的 3D 摄像机 |
| `u_color_gamut` 、 `u_recursion` 、 `u_max_recursion` | 编辑器自身概念 |
| `u_keyboard` 、 `u_webcam` | 给一张噪声占位图，改用 `setChannel("u_keyboard", img)` 绑定 |

!!! warning "`u_scroll` 需要自己喂"
    `update(dt)` 拿不到滚轮事件，该 uniform 只跟随 `s.scroll` 字段：
    ```lua
    function love.wheelmoved(dx, dy)
        s.scroll = s.scroll + dy
    end
    ```

### 滑块默认值

fragcoord.xyz 把滑块默认值写在行尾注释里。库会读出这些数值并在创建时发送一次，
因此转换后的着色器从作者看到的数值起步，而不是一片全零：

```glsl
uniform float u_speed; //1.0, [0.0, 6.0]
uniform vec3 u_tint;   //1.0, 0.55, 0.2, [0.0, 1.0]
```

| 规则 | 说明 |
|---|---|
| 个数 | 默认值个数须与类型一致： `float` / `int` 为 1， `vec2` 为 2， `vec3` 为 3， `vec4` 为 4 |
| 范围 | `[` 之后的内容一律忽略，只作编辑器的取值范围提示 |
| 关键字 | `plot` / `color` / `disc` / `ring` 是编辑器提示，不参与计算 |
| 转换后 | 仍可用 `s:setUniform("u_speed", 2.0)` 修改 |

带 URL 注释的声明（ `uniform sampler2D u_tex; //https://...` ）不会被下载——LÖVE 没有 HTTP 客户端。
该槽位会拿到噪声占位图，需要用 `setChannel` 绑定自己的贴图。

---

## fragCoord 是怎么算出来的

**ShaderToy**：`fragCoord` 来自被画图形的 UV，不是屏幕坐标：

```glsl
vec2 fragCoord = vec2(texture_coords.x * iResolution.x,
                      iResolution.y - texture_coords.y * iResolution.y);
```

**FragCoord**：`gl_FragCoord` 被重定向到由画布像素坐标算出的局部变量：

```glsl
vec4 seFragCoord = vec4(screen_coords.x, u_resolution.y - screen_coords.y, 0.0, 1.0);
```

!!! warning "只有铺满全屏的图形才等于原站的坐标"
    `seFragCoord` 取的是渲染目标的像素位置，因此铺满画面的四边形、或画布 pass 都是正确的。
    ShaderToy 那条路径改用 `texture_coords` × 分辨率，两者**只在贴图铺满画布时**等价。
    把它们挂在一张 32×32 的小贴图上，整张 shader 会被压缩进该 32×32 的区域。

---

## 纹理槽

纹理槽指着色器采样的贴图。ShaderToy 用编号，FragCoord 用名字， `setChannel` 两种都接受。

| 来源 | 槽位 | 占位图 |
|---|---|---|
| ShaderToy | `0` ~ `3` （ `iChannelN` ） | 256×256 随机噪声 |
| FragCoord | `u_audio` 、 `u_keyboard` 、 `u_webcam` 、 `u_main` 、 `u_passN` | 256×256 随机噪声 |
| FragCoord | 作者自行声明的任意 `uniform sampler2D <name>` | 256×256 随机噪声 |

```lua
s:setChannel(0, myImage)          -- ShaderToy 第 0 通道
s:setChannel("u_tex", myImage)    -- FragCoord 采样器
s:setTexture("u_tex", myImage)    -- 别名
```

占位图尺寸由 `rules.DEFAULT_NOISE_SIZE` 决定。每个已声明的槽位都有贴图，因此"采样了没绑定的槽"
不会变成黑屏或绘制报错。

### 宿主贴图通道

把转换后的 Shader 挂到贴图上时，`SetShaders` 会把该贴图作为 main texture 传入 `effect`，
而槽位在转换库中表示外部贴图，两者互不相通。着色器若用某个槽位采样宿主贴图本身，
可通过 `convert` 的 `hostChannel` 选项改写采样，无需调用 `setChannel`。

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

| 选项 | 取值 | 作用 |
|---|---|---|
| `hostChannel` | `0`-`3` 或采样器名 | 指定一个槽位采样宿主贴图 |
| `hostChannels` | 数组 | 指定多个槽位采样宿主贴图 |
| `hostFlipY` | `false` | 关闭采样坐标的 y 翻转，默认开启 |

改写发生在 `convert` 阶段，只替换采样表达式，其余代码保持原样：

| 原写法 | 改写后 |
|---|---|
| `texture(iChannel0, uv)` | `Texel(texture, vec2((uv).x, 1.0 - (uv).y))` |

`texture` 是转换后 `effect` 的 main texture 参数，因此 `Texel` 采到的即是宿主贴图。
y 翻转用于抵消 `fragCoord` 与 `texture_coords` 的 y 方向差异；着色器若已按 LÖVE 坐标书写 UV，
可设 `hostFlipY = false`。UV 表达式整体保留，偏移采样与多次调用不受影响；采样调用多带的其他实参会被丢弃。

!!! warning "宿主通道不占用纹理槽"
    指定为宿主的槽位不会生成噪声占位贴图，`update(dt)` 不会向它发送贴图，
    `setChannel` / `setAudioChannel` 对它的调用会被忽略并打印警告。原始代码中除采样外
    没有其他引用时，转换会一并移除对应的 `extern Image ...;` 声明。
    `iChannelResolutionN` 取自实际通道贴图，宿主通道没有独立贴图，该值不会被赋值。

!!! warning "改写范围"
    改写只处理着色器正文中形如 `texture(槽位, ...)` 的采样。改写后的 `texture` 名称指向
    `effect` 的局部参数，在辅助函数作用域内不可见，这类辅助函数需把 `Image` 作为参数传入。
    FragCoord 中形如 `vec3 f(sampler2D t, vec2 uv)` 的辅助函数本身可用，因为参数是按名字转发的。

### 音频

`setAudioChannel(slot, filepath)` 会把音频变成一张 **512×2** 的贴图送进 shader：

| 行 | 内容 | 取值 |
|---|---|---|
| 第 0 行（y=0） | FFT 频谱 | RGB 都写同一个值 `v` |
| 第 1 行（y=1） | 波形 | R 通道写 `wave * 0.5 + 0.5` |

```lua
s:setAudioChannel(0, "Resources/Music/mus_battle.ogg")
s:setAudioChannel("u_audio", "Resources/Music/mus_battle.ogg")
```

!!! warning "这是两行，不是 512×512 的历史图"
    fragcoord.xyz 给 `u_audio` 的是 512×512 频谱图（x 为频率、y 为时间）。
    本库只写一行频谱加一行波形，按多个 `y` 采样 `u_audio` 的着色器只会取到这两行之一，不会是滚动历史。

!!! warning "FFT 是 O(N²) 的朴素实现"
    `simpleFFT` 对 512 个采样点做双重循环，每帧约 **26 万次**三角函数运算，而且是**每帧重算**。
    按上述运算量，该槽位不适于在移动端长期启用。

---

## 单个 Shader 的方法

`convert(code)` 返回的对象（下文叫 `s`）：

| 方法 | 作用 |
|---|---|
| `s:update(dt)` | **每帧调用**。推送 uniform 并重发槽位贴图 |
| `s:apply()` | `setShader(s.shader)` |
| `s:use()` | 同 `apply()` 的别名 |
| `s:clear()` | `setShader()` 取消 |
| `s:setChannel(slot, texture)` | 给编号或名字槽位指定贴图 |
| `s:setTexture(slot, texture)` | `setChannel` 的别名 |
| `s:setAudioChannel(slot, filepath)` | 给槽位接音频，并循环播放 |
| `s:setUniform(name, value)` | 给作者声明的 uniform（如滑块）赋值 |
| `s:unload()` | `release()` 释放 GPU 资源 |
| `s:printCode(mode, savePath)` | 打印/保存转换后的代码，用于调试 |
| `s:generateNoiseTexture(size)` | 手动生成一张噪声贴图 |

字段： `s.shader` （真 Shader）、 `s.source` （ `"shadertoy"` / `"fragcoord"` ）、 `s.original` （传入的 pass 正文）、
`s.common` （公共段，若有）、
`s.code` （转换后）、 `s.externs` （插入的声明）、 `s.runtimeFlags` （检测到哪些名字）、
`s.uniforms` （每帧实际赋值的 uniform 列表）、 `s.slots` 、 `s.tuners` 、 `s.hostChannels` 、
`s.time` / `s.frame` / `s.scroll` 。

模块本身另有 `shader.detectSource(code)` 与 `shader.newNoiseTexture(size)` 。

!!! example "转换失败时的排查方式"
    ```lua
    s:printCode()                       -- 打印最终 GLSL
    s:printCode("original")             -- 打印原文
    s:printCode("extern")               -- 只打印插入的声明
    s:printCode("final", "out.glsl")    -- 保存到文件后查看
    ```
    多数编译失败可通过该输出定位：uniform 未被检测到，或某条声明被删了两次。

---

## 多 Pass 工程

ShaderToy 的 "Buffer A / Buffer B / Image" 与 FragCoord 的 "pass1 / Main" 在这里都叫 **pass** 。
前一个 pass 的输出会自动喂给后一个：ShaderToy pass 里它是 `iChannel(j-1)` ，FragCoord pass 里它是 `u_passj` 。
两种 pass 都能通过 `u_main` 读到自己上一帧的结果。

```lua
local proj = shader.newProject()          -- 也接受 newProject(common)

proj:addPass("bufferA", codeA)
proj:addPass("image",   codeB)

-- 每帧
proj:update(dt)

-- 绘制（自己挑时机）
proj:draw()
```

| 方法 | 作用 |
|---|---|
| `newProject(common)` | 新建一个工程； `common` 前置到每个 pass |
| `proj:addPass(name, code, options)` | 加一个 pass，内部各建两张画布做乒乓； `options` 原样传给 `convert` |
| `proj:update(dt)` | 累加工程时间/帧数，并逐个 pass 调 `update(dt)` |
| `proj:draw()` | 依次渲染所有 pass，并把最后一个的结果画到屏幕上 |
| `proj:getCanvas()` | 最后一个 pass 的结果画布（首次 `draw` 前是空白画布） |
| `proj:setChannel(key, texture)` | 向每个声明了该采样器的 pass 绑定纹理 |
| `proj:unload()` | 释放所有画布与 shader |

### 把结果放到图片上

!!! danger "工程不是 Shader"
    `newProject()` 返回的是"一串画布"，没有 `love.graphics.Shader` 也没有 `.shader` 字段，
    所以 `sprite:SetShaders({proj})` 不会生效——贴图没法帮你跑多张画布。能复用的是**输出画布**：

```lua
-- 想放哪放哪：位置、旋转、缩放
love.graphics.draw(proj:getCanvas(), x, y, 0, 0.5, 0.5)

-- 或者当纹理喂给另一个 shader
local s = shader.convert(otherCode)
s:setChannel("u_tex", proj:getCanvas())
s:update(dt); s:apply(); love.graphics.rectangle("fill", 0, 0, 640, 480); s:clear()
```

反方向也可以——把图片**喂进**多 pass 链路，让各个 pass 去后处理一张贴图，而不是从零生成。
在需要的 pass 里声明采样器，然后统一绑定：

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

!!! warning "只有声明了该采样器的 pass 会收到"
    `proj:setChannel` 走每个 pass，只在编译后真的有这个名字的 pass 上赋值，其余静默跳过——
    于是模糊 pass 能读 `u_src`，而最终 pass 只读 `u_pass1` 。在 `update(dt)` 之前绑定，
    下一次 `update` 就会发送。

!!! warning "多 pass 的画布数量与显存占用"
    每个 pass 建 **两张**全屏画布（ `CANVAS_WIDTH × CANVAS_HEIGHT` ）。
    3 个 pass 即 6 张全屏画布，移动端需要计入该占用。切换场景时调用 `unload()` 。

!!! warning "没那么多 pass 时读到的是噪声"
    只有两个 pass 却采样 `u_pass3` 时，读到的不是空画布而是噪声占位图。pass 数量与 `u_passN` 下标要保持一致。

---

## 限制与注意事项

!!! danger "LÖVE 只认 GLSL ES 1.0"
    使用 `textureSize` 、整数除法、 `switch` 、 `in` / `out` 形参、带采样器的结构体、
    非常量循环边界的着色器**一定编译失败**。ShaderToy 上优先选标注为 "Sound" / "Buffer"、
    结构简单且不含 cubemap 的旧版着色器；fragcoord.xyz 上优先选单 pass 的 2D 着色器。
    转换会删掉 `#version` 与 `precision` 行，但无法改写 GLSL ES 3.00 语法。

!!! warning "不支持的 uniform 不会自动补"
    `rules.UNIFORMS` 与 `rules.SAMPLERS` 里列出的名字会自动插入声明，其余（ `iDate` 、 `iChannelTime` 、
    `iSampleRate` 、以及本引擎未建模的 FragCoord 名字）不会。代码里引用了它们，转换时不会插入声明
    → 编译报"未定义变量"。如需支持，在 `rules.lua` 中加一行（extern 文本 + token），
    再在 `init.lua` 的 `binders` 表里补一个函数。

!!! warning "入口函数之外的函数会原样保留"
    转换只改写 `mainImage` / `main` 这一块，其余函数照抄，因此辅助函数可正常使用。
    但如果原文里有**另一个**符合同一形状的函数（例如被注释掉的版本），会被一起改写，导致重复定义。

!!! warning "不支持 FragCoord 的多渲染目标"
    `fragColor1` 、 `fragColor2` 与非 2D 缓冲（cubemap、3D volume）在本库中没有对应实现，
    只写出单个 2D 的 `fragColor` 。

!!! danger "编译失败是 error，不是返回 nil"
    `convert()` 内部直接调 `SE.graphics.newShader` ，语法错会**抛错**。
    加载外部来源的着色器时用 `pcall` 包裹，否则整个场景无法初始化：

    ```lua
    local ok, s = pcall(shader.convert, code)
    if (not ok) then
        print("着色器编译失败：" .. tostring(s))
        return
    end
    ```

!!! warning "`iTime` 是累加 dt，不受战斗暂停影响"
    `update(dt)` 里 `self._time = self._time + dt` 一直往上加。
    暂停菜单不调用 `update` 时该值停止累加，调用后继续累加。需要让动画跟随游戏节奏时，
    传入处理后的 `dt` 。

!!! warning "Y 轴是反的"
    屏幕坐标 y 向下为正，两条转换路径都已经做了一次翻转（见上文公式）。
    但从原站抄来的数学如果本身依赖"y 向上"，视觉上会是上下颠倒的，改公式里的符号即可。
