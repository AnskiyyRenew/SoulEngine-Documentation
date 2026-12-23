---
title: Interaction and Dialogue
icon: material/update
---

What happens after the player touches something is entirely decided by **your scene script**. The engine only tells you "you touched it, and who you touched".

---

## How Interactions Arise

The physics world's collision callback records the contacted objects into `World.interactions`:

!!! example "interactions fields"
    - `can_interact` whether you are currently touching some interactive object.
    - `current_object` the type touched (`"warp"` / `"chest"` / `"sign"` / `"save"` / `"trigger"`).
    - `current_id` the `id` of the touched object.
    - `current_obj` the runtime object actually touched, whose `properties` you can read.
    - `touching` the list of **all objects currently being touched** (possibly more than one).

!!! tip "No need to face it"
    The check only looks at collision, **and does not require the player to face that direction**. The original game's "must walk in front of the sign" restriction is not implemented here — touching it counts.

---

## Reading Interactions

!!! example "Reading methods"
    - `Overworld.getInteractResult(obj_type, id, extra_key)` whether you are currently touching something matching the condition.
        - `obj_type` the type name, e.g. `"warp"`.
        - `id` if omitted, returns `true` as long as the type matches.
        - `extra_key` if omitted (or passed a number), matches by `id`; if passed a **string**, matches by that named **custom property** (e.g. `"rr"`).
        - When matching by property, **the value of that property is returned** (not `true`) — if `rr` is `3`, it returns `3`, directly usable as a number.
    - `Overworld.getTouchResult(obj_type, id, extra_key, respect_lock)` same as above, but checks **every** object in `touching` rather than only the last one touched. Pass `true` as the fourth argument to apply the same dialog/controlling/cutscene gate as `getInteractResult`.
    - `Overworld.FindObject(obj_type, id, extra_key)` doesn't require being touched — searches the whole map directly and returns the runtime object table.
        - `obj_type` is normally written in **singular** (`"warp"` / `"mark"` / `"chest"`), internally concatenated into `objects["warps"]` for lookup. The plural key (`"warps"`) is also accepted.
    - To only test "am I touching this object right now" without going through the interaction flow, use `Char.IsTouching(obj)` / `Char.GetTouching(type)`; see [Character](./020_char.md).

!!! warning "`getTouchResult` skips the lock by default"
    `getInteractResult` and `onConfirm` return `false` in these cases: the frame right after a dialog ends, when `Char.controlling` is `false`, and when `Char.cutscene` is `true`. <br>
    **`getTouchResult` skips all of them unless you pass `true` as its fourth argument.** With the default, it only reads the `touching` list, so:

    - It still returns `true` when the player is locked (in dialog / in menu / in a cutscene);
    - When using it for triggers, it's easy to get "the confirm key that closed the dialog re-opens it". Pass `true` or add your own deduplication via `FLAG`.

!!! tip "The 4th parameter of old scripts is ignored"
    `getInteractResult`'s old signature had a 4th parameter (back then a "must face" switch). <br>
    It is now **accepted but ignored**, just so old scene scripts still run. The facing check itself is gone (see above) — don't write it in new code.

!!! warning "Use getTouchResult when overlapping"
    `getInteractResult` only looks at "the last one touched". When two trigger regions overlap, the one touched first gets overridden by the one touched later. <br>
    In cases where hitting any one counts (e.g. "entered a certain room"), always use `getTouchResult`.

```lua
-- touched a warp with id 1
if (Overworld.getInteractResult("warp", 1)) then ... end

-- touched a trigger whose custom property rr equals 1
if (Overworld.getInteractResult("trigger", 1, "rr")) then ... end

-- touching any sign at all
if (Overworld.getInteractResult("sign")) then ... end
```

---

## One-key Confirm

`onConfirm` merges "touching + pressed confirm" into one call — the most common pattern:

!!! example "Confirm methods"
    - `Overworld.onConfirm(type_name, id, sub_key, func)` executes `func` when the condition is met and the confirm key is pressed.
        - `sub_key` optional; if passed, additionally matches by that custom property.
        - When `sub_key` is omitted, the third parameter is directly the callback function.

