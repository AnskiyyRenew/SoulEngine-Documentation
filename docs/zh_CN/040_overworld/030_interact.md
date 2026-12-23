---
title: 交互与对话
icon: material/update
---

玩家碰到对象之后的行为全部由**场景脚本**决定。引擎只记录碰撞发生与碰撞对象。

---

## 交互的产生

物理世界的碰撞回调会把接触到的对象记进 `World.interactions` ：

!!! example "interactions 字段"
    - `can_interact` 此刻是否正碰着某个可交互物。
    - `current_object` 碰到的类型（ `"warp"` / `"chest"` / `"sign"` / `"save"` / `"trigger"` ）。
    - `current_id` 碰到的对象的 `id` 。
    - `current_obj` 碰到的运行时对象本身，可以读它的 `properties` 。
    - `touching` **当前碰着的所有对象**的列表（可能不止一个）。

!!! tip "不需要面朝该对象"
    判定只看碰撞，**不要求玩家面向该方向**。原版中需走到告示牌正面的限制在此未实现，发生碰撞即计入。

---

## 读取交互

!!! example "读取方法"
    - `Overworld.getInteractResult(obj_type, id, extra_key)` 是否正碰着符合条件的对象。
        - `obj_type` 类型名，例如 `"warp"` 。
        - `id` 省略时只要类型对就返回 `true` 。
        - `extra_key` 省略（或传数字）时按 `id` 匹配；传**字符串**时按该名字的**自定义属性**匹配（例如 `"rr"` ）。
        - 按属性匹配时**返回该属性的值**（不是 `true` ）：`rr` 为 `3` 时返回 `3` ，可直接作为编号使用。
    - `Overworld.getTouchResult(obj_type, id, extra_key, respect_lock)` 同上，但检查 `touching` 里的**每一个**对象而不是只查最后碰到的那个。第四个参数传 `true` 时套用与 `getInteractResult` 相同的对话/控制/过场锁。
    - `Overworld.FindObject(obj_type, id, extra_key)` 不要求碰到，直接在整个地图上找，返回运行时对象表。
        - `obj_type` 一般写**单数**（ `"warp"` / `"mark"` / `"chest"` ），内部会拼成 `objects["warps"]` 去查；直接传复数键（ `"warps"` ）也可以。
    - 只想判断“此刻是否碰到某个对象”而不走交互流程时，用 `Char.IsTouching(obj)` / `Char.GetTouching(type)` ，见 [角色](./020_char.md) 。

!!! warning "`getTouchResult` 默认跳过控制锁"
    `getInteractResult` 和 `onConfirm` 在这些情况下返回 `false` ：对话刚结束的那一帧、 `Char.controlling` 为 `false` 、 `Char.cutscene` 为 `true` 。<br>
    **`getTouchResult` 默认全部跳过**，除非第四个参数传 `true`。它只读 `touching` 列表，所以：

    - 玩家被锁着（对话中 / 菜单里 / 过场中）时它照样返回 `true` ；
    - 用它做触发时，关闭对话的那一次确认键会再次打开对话，需传 `true` 或自行添加 `FLAG` 等去重手段。

!!! tip "旧脚本的第四个参数会被忽略"
    `getInteractResult` 的旧签名有一个第 4 参数（原为朝向判定的开关）。<br>
    当前**接收但直接忽略**，仅为兼容旧场景脚本。朝向判定已移除（见上一条），新代码不传入该参数。

!!! warning "重叠时用 getTouchResult"
    `getInteractResult` 只看"最后碰到的那一个"。两个触发区叠在一起时，先碰到的会被后碰到的顶掉。<br>
    只要有一个命中即生效的场合（例如进入某个房间），均使用 `getTouchResult` 。

```lua
-- 碰到了 id 为 1 的 warp
if (Overworld.getInteractResult("warp", 1)) then ... end

-- 碰到了 rr 这个自定义属性等于 1 的 trigger
if (Overworld.getInteractResult("trigger", 1, "rr")) then ... end

-- 只要碰到任意告示牌
if (Overworld.getInteractResult("sign")) then ... end
```

---

## 一键确认

`onConfirm` 将碰撞判定与确认键合并为一次调用：

!!! example "确认方法"
    - `Overworld.onConfirm(type_name, id, sub_key, func)` 条件满足且按下确认键时执行 `func` 。
        - `sub_key` 可省略；传了就额外按该自定义属性匹配一次。
        - 省略 `sub_key` 时第三个参数直接就是回调函数。

