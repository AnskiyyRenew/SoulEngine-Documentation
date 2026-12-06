---
title: 资源预加载
icon: material/update
---

把一整个目录的资源提前解码进缓存，让后续的 `Sprites.CreateSprite` 和 `Audio.PlaySound` / `PlayMusic` 第一次用到时**不再卡顿**。

当 `Game/Resources/` 下的资源变多之后，进入场景的瞬间会出现短暂停顿：每张图、每段音频在第一次被引用时才解码。`SE.Preload` 用于在合适的时机（比如场景切换时、加载界面里）一次性把它们解码好，之后调用就是直接命中缓存。

预加载只遍历 **Game 区**（ `Game/Resources/` ），不会去碰主 `Resources/` 。主资源目录里往往有几千个文件，全遍历一遍能卡几十秒，因此引擎不处理该目录。

---

## SE.Preload

```lua
SE.Preload("Sprites/Test")          -- Game/Resources/Sprites/Test/ 下全部图片
SE.Preload("Music", "Sounds/ui")    -- 一次预加载多个目录
SE.Preload("Sprites/")              -- 末尾斜杠可有可无
```

参数是可变个数的路径字符串，每个路径会被归一成一个 Game 区目录，然后**递归**遍历（包括所有子文件夹）。

| 路径写法 | 实际遍历的目录 |
|---|---|
| `"Music"` | `Game/Resources/Music/` 整树 |
| `"Sprites/Test"` | `Game/Resources/Sprites/Test/` 整树 |
| `"Sounds/ui/voice"` | `Game/Resources/Sounds/ui/voice/` 整树（多级子路径也行） |
| `"Game/Resources/Music"` | 等价于 `"Music"` |

返回值是**实际交给加载器的文件数**。同一目录重复传入只算一次；扩展名不在分发表里的文件、以及没有预加载钩子的字体文件都不计入。

### 路径里的类型名

路径的第一个段必须是引擎认识的资源类型：

| 类型名 | 加载到 | 对应基础篇 |
|---|---|---|
| `Sprites` | 贴图缓存（ `sprites.cache` ） | [贴图](../020_basic/020_sprites.md) |
| `Sounds` | 音效缓存（ `Audio.cache` ， static） | [音频](../020_basic/050_audio.md) |
| `Music` | 音乐缓存（ `Audio.cache` ， stream） | [音频](../020_basic/050_audio.md) |
| `Fonts` | 跳过：字体没有缓存，也没有预加载钩子 | 字体 |

类型名不匹配会打一条 WARNING 并跳过这个路径，不会中断执行。

### 扩展名分发

按文件后缀决定走哪个加载器，和文件夹类型不一致时**以扩展名为准**（一张 `.wav` 即使放在 `Sprites/` 下也当音频处理）：

- 图片： `png` / `jpg` / `jpeg` / `bmp` / `tga` / `hdr` / `dds`
- 音频： `wav` / `ogg` / `mp3` / `flac` / `aiff` / `it` / `xm` / `mod` / `s3m`
- 字体： `ttf` / `ttc` / `otf` / `fnt`

其它后缀（ `README.md` 、 `.txt` 之类）会被静默跳过。

---

## SE.PreloadAll

```lua
SE.PreloadAll()
```

把整个 `Game/Resources/` 一次性跑一遍。返回加载的文件数。

!!! warning "PreloadAll 的遍历开销"
    这会遍历 Game 区所有资源。Game 区里也有几百个文件时，进游戏前调用一次依然会有可感知的卡顿。
    另一种做法是按场景划分，只对所需的那几个子目录调用 `SE.Preload`。

---

## 分帧加载与进度

`SE.Preload` 会阻塞到队列里的文件全部解码完成，同一个调用里画的进度条只会停在 0% 或 100%。`SE.Preload.Begin` 把工作拆开：调用时只遍历目录、建立任务列表（不解码），之后每次 `SE.Preload.Step` 解码一个受时间预算限制的片段。