```lua
Overworld.onConfirm("sign", 1, function ()
    Overworld.dialogNew({"* 这是一块告示牌。"})
end)

Overworld.onConfirm("trigger", 1, "rr", function ()
    Overworld.ChangeScene("Overworld.scene_ruins", 2, "down")
end)
```

---

## Registered Interactions

`Overworld.RegisterInteract(type_name, id, sub_key, callback, mode)` registers an interaction once and lets `Overworld.Update` check it every frame. It keeps the same matching rules as `onConfirm`.

| Mode | Trigger |
|---|---|
| `"confirm"` (default) | Touching the object plus the confirm key |
| `"touch"` | Touching the object, no key |
| `"once"` | First touch only |
| `"confirm_once"` | One confirm only |

```lua
Overworld.RegisterInteract("sign", 1, function ()
    Overworld.dialogNew({"* A sign."})
end)

Overworld.RegisterInteract("warp", 2, function ()
    Overworld.ChangeScene("Overworld.scene_ruins", 1, "down")
end, "touch")
```

`RegisterInteract` returns the registration table; `Overworld.UnregisterInteract(entry)` removes it and `Overworld.ClearInteracts()` drops them all. `Overworld.Init` clears the list, so register after loading the map. Registered callbacks run inside `Overworld.Update` after the map/UI updates, and all modes respect the dialog / `Char.controlling` lock and the `Char.cutscene` lock.

---

## Dialogue

!!! example "Dialogue methods"
    - `Overworld.dialogNew(texts, position)` pops up a dialog box and returns the `dialog` object.
        - `texts` an array of text.
        - `position` `"down"` (bottom of screen) or `"up"` (top). Omitted, the value comes from `Overworld.ui_prefer`.
    - `Overworld.ui_prefer` the value used when `position` is not passed.
        - `"auto"` (default) derives the side from the player's position on screen: above `ui_threshold` it opens upwards, otherwise downwards.
        - `"down"` / `"up"` pins one side, no more auto-detection.
    - `Overworld.ui_threshold` the auto-detection line in canvas Y, default `320` (two thirds of 480).
    - `Overworld.ResolveUIPosition()` returns the value used this frame, `"up"` or `"down"`.
    - `Overworld.FlipY(y)` mirrors a canvas Y across the midline `240`, i.e. `480 - y`.

Both sides share one box and one set of text offsets: only the box moves, the text keeps its offset from the box and is therefore never mirrored.

The returned `dialog` has the fields `block` (the white-bordered black-filled box) and `text` (the typewriter object), plus these methods:

!!! example "Dialog methods"
    - `dialog:PauseTypewriter()` pauses the typewriter: the current line stays visible while typing, skipping and confirm-advancing freeze; a confirm pressed while paused on a fully typed line is remembered and advances that line after resuming.
    - `dialog:ResumeTypewriter()` resumes the typewriter.
    - `dialog:OnComplete(fn)` stacks a completion callback (receives the `dialog` itself), fired once in registration order when the dialog finishes normally or is closed with `Close()`; returns the `dialog`. Registering on an already closed dialog invokes `fn` immediately.
    - `dialog:Close()` closes the dialog immediately, running cleanup and completion callbacks.
    - `dialog:IsOpen()` whether the dialog is still open.
    - `dialog.text` is still the underlying `Typers.EText`, so `Pause()` / `Resume()` / `OnComplete(fn)` are available on it directly.

When the dialog finishes the engine destroys the box and releases only the `dialog` lock it owns:

```lua
local dialog = Overworld.dialogNew({"* You pick up a rock."})
dialog:OnComplete(function ()
    -- follow-up logic; the box is gone and the dialog lock is released here
end)

-- freeze the typewriter while a sequence plays
dialog:PauseTypewriter()
Char.Play({
    Char.WalkTo(520, 140),
    Char.Do(function () Audio.PlaySound("snd_knock.wav") end),
}):OnDone(function ()
    dialog:ResumeTypewriter()
end)
```

The old single-slot `dialog.text._onComplete` field is still compatible, but overriding it requires calling the original callback yourself; new code should use `dialog:OnComplete`. For the typer-level pause and completion callbacks on `Typers.EText`, see [Typers](../020_basic/030_typers.md).

