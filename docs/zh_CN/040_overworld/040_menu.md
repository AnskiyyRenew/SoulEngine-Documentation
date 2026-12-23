---
title: 菜单 · 存档 · 箱子
icon: material/update
---

主世界中弹出并覆盖画面的界面已由引擎实现，直接调用即可。

---

## 菜单 `Stat`

玩家按 **菜单键**（ `Controller.GetState("menu")` ）自动打开，无需额外代码。

模块路径： `Scripts/Libraries/Overworld/stat.lua` ，以全局 `Stat` 出场。

!!! example "菜单方法"
    - `Stat.Update(dt)` 每帧调用，负责开菜单与处理输入。引擎已经接好。
    - `Stat.Destroy()` 关闭菜单并恢复玩家操作。
    - `Stat._created` 菜单此刻是否开着。
    - `Stat._page` 当前子页面，取的是**小写字符串**： `"idle"` / `"item"` / `"item2"` / `"stat"` / `"cell"` 。
        - `"idle"` 表示菜单已打开、光标停留在三个大按钮上的状态（对应下面的 `ITEM` / `STAT` / `CELL` 那一层）；
        - `"item2"` 表示在背包中选中某件物品后进入的 `使用` / `信息` / `丢弃` 三选一界面。

### 三个子页面

| 页面 | 内容 | 显示条件 |
|---|---|---|
| `ITEM` | 背包（最多 8 格） | 始终有；背包为空时文字变暗 |
| `STAT` | 名字、LV、HP、攻防、武器防具、EXP | 始终有 |
| `CELL` | 电话联系人（最多 10 格） | `DATA.player.getcell` 为 `true` 时才有 |

> 表里的 `ITEM` / `STAT` / `CELL` 是**界面上三个按钮的名字**，不是 `Stat._page` 的值——后者一律小写。

进入 `ITEM` 后再按一次确认会进入 `使用` / `信息` / `丢弃` 三选一界面（ `_page` 变为 `"item2"` ）。

!!! note "第三级菜单的动作路由"
    在 `item2` 选中某项动作并按确认后，引擎调用 `ITEMS.DoItemAction(物品id, 动作名)` ，按 id 在 `Game/Logics/items.lua` 的 `_actions` 里查注册函数并执行。**未注册的物品走默认回退**（组装通用提示； `drop` 时移出背包）。详见 [初始化与场景骨架 → ITEMS](./000_init.md) 。<br>
    进入 `item2` 的同一帧会被 `input_lock` 吞掉一次输入，避免打开子菜单的确认键直接触发所选动作。 `CELL` 页面选中某联系人后按确认则调用 `ITEMS.DoCellAction(联系人id)` 。

!!! tip "空背包不进入物品页"
    背包为空时在 `ITEM` 上按确认是 no-op ，停留在 `idle` 页，不打开空列表。

!!! tip "启用 CELL 页面的条件"
    `DATA.player.getcell` 为 `true` 时菜单才会出现第三项。<br>
    模板在 `Game/Logics/init.lua` 中默认写 `true` ，改为 `false` 即可隐藏该页。

![OW-05](../img/040_overworld/ow_05_menu.png)

!!! note "菜单的上下位置"
    左栏由两个同宽的框组成：上方是状态框，下方是三个按钮所在的按钮框。玩家在画面底部三分之一以下时，整栏绕中线 `240` 镜像，状态框落到按钮框下方；按钮框以 `240` 为中心，镜像后位置不变，因此按钮顺序与光标不受影响。判定规则与对话框共用 `Overworld.ui_prefer` / `ui_threshold` 。

---

## 存档点 `Save`

碰到存档点后调用 `Overworld.SaveInteract` 即可，它会**先播对话、再打开存档页**。