```lua
Overworld.onConfirm("sign", 1, function ()
    Overworld.dialogNew({"* 这是一块告示牌。"})
end)

Overworld.onConfirm("trigger", 1, "rr", function ()
    Overworld.ChangeScene("Overworld.scene_ruins", 2, "down")
end)
```

---

## 注册式交互

`Overworld.RegisterInteract(type_name, id, sub_key, callback, mode)` 注册一次，之后由 `Overworld.Update` 每帧检查。匹配规则与 `onConfirm` 相同。

| 模式 | 触发条件 |
|---|---|
| `"confirm"`（默认） | 碰到对象 + 按确认键 |
| `"touch"` | 碰到对象即可，不按确认键 |
| `"once"` | 只在第一次碰到时触发 |
| `"confirm_once"` | 只接受一次确认 |

```lua
Overworld.RegisterInteract("sign", 1, function ()
    Overworld.dialogNew({"* 这是一块告示牌。"})
end)

Overworld.RegisterInteract("warp", 2, function ()
    Overworld.ChangeScene("Overworld.scene_ruins", 1, "down")
end, "touch")
```

`RegisterInteract` 返回注册表；`Overworld.UnregisterInteract(entry)` 单独移除，`Overworld.ClearInteracts()` 清空全部。`Overworld.Init` 会自动清空，所以注册要放在加载地图之后。回调在 `Overworld.Update` 的地图/UI 更新之后执行，四种模式都受对话/`Char.controlling` 锁与 `Char.cutscene` 过场锁约束。

---

## 对话

!!! example "对话方法"
    - `Overworld.dialogNew(texts, position)` 弹一个对话框，返回 `dialog` 对象。
        - `texts` 文本数组。
        - `position` `"down"` （屏幕下方）或 `"up"` （上方）。省略时由 `Overworld.ui_prefer` 决定。
    - `Overworld.ui_prefer` 不传 `position` 时采用的值。
        - `"auto"` （默认）按玩家在画面中的位置判定：低于 `ui_threshold` 时出在上方，否则出在下方。
        - `"down"` ／ `"up"` 固定一侧，不再自动判定。
    - `Overworld.ui_threshold` `"auto"` 的判定线，画布坐标 Y，默认 `320` （480 的三分之二）。
    - `Overworld.ResolveUIPosition()` 返回这一帧会采用的值， `"up"` 或 `"down"` 。
    - `Overworld.FlipY(y)` 把画布 Y 绕中线 `240` 镜像，即 `480 - y` 。

两个位置共用同一个框与同一份文字偏移：切换时只移动框，框内文字相对框的偏移量保持不变，因此文字不会跟着镜像翻转。

返回的 `dialog` 对象带 `block`（白边黑底的框）与 `text`（打字机对象）两个字段，以及下面这些方法：

!!! example "对话框方法"
    - `dialog:PauseTypewriter()` 暂停打字机：当前行保持显示，打字、跳过与确认推进都冻结；暂停期间按下的确认若打在已经显示完的行上会被记住，恢复后自动推进该行。
    - `dialog:ResumeTypewriter()` 恢复打字机。
    - `dialog:OnComplete(fn)` 叠加完成回调（参数为 `dialog` 本身），对话正常播完或 `Close()` 时按注册顺序各执行一次；返回 `dialog` 。对话已关闭时注册会立即执行。
    - `dialog:Close()` 立刻关闭对话并执行清理与完成回调。
    - `dialog:IsOpen()` 对话是否仍打开。
    - `dialog.text` 仍是底层 `Typers.EText` ，可直接使用 `Pause()` / `Resume()` / `OnComplete(fn)` 等方法。

引擎在对话结束时销毁框，并只释放自己持有的 `dialog` 锁：

```lua
local dialog = Overworld.dialogNew({"* 你捡起了一块石头。"})
dialog:OnComplete(function ()
    -- 后续逻辑；此时框已销毁、dialog 锁已释放
end)

-- 演出途中需要暂时冻住台词
dialog:PauseTypewriter()
Char.Play({
    Char.WalkTo(520, 140),
    Char.Do(function () Audio.PlaySound("snd_knock.wav") end),
}):OnDone(function ()
    dialog:ResumeTypewriter()
end)
```

旧的 `dialog.text._onComplete` 单回调字段仍然兼容，但覆盖它时要自行调用原回调；新代码建议用 `dialog:OnComplete` 。 `Typers.EText` 的暂停与完成回调见 [打字机](../020_basic/030_typers.md) 。

