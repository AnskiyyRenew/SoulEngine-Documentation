---
title: 角色
icon: material/update
---

主世界中可移动的玩家角色。它由一个物理体驱动，一张贴图跟随，行走动画按贴图帧轮播。

模块路径： `Scripts/Libraries/Overworld/char.lua` ，以全局 `Char` 出场。

---

## 走路贴图

四向各一组帧，默认用 `Frisk` 那套：

```lua
Char.sprites = {
    up    = {"Overworld/Frisk/spr_f_maincharau_0.png", ...},
    down  = {"Overworld/Frisk/spr_f_maincharad_0.png", ...},
    left  = {"Overworld/Frisk/spr_f_maincharal_0.png", ...},
    right = {"Overworld/Frisk/spr_f_maincharar_0.png", ...},
}
```

!!! example "贴图方法"
    - `Char.SetPlayerSprites(tab)` 整组替换。表结构必须和上面一致（四个方向各一个数组）。
    - `Char.SetPosition(x, y, direction)` 设置位置与朝向。地图载入后由引擎自动调用。
    - `Char.Init()` 创建贴图与物理体。地图载入时自动调用，通常无需手动调用。同时会清空玩家的全部具名锁与 `Char.cutscene` 。
    - `Char.Destroy()` 销毁贴图与物理体。

!!! tip "替换主角贴图无需修改代码"
    这些路径由 `Sprites` 解析，遵循**Game 区优先**规则。<br>
    若需替换角色，将同名文件放入 `Game/Resources/Sprites/Overworld/Frisk/` 即可被自动使用（前提是**文件名与帧数一致**）。<br>
    另一种方式是在场景中调用 `Char.SetPlayerSprites{...}` 替换为另一套路径。

贴图的**锚点在脚底**。碰撞盒由贴图的实际缩放尺寸推导：

- 宽 = 贴图宽 × `Char.collision_width_ratio` （默认 `0.95` ）。
- 高 = 贴图高 × `Char.collision_height_ratio` （默认 `1/3` ）。
- 底边与贴图底边对齐，物理体的位置就是碰撞盒中心。

默认 Frisk 贴图放大 2 倍后为 `40 x 60` ，对应碰撞盒正好是 `38 x 20` ，与旧版一致。贴图比物理体高出的偏移由引擎按盒子自动计算，不再固定为 `20` 像素。

获取玩家脚下位置用精灵坐标（ `Char.currentSprite.x/y` 或 `Char.Teleport` 的入参），获取碰撞盒用 `Char.GetBox` 或 `Char.collision.body` 。

---

## 属性

!!! example "Char 属性"
    - `currentSprite` 当前贴图对象。玩家尚未生成时为 `nil` ，编写场景逻辑时需判空。
    - `direction` 当前朝向（ `"up"` / `"down"` / `"left"` / `"right"` ）。
    - `controlling` **是否没有任何具名锁**。由 `Char.Lock` / `Char.Unlock` 自动镜像；为 `false` 时玩家不读输入、 `Overworld.dialogNew` 、交互与菜单均无法发起。旧的直接赋值写法仍然有效，但会与具名锁的恢复互相覆盖，混用前见下文「锁定操作」 。
    - `cutscene` **过场锁**：当前是否有脚本过场在压制玩家操作。为 `true` 时玩家不能移动、不能触发交互、不能打开菜单，但不阻止 `Overworld.dialogNew` ；由场景自行置位和清除。
    - `collision_width_ratio` / `collision_height_ratio` 碰撞盒相对贴图的宽、高比例，默认 `0.95` 与 `1/3` 。需在 `Char.Init()` 之前设置才会作用到物理体。
    - `walk_speed` 行走速度，单位像素/秒，默认 `200` 。手操移动和脚本走位共用该值。
    - `isMoving` 这一帧是否真的移动了。
    - `animationFrame` / `animationTime` 走路动画帧号与计时。
    - `x` / `y` 出生（或最近一次 `SetPosition` ）的坐标。
    - `collision.body` / `.shape` / `.fixture` 物理三件套。碰撞盒定义见 `Char.GetBox` 。
    - `friskdance` 是否启用 Frisk Dance 彩蛋（读自全局开关 `EnableFriskDance` ）。
    - `frisk_dancing` 此刻是否正在跳。