```lua
local preloader = SE.Preload.Begin("Sprites/Intro", "Music/Intro")
local finished = false

function LoadingScene:update()
    finished = SE.Preload.Step(preloader, 8)   -- 本帧最多花 8 毫秒
    if finished then
        switchToNextScene()
    end
end

function LoadingScene:draw()
    local progress = SE.Preload.GetProgress(preloader)   -- 0 .. 1
    love.graphics.rectangle("fill", 0, 0, 320 * progress, 8)
    love.graphics.print(("%d%%"):format(math.floor(progress * 100)), 0, 16)
end
```

队列清空后 `Step` 返回 `true`，循环不需要额外的计数器。

| 调用 | 返回 | 说明 |
|---|---|---|
| `SE.Preload.Begin(...)` | 任务 | 路径写法与 `SE.Preload` 相同。只建列表，不解码。 |
| `SE.Preload.BeginAll()` | 任务 | 同上，范围是整个 `Game/Resources/`。 |
| `SE.Preload.Step(job, ms)` | `done` | `ms` 是时间预算；传 `nil` 或 `0` 表示这一次调用就把剩余文件全部跑完。 |
| `SE.Preload.GetProgress(job)` | `0 .. 1` | 已尝试文件数 ÷ 队列文件数；队列为空时返回 `1`。 |
| `SE.Preload.IsDone(job)` | `boolean` | 取消之后也是 `true`。 |
| `SE.Preload.Finish(job)` | `integer` | 同一任务的阻塞版；返回队列文件数。 |
| `SE.Preload.Cancel(job)` | — | 丢弃剩余文件，已解码的仍留在缓存里。 |

任务本身是普通表，运行期间可以读：`job.total`（队列文件数）、`job.index`（已尝试文件数）、`job.loaded`（加载器报告成功的数量）。`SE.Preload(...)` 与 `SE.PreloadAll()` 仍是阻塞写法、仍返回文件数，已有调用无需改动。

时间预算在文件之间检查，不包含单次解码内部，所以一张特别大的图仍会占掉它需要的那一帧时间；预算按目标机上最慢的单个资源来选。

---

## 调用时机

预加载本身是「遍历 + 解码」，一次性阻塞的写法适合放在**没有渲染压力的瞬间**：

- 加载界面（如果有自定义 loading 场景）。
- 场景的初始化回调里，**在创建第一批 sprite / 播放第一批音频之前**。
- 切场景前的过渡帧。

加载界面本身要持续作画时，改用上文的 `SE.Preload.Begin` + `SE.Preload.Step`，把解码摊到多帧。

不要每帧调用，也不要放在 `update` 里：预加载的作用是"提前执行一次"，重复调用不会重新解码，只刷新时间戳，仍会遍历目录。分帧任务例外——它本来就是每帧推进一次，直到 `Step` 报告完成。

---

## 和 CreateSprite / PlaySound 的关系

预加载做完之后，调用方**完全无感**：

- `Sprites.CreateSprite("foo.png")` 会照常按路径查 `sprites.cache` ，命中就直接用，不命中再解码——预加载只是把"命中"这件事提前发生。
- `Audio.PlaySound("foo.wav")` / `PlayMusic` 会从 `Audio.cache` 里**克隆**一个模板 Source 出来用，克隆共享底层解码 buffer（音效）或文件句柄（音乐），所以不会每次播放都重新解码。

也就是说：**调过 `SE.Preload` 之后，`CreateSprite` / `PlaySound` 的调用方式不变**，缓存复用由引擎自动完成。

---

## 设计要点

- **只走 Game 区**：主 `Resources/` 不在遍历范围内。把要预加载的资源放进 `Game/Resources/Sprites/<子目录>/` 之类的地方，再用 `SE.Preload("Sprites/<子目录>")` 就能精确预热。
- **幂等**：对同一个路径重复预加载不会重新解码，只刷新缓存时间戳。所以场景反复进出是安全的。
- **不创建实例**：`Sprites.PreloadFile` 只把图片和 ImageData 塞进缓存，不会真的画到屏幕上。是否显示、画在哪，仍由后续调用的 `CreateSprite` 决定。
- **LRU 仍然有效**：预加载进来的图片照样受 `OPT_LRU_SPRITES` 的 LRU 回收管，长时间没被任何 sprite 引用的会被清掉——和正常加载的图遵循同一套生命周期。