!!! example "存档方法"
    - `Overworld.SaveInteract(texts, location, position, direction)` 播对话并存档。
        - `texts` 存档点要说的话。
        - `location` 存档界面上显示的地名。
        - `position` 存档坐标 `{x, y}` ，一般从 `saves` 对象的属性里取。
        - `direction` 存档朝向。
    - `Save.Show()` 直接打开存档页（不带对话）。
    - `Save.Hide()` 关闭存档页。
    - `Save.Update()` 处理输入，引擎已自动接好。
    - `Save._active` 存档页是否开着。

`SaveInteract` 还会执行三步：将血量补满、播放 `snd_heal.wav` 、写入 `DATA.room` / `room_name` / `position` / `direction` / `savedpos` 。

真正落盘是在玩家在存档页上选了 `保存` 时：

```lua
Global.SetSaveVariable("Overworld", DATA)
```

!!! warning "存档就是整份 DATA"
    存档写的是**整个 `DATA` 表**，没有白名单也没有版本号。<br>
    为 `DATA` 增加字段是安全的；但**修改字段名会使旧存档中该字段读出 `nil`** ，需在发布前确认。

![OW-06](../img/040_overworld/ow_06_save.png)

---

## 箱子 `Chest`

箱子是一个**左右两栏的交换界面**：左边是背包（最多 8 格），右边是箱子（最多 10 格），确认键把当前选中项移动到另一栏。

!!! example "箱子方法"
    - `Overworld.ChestInteract(chest)` 打开箱子页。
        - `chest` 箱子在 `CHEST` 表里的键名，**省略或传 `""` 时用 `"chest"`** 。
    - `Chest.Show(chest)` 同上，直接打开。**`chest` 必须给**——这里没有默认值，传 `nil` 会在 `#CHEST[chest]` 上直接报错。
    - `Chest.Hide()` 关闭。
    - `Chest.Update()` 处理输入，引擎已自动接好。

!!! warning "`Chest.Show()` 和 `ChestInteract()` 的参数规则不一样"
    只有 `ChestInteract` 会将空的箱子名补为 `"chest"` ；`Chest.Show` 不做该处理，必须传入正确的名字。

箱子的内容定义在 `Game/Logics/init.lua` 里，键名即为上面传入的名字：

```lua
logic.chests = {
    chest  = {"Spider"},    -- 名为 chest 的箱子里有一个 Spider
    chest1 = {},
}
```

满了就放不进去（背包 8 格 / 箱子 10 格），这是硬上限。

![OW-07](../img/040_overworld/ow_07_chest.png)

---

## 它们都会锁玩家

三个界面打开时各自取得自己的具名锁，关闭时只释放自己那一把；没有其他锁时 `Char.controlling` 才恢复为 `true` 。所以打开期间玩家不会动，也不会触发任何交互。

但**只有存档页和箱子页**在关闭时还会多调一次 `Overworld.JustOnDialog()` （见 `save.lua` / `chest.lua` 的 `Hide` ）：

| 界面 | 持有的锁 | 关闭时调 `JustOnDialog()` |
|---|---|---|
| `Stat` 菜单 | `stat` | **否** |
| `Save` 存档页 | `save` | 是 |
| `Chest` 箱子页 | `chest` | 是 |

`JustOnDialog()` 的作用是锁住**关闭那一帧**的交互，防止用于关闭界面的确认键再次触发 `onConfirm` 。

!!! tip "自定义界面的写法"
    ```lua
    Char.Lock("my_ui")
    -- ... 界面实现 ...
    Char.Unlock("my_ui")
    Overworld.JustOnDialog()
    ```

    使用具名锁而不是直接写 `Char.controlling = false` ，这样嵌套在其他锁（例如过场序列的 `sequence` 锁）里时，关闭界面不会把别的系统还占用的玩家提前放出来。 `JustOnDialog()` 为必需调用：自定义界面通常也通过确认键关闭，不调用时该确认键会误触发脚下的告示牌或传送点。

!!! example "帧锁方法"
    - `Overworld.JustOnDialog()` 锁住当前这一帧的所有交互结果（只对 `getInteractResult` / `onConfirm` 生效）。关闭任何自定义界面后都该调一次。