---

## 锁定操作

### 具名锁

多个系统可能同时需要占用玩家（例如过场序列里弹出了对话），因此引擎用**具名锁**而不是单个布尔值管理占用状态：

!!! example "锁方法"
    - `Char.Lock(reason)` 取得名为 `reason` 的锁并返回 `true` ；同名重复取得直接返回 `false` ，不会叠加计数。
    - `Char.Unlock(reason)` 释放自己持有的锁；释放未持有的锁静默返回 `false` 。
    - `Char.IsLocked(reason)` 不传参数时返回玩家是否被任意锁占用；传名字时只判断该锁。
    - `Char.GetLocks()` 返回当前全部锁名（按字母排序）。
    - `Char.ClearLocks()` 清空所有锁。

```lua
Char.Lock("my_ui")      -- 玩家停下，controlling 变为 false
-- ... 自定义界面 ...
Char.Unlock("my_ui")    -- 没有其他锁时 controlling 恢复为 true
```

`Char.controlling` 始终等于“没有任何锁”，**谁取得、谁释放**，一个系统释放不会把另一个系统还持有的玩家提前放出来。引擎内部使用的锁名：

| 锁名 | 持有者 |
|---|---|
| `dialog` | `Overworld.dialogNew` 打开的对话框 |
| `stat` / `save` / `chest` | 菜单、存档页、箱子页 |
| `item` | 物品贴图展示（ `Game/Logics/items.lua` 的 `show_sprite` ） |
| `encounter` | `Overworld.Encounter` 遇敌演出 |
| `transition` | `Overworld.ChangeScene` 切场景期间 |
| `sequence` | `Char.Play` 排队的演出序列 |

!!! warning "直接写 `Char.controlling` 只适合独占场景"
    旧代码里的 `Char.controlling = false` / `true` 仍然可用，但它背后没有锁记录：若此时再使用具名锁，锁释放时重算的 `controlling` 会覆盖手写值。新代码请统一用 `Char.Lock` / `Char.Unlock` 。

### 过场锁

`Char.cutscene` 是与具名锁独立的一个开关，用于“过场期间禁操作，但仍允许弹对话”：

| 状态 | 禁止移动 | 禁止交互与菜单 | 阻止 `dialogNew` | 阻止 `ChangeScene` |
|---|---|---|---|---|
| 任意具名锁（ `Char.controlling == false` ） | 是 | 是 | 是 | 是，但仅有 `sequence` 锁时放行 |
| `Char.cutscene == true` | 是 | 是 | 否 | 否 |

```lua
Char.cutscene = true       -- 过场开始：禁止移动、交互与菜单
-- ... 镜头与动画 ...
Overworld.dialogNew({"* 过场里的对话。"})  -- 仍可弹出
Char.cutscene = false      -- 过场结束：恢复操作
```

`Char.cutscene` 为 `true` 时， `getInteractResult` 、 `onConfirm` 与 `RegisterInteract` 回调也会失效；过场内部需要检测接触时，给 `getTouchResult` 第四个参数传 `false` 。

`Overworld.ChangeScene` 在 `Char.controlling` 为 `false` 时仍会检查锁：**只持有 `sequence` 锁**（也就是在演出序列步骤里调用）时放行，其余锁都会让它打印警告并返回 `false` 。 `Overworld.dialogNew` 在只持有 `sequence` 锁时也能打开，因此可以在 `Char.Do` 里直接起对话。

!!! warning "未释放锁或未恢复 `cutscene` 的后果"
    锁没有释放、或 `Char.cutscene` 停在 `true` 时，玩家将持续无法移动，且不会有任何报错提示。 `Char.Init()` 会在每次地图载入时清空全部具名锁并把 `Char.cutscene` 重置为 `false` 。

---

## 碰撞盒与接触查询

### 读取碰撞盒

`Char.GetBox(x, y)` 按当前贴图的实际缩放返回精灵坐标系下的轴对齐碰撞盒 `l, t, r, b` （左上右下）；不传坐标时取当前贴图位置。