!!! note "过场中调用 `dialogNew`"
    `Overworld.dialogNew` 不检查 `Char.cutscene` ，因此过场中（ `Char.cutscene = true` ）可以直接调用。<br>
    它也允许在仅持有 `sequence` 锁时打开（例如在 `Char.Do` 回调里），但已有 `dialog` 锁或 `transition` 锁时返回 `nil` 。对话结束只释放自己的 `dialog` 锁：其他锁还在时玩家仍保持锁定。

![OW-04](../img/040_overworld/ow_04_dialog.png)

---

## 切换场景

!!! example "切场景方法"
    - `Overworld.ChangeScene(scene, mark, direction, opts)` 淡出并切换到另一个场景，成功返回 `true` ，被锁挡住时打印警告并返回 `false` 。
        - `scene` 目标场景名，例如 `"Overworld.scene_ruins"` 。
        - `mark` 落到目标地图的第几个出生点，默认 `1` 。
        - `direction` 落地后的朝向。传了就以它为准；不传则先用目标 mark 在 Tiled 里写的 `direction` ，都没有才用 `"down"` 。
        - `opts` 可选表；第三个参数直接传表时也按 `opts` 处理。 `opts.carry` 是一张一次性交接表，见下。

调用时先检查玩家状态：无锁时放行；只持有 `sequence` 锁（在演出序列步骤里调用）时也放行；其余锁都会拒绝调用。随后取得 `transition` 锁、清空当前演出序列、开始淡出，等到黑幕全黑时才真正切场景。同时把 `DATA.room` / `marker` / `direction` 写进存档。

!!! tip "跨地图传数据：持久状态写 DATA，一次性交接用 carry"
    需要随存档长期保留的状态写在 `DATA` 或 `FLAG` ；只在下一个场景用一次的值用 `carry` ：

    ```lua
    Overworld.ChangeScene("Overworld.scene_hall", 1, "up", {
        carry = { note = true },
    })

    -- 目标场景
    local note = Overworld.TakeCarry("note")  -- 读到 true，同时该键被移除
    ```

    `carry` 不会写进存档：每个键读取一次即消费；下一次 `ChangeScene` 会整体替换它；不是切场景触发的 `Overworld.Clear()` 会丢弃它。

---

## 一份完整的场景脚本

将上述各部分组合起来：

```lua
local scene = {}
local ow = ImportFile("Overworld")

ow.Init("Maps/main_scene/sol.lua")
ow.SetMusic("Start.ogg")

function scene.update(dt)
    ow.Update(dt)

    -- 告示牌
    ow.onConfirm("sign", 1, function ()
        ow.dialogNew({"* 欢迎来到遗迹。", "* 请小心脚下。"})
    end)

    -- 存档点
    ow.onConfirm("save", 1, function ()
        local save = ow.FindObject("save", 1)
        ow.SaveInteract({"* 你感到了希望。"}, "遗迹 - 入口", save.position, "down")
    end)

    -- 箱子
    ow.onConfirm("chest", 1, function ()
        ow.ChestInteract("chest")
    end)

    -- 传送
    ow.onConfirm("warp", 1, function ()
        ow.ChangeScene("Overworld.scene_ruins", 2, "down")
    end)

    -- 自定义触发区：走进去就说一句话（只说一次）
    if (ow.getTouchResult("trigger", 1, "rr") and not FLAG["said_hello"]) then
        FLAG["said_hello"] = true
        ow.dialogNew({"* ……这里好安静。"})
    end
end

function scene.draw()
    ow.Draw()
end

function scene.clear()
    ow.Clear()
    Layers.clear()
end

return scene
```

---

## 常见问题

!!! warning "对话刚结束的那一帧，`getInteractResult` 一律返回 false"
    引擎有一个**单帧锁**：文本播完的那一帧，所有 `getInteractResult` 调用都会返回 `false` （ `getTouchResult` 默认不受影响，第四个参数传 `true` 时同样受锁）。<br>
    该锁用于避免关闭对话的那一次确认键立即再次打开对话的死循环。<br>
    在同一帧内连续触发两个交互时，第二个不会执行，需将其移至下一帧，或自行实现状态机。

!!! warning "`Char.controlling` 为 false 或 `Char.cutscene` 为 true 时 `getInteractResult` 返回 false"
    `getInteractResult` 与 `onConfirm` 在玩家被锁（模态锁或过场锁）时返回 `false` 。<br>
    锁定玩家后未恢复时，这些交互会**静默失效**。<br>
    `getTouchResult` 与 `FindObject` 默认不看这些字段；给 `getTouchResult` 第四个参数传 `true` 才套用同一门控。

!!! tip "对话框要跟随镜头"
    自定义 UI 时使用 `GetRelativePos(x, y)` 换算坐标，不直接写入屏幕坐标——镜头位置会变化。