!!! note "Calling `dialogNew` inside a cutscene"
    `Overworld.dialogNew` does not check `Char.cutscene`, so it can be called while `Char.cutscene` is `true`.<br>
    It also opens while only the `sequence` lock is held (for example inside a `Char.Do` callback), but returns `nil` when a `dialog` or `transition` lock is already held. Finishing a dialog releases only its own `dialog` lock: the player stays locked while other locks remain.

![OW-04](../img/040_overworld/ow_04_dialog.png)

---

## Switching Scenes

!!! example "Scene-switching methods"
    - `Overworld.ChangeScene(scene, mark, direction, opts)` fades out and switches to another scene; returns `true` on success and `false` with a warning when a lock blocks it.
        - `scene` the target scene name, e.g. `"Overworld.scene_ruins"`.
        - `mark` which spawn point of the target map to land on, default `1`.
        - `direction` facing after landing. When given it wins; when omitted the target mark's Tiled `direction` is used, and `"down"` only if neither exists.
        - `opts` optional table; passing a table as the third argument also treats it as `opts`. `opts.carry` is a one-shot handoff table, see below.

The call first checks the player state: it proceeds with no locks, and also with only the `sequence` lock held (i.e. called from a sequence step); any other lock rejects it. It then takes the `transition` lock, clears the active sequence, begins fading out, and only actually switches the scene once the black overlay is fully dark. At the same time it writes `DATA.room` / `marker` / `direction` into the save.

!!! tip "Passing data across maps: persistent state in DATA, one-shot handoff in carry"
    State that should persist with the save belongs in `DATA` or `FLAG`; a value used once by the next scene goes through `carry`:

    ```lua
    Overworld.ChangeScene("Overworld.scene_hall", 1, "up", {
        carry = { note = true },
    })

    -- target scene
    local note = Overworld.TakeCarry("note")  -- reads true and removes the key
    ```

    `carry` is never written to the save: each key is consumed by one read, the next `ChangeScene` replaces the whole table, and an `Overworld.Clear()` that does not come from a scene switch drops it.

---

## A Complete Scene Script

Putting the parts above together:

```lua
local scene = {}
local ow = ImportFile("Overworld")

ow.Init("Maps/main_scene/sol.lua")
ow.SetMusic("Start.ogg")

function scene.update(dt)
    ow.Update(dt)

    -- sign
    ow.onConfirm("sign", 1, function ()
        ow.dialogNew({"* 欢迎来到遗迹。", "* 请小心脚下。"})
    end)

    -- save point
    ow.onConfirm("save", 1, function ()
        local save = ow.FindObject("save", 1)
        ow.SaveInteract({"* 你感到了希望。"}, "遗迹 - 入口", save.position, "down")
    end)

    -- chest
    ow.onConfirm("chest", 1, function ()
        ow.ChestInteract("chest")
    end)

    -- warp
    ow.onConfirm("warp", 1, function ()
        ow.ChangeScene("Overworld.scene_ruins", 2, "down")
    end)

    -- custom trigger region: say one line when entered (only once)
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

## Common Pitfalls

!!! warning "On the frame right after a dialog ends, `getInteractResult` always returns false"
    The engine has a **single-frame lock**: on the frame the text finishes, all `getInteractResult` calls return `false` (`getTouchResult` is unaffected unless its fourth argument is `true`). <br>
    This prevents the infinite loop of "the confirm key that closed the dialog immediately re-opens it". <br>
    If you want to trigger two things in a row on that frame, the second will be swallowed — move it to the next frame, or write your own state machine.

!!! warning "When `Char.controlling` is false or `Char.cutscene` is true, `getInteractResult` returns false"
    `getInteractResult` and `onConfirm` return `false` while the player is locked (modal lock or cutscene lock). <br>
    If you locked the player yourself but forgot to restore it, those interactions will **silently fail**. <br>
    `getTouchResult` and `FindObject` ignore these fields by default; pass `true` as `getTouchResult`'s fourth argument to opt into the same gate.

!!! tip "Make the dialog box follow the camera"
    When making your own UI, use `GetRelativePos(x, y)` to convert coordinates; don't write screen coordinates directly — the camera moves.