```lua
local l, t, r, b = Char.GetBox(Char.currentSprite.x, Char.currentSprite.y)
```

`Char.Init()` 创建物理 fixture 时使用同一份定义，因此 `Char.GetBox` 、物理碰撞与 `Char.Teleport` 始终指向同一个盒子。修改 `collision_width_ratio` / `collision_height_ratio` 后需要重新 `Char.Init()` （通常在 `ow.Init` 之前设置即可）。

### 接触查询

`Char.IsTouching` 与 `Char.GetTouching` 读取物理世界的 `beginContact` / `endContact` 记录，能识别矩形、多边形、椭圆、旋转墙等所有形状，不会出现自己用 AABB 判断时的越界或误判。

!!! example "接触方法"
    - `Char.IsTouching(target, id)` 是否正接触某个对象。 `target` 传运行时对象表（如 `Overworld.FindObject("wall", 3)` 的结果），或传类型名字符串（可再传 `id` 过滤）。传类型名时不传 `id` 表示任意该类型对象。
    - `Char.GetTouching(type_name)` 返回当前接触的全部运行时对象数组； `type_name` 省略时返回所有类型。每个对象只出现一次。

```lua
local door = Overworld.FindObject("warp", 3)
if Char.IsTouching(door) then
    Overworld.ChangeScene("Overworld.scene_sans_3")
end

if Char.IsTouching("wall", 12) then
    -- 正贴着 id 为 12 的墙
end

for _, obj in ipairs(Char.GetTouching("trigger")) do
    -- 当前接触到的所有 trigger
end
```

---

## 朝向与传送

!!! example "朝向与位置方法"
    - `Char.ApplyFace(dir)` 立即转向（ `"up"` / `"down"` / `"left"` / `"right"` ），并把走路动画重置到第 1 帧。字符串不合法时打印警告并返回 `false` 。
    - `Char.Teleport(x, y)` 把玩家瞬移到精灵中心 `(x, y)` ，物理体同步移到碰撞盒中心并清零速度。演出、过场和读档恢复都用它。
    - `Char.SetPosition(x, y, direction)` 只记录下次 `Char.Init()` 使用的出生点与朝向，不会移动当前玩家。

`Char.Face(dir)` 是下面演出序列里的转向步骤；需要**马上**转向时用 `Char.ApplyFace(dir)` 。

---

## 脚本化走位与演出序列

过场、开门、NPC 式走位等脚本动作可以交给 `Char.Sequence` 排队执行，不必在每个场景里重复实现 walkTo / lookAt / delay 队列。

!!! example "步骤构造"
    - `Char.WalkTo(x, y, opts)` 走到精灵坐标 `(x, y)` 。 `opts` 全部可选：
        - `dir` 整个走位过程保持的朝向；省略时按移动方向转身。
        - `speed` 本次走位速度（像素/秒），默认 `Char.walk_speed` 。
        - `first_dir` 传 `"horizontal"` 或 `"vertical"` 时把直线拆成两段轴对齐折线，先走水平或先走垂直那一段，用于 L 形路线；省略时直线走向目标。也接受 `"x"` / `"y"` 简写。
        - `stopOnWall` 默认 `true` ：驱动真实物理体，被墙挡住就结束该步；传 `false` 时改用瞬移穿墙，只按坐标移动。
    - `Char.Face(dir)` 转向并把走路帧重置为第 1 帧，不移动。
    - `Char.Delay(seconds, opts)` 等待 `seconds` 秒； `opts.hide = true` 时期间隐藏玩家贴图，结束后恢复。
    - `Char.Do(fn)` 执行一个回调，回调参数为所属序列。
    - `Char.WaitUntil(predicate)` 每帧调用 `predicate()` ，返回 `true` 后继续。常用于等待对话关闭（ `not dialog:IsOpen()` ）或外部状态。

!!! example "序列方法与行为"
    - `Char.Sequence(steps)` 用步骤数组创建序列对象（步骤会被复制，同一份步骤可复用）。
    - `Char.Play(input)` 开始执行序列对象或步骤数组；已有序列在跑时排队（FIFO）。期间持有 `sequence` 锁，最后一个序列结束后才释放。
    - `seq:OnDone(fn)` 正常结束时触发一次，回调参数为序列对象；已经结束时会立即调用。
    - `seq:Pause()` / `seq:Resume()` 暂停/继续；暂停时立即冻结当前速度。
    - `seq:Cancel()` 取消该序列，不触发 `OnDone` 。
    - `seq:IsDone()` 是否已结束。
    - `Char.ClearSequences()` 终止所有运行中与排队的序列并释放 `sequence` 锁，不触发 `OnDone` 。

走位由 `Map.Update` 在物理步进之后、 `Char.Update` 写入速度之前推进，因此：

- 走位期间 `Char.Update` 忽略键盘输入；序列持有 `sequence` 锁，手操也不会与脚本抢速度。
- 撞墙由 Box2D 处理。连续两帧沿前进方向几乎没有位移时判定被挡：当前 `WalkTo` 结束、 `seq.blocked` 置为 `true` ，队列继续执行后续步骤。 `stopOnWall` 为默认值 `true` 时走位会在墙前自动停下。
- 零距离的 `WalkTo` 直接跳过且**不改变朝向**。
- 到达每一段终点时会精确贴到目标坐标并把朝向重置为第 1 帧，与手操落地效果一致。
- `Overworld.ChangeScene` 与 `Overworld.Encounter` 会清空当前序列。

```lua
local dialog = ow.dialogNew({"* 我去看看门。"})
dialog:PauseTypewriter()                -- 走位期间冻住台词

Char.Play({
    Char.Face("right"),
    Char.WalkTo(520, 140),              -- 沿走廊走到门前
    Char.WalkTo(520, 120, { first_dir = "vertical", stopOnWall = true }),
    Char.Delay(0.2, { hide = true }),
    Char.Do(function ()
        Audio.PlaySound("snd_knock.wav")
    end),
}):OnDone(function ()
    dialog:ResumeTypewriter()
end)
```

---

## Frisk Dance

原版中**贴着墙按上+下**触发的彩蛋。开关为全局变量 `EnableFriskDance` ，引擎启动时会读入 `Char.friskdance` 。

- **开始**：面朝上、正顶着墙、同时按住上+下。
- **维持**：持续按住上+下，并且**竖直方向位移为 0**（即仍贴着墙），就会继续跳——**左右滑动不算中断**。
- **中断**：竖直方向一旦发生位移（走离墙面、被顶穿、掉落），或松开上/下，立即停止并转回面朝上。

跳跃时角色在 `up` / `down` 两组贴图之间切换，同时仍可左右移动。

如需关闭，在场景中设置：

```lua
Char.friskdance = false
```

---

## 移动的实现

`Char.Update` 每帧执行四步：

1. 读取四个方向键，按 `Char.walk_speed` （默认 `200` 像素/秒）计算速度；有活动序列时改用序列给出的速度。 `Char.controlling` 为 `false` 或 `Char.cutscene` 为 `true` 时跳过输入读取，速度固定为 `0` 。
2. 记录**第一个按下的方向**，在松开之前不会被其他方向取代，因此改变方向前必须先松开按键。
3. 将速度写入物理体，由 Box2D 处理撞墙。
4. 让贴图跟随物理体（按碰撞盒偏移换算），并按速度切换行走帧。

!!! tip "顶到墙的判定条件"
    引擎判定**顶到墙**的方式是：物理体该帧在**竖直方向位移为 0**。斜向推动不满足该条件，必须先正对墙面；同理，跳跃过程中竖直方向一旦滑动，判定即失效，彩蛋中断。<br>
    判定带 `0.5` 像素的容差，因此贴墙时的细微抖动不会导致判定失效。

---

## 传送玩家

不切换场景，仅改变玩家位置：

```lua
Char.Teleport(x, y)                 -- 精灵中心移动到 (x, y)，物理体同步
Char.SetPosition(x, y, "down")      -- 同时记录为下次加载的出生点
```

切场景则走 `Overworld.ChangeScene` ，详见 [交互与对话](./030_interact.md) 。
