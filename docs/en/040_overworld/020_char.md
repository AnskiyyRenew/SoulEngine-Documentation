---
title: Character
icon: material/update
---

The little walking person in the Overworld. It is driven by a physics body, followed by a sprite, with the walking animation cycling through sprite frames.

Module path: `Scripts/Libraries/Overworld/char.lua`, exposed as the global `Char`.

---

## Walking Sprites

One frame group per direction, defaulting to the `Frisk` set:

```lua
Char.sprites = {
    up    = {"Overworld/Frisk/spr_f_maincharau_0.png", ...},
    down  = {"Overworld/Frisk/spr_f_maincharad_0.png", ...},
    left  = {"Overworld/Frisk/spr_f_maincharal_0.png", ...},
    right = {"Overworld/Frisk/spr_f_maincharar_0.png", ...},
}
```

!!! example "Sprite methods"
    - `Char.SetPlayerSprites(tab)` replaces the whole group. The table structure must match the above (one array per direction).
    - `Char.SetPosition(x, y, direction)` sets position and facing. Called automatically by the engine after the map loads.
    - `Char.Init()` creates the sprite and physics body. Called automatically when the map loads; generally no need to call manually. It also clears every named lock and `Char.cutscene`.
    - `Char.Destroy()` destroys the sprite and physics body.

!!! tip "Swap the protagonist without changing code"
    These paths are all resolved by `Sprites`, so they follow the **standard Game-area-first** rule. <br>
    To use your own character, drop a same-named file into `Game/Resources/Sprites/Overworld/Frisk/` and it will be used automatically, without touching a single line of code (provided the **file names and frame counts match**). <br>
    A more thorough approach is `Char.SetPlayerSprites{...}` inside the scene to switch to another set of paths.

The sprite's **anchor point is at the feet**. The collision box is derived from the sprite's actual scaled size:

- Width = sprite width × `Char.collision_width_ratio` (default `0.95`).
- Height = sprite height × `Char.collision_height_ratio` (default `1/3`).
- The bottom edge sits on the sprite's bottom edge, and the physics body sits at the box center.

The default Frisk sprite at scale 2 is `40 x 60`, which yields the `38 x 20` box it always had. The vertical offset between sprite and body is derived from the box automatically instead of being a fixed `20` pixels.

Use sprite coordinates (`Char.currentSprite.x/y` or the arguments of `Char.Teleport`) for "where the feet are", and `Char.GetBox` or `Char.collision.body` for the collision box.

---

## Properties

!!! example "Char properties"
    - `currentSprite` the current sprite object. `nil` before the player is spawned, so check for nil before writing scene logic.
    - `direction` current facing (`"up"` / `"down"` / `"left"` / `"right"`).
    - `controlling` **whether no named lock is held**. Mirrored automatically by `Char.Lock` / `Char.Unlock`; while it is `false` the player ignores input, and `Overworld.dialogNew`, interactions and the menu all refuse to start. Direct assignment still works, but its restore can overwrite or be overwritten by named locks — see Locking Control below before mixing them.
    - `cutscene` the **cutscene lock**: whether a scripted cutscene is suppressing player control. While `true`, the player cannot move, cannot trigger interactions and cannot open the menu, but `Overworld.dialogNew` still opens; the scene sets and clears it.
    - `collision_width_ratio` / `collision_height_ratio` collision box ratios against the sprite, default `0.95` and `1/3`. Set them before `Char.Init()` for them to apply to the physics body.
    - `walk_speed` walking speed in pixels per second, default `200`. Manual walking and scripted walks share it.
    - `isMoving` whether the player actually moved this frame.
    - `animationFrame` / `animationTime` walking animation frame number and timer.
    - `x` / `y` the spawn (or most recent `SetPosition`) coordinates.
    - `collision.body` / `.shape` / `.fixture` the physics trio. See `Char.GetBox` for the box definition.
    - `friskdance` whether the Frisk Dance easter egg is enabled (read from the global switch `EnableFriskDance`).
    - `frisk_dancing` whether it is currently dancing.

---

## Locking Control

### Named locks

Several systems may need to hold the player at once (for example, a dialog opened in the middle of a scripted sequence), so ownership is tracked with **named locks** rather than a single boolean:

!!! example "Lock methods"
    - `Char.Lock(reason)` acquires the lock named `reason` and returns `true`; taking the same name again returns `false` and does not stack a counter.
    - `Char.Unlock(reason)` releases a lock you own; releasing one you do not hold silently returns `false`.
    - `Char.IsLocked(reason)` without an argument returns whether any lock is held; with a name it tests that lock only.
    - `Char.GetLocks()` returns every active lock name, sorted alphabetically.
    - `Char.ClearLocks()` drops every lock.

```lua
Char.Lock("my_ui")      -- player stops, controlling becomes false
-- ... your interface ...
Char.Unlock("my_ui")    -- controlling returns to true when no other lock is held
```

`Char.controlling` always equals "no lock is held", and **whoever takes a lock releases it**, so one system releasing can no longer hand control back while another system still holds the player. Lock names used by the engine:

| Lock name | Holder |
|---|---|
| `dialog` | A dialog opened by `Overworld.dialogNew` |
| `stat` / `save` / `chest` | The menu, save page and chest page |
| `item` | Item image display (`show_sprite` in `Game/Logics/items.lua`) |
| `encounter` | `Overworld.Encounter` interlude |
| `transition` | The fade of `Overworld.ChangeScene` |
| `sequence` | A queued sequence started by `Char.Play` |

!!! warning "Direct `Char.controlling` writes only suit exclusive scenes"
    The old `Char.controlling = false` / `true` style still works, but it records no lock: if a named lock is used afterwards, recomputing `controlling` on release overwrites the manual value. Use `Char.Lock` / `Char.Unlock` in new code.

### Cutscene lock

`Char.cutscene` is a separate switch from the named locks, for "block control during a cutscene but still allow dialogs":

| State | Blocks movement | Blocks interactions and menu | Blocks `dialogNew` | Blocks `ChangeScene` |
|---|---|---|---|---|
| Any named lock (`Char.controlling == false`) | Yes | Yes | Yes | Yes, except when only `sequence` is held |
| `Char.cutscene == true` | Yes | Yes | No | No |

```lua
Char.cutscene = true       -- cutscene starts: no movement, interactions or menu
-- ... camera and animation ...
Overworld.dialogNew({"* A line during the cutscene."})  -- still opens
Char.cutscene = false      -- cutscene ends: restore control
```

While `Char.cutscene` is `true`, `getInteractResult`, `onConfirm` and `RegisterInteract` callbacks are suppressed; to detect contact inside a cutscene, pass `false` as the fourth argument of `getTouchResult`.

When `Char.controlling` is `false`, `Overworld.ChangeScene` inspects the locks: it allows the call when **only the `sequence` lock is held** (i.e. called from a sequence step), and every other lock makes it print a warning and return `false`. `Overworld.dialogNew` also opens while only the `sequence` lock is held, so a dialog can be started inside `Char.Do`.

!!! warning "Consequences of an unreleased lock or `cutscene`"
    With a lock never released, or `Char.cutscene` left `true`, the player can never move again, with no error message. `Char.Init()` clears every named lock and resets `Char.cutscene` to `false` on each map load.

---

## Collision Box and Contact Queries

### Reading the box

`Char.GetBox(x, y)` returns the axis-aligned collision box `l, t, r, b` in sprite space for the current sprite scale; omitted coordinates use the current sprite position.

```lua
local l, t, r, b = Char.GetBox(Char.currentSprite.x, Char.currentSprite.y)
```

`Char.Init()` builds the physics fixture from the same definition, so `Char.GetBox`, physics collisions and `Char.Teleport` always describe the same box. After changing `collision_width_ratio` / `collision_height_ratio`, call `Char.Init()` again (setting them before `ow.Init` is usually enough).

### Contact queries

`Char.IsTouching` and `Char.GetTouching` read the physics world's `beginContact` / `endContact` records, so rectangles, polygons, ellipses and rotated walls all match the way the body really collides, without the leaks a hand-written AABB check can have.

!!! example "Contact methods"
    - `Char.IsTouching(target, id)` whether the player is touching an object. `target` is a runtime object table (such as the result of `Overworld.FindObject("wall", 3)`) or a type name string (optionally filtered by `id`); with a type name and no `id` every object of that type matches.
    - `Char.GetTouching(type_name)` returns an array of every runtime object currently touched; omit `type_name` for all types. Each object appears once.

```lua
local door = Overworld.FindObject("warp", 3)
if Char.IsTouching(door) then
    Overworld.ChangeScene("Overworld.scene_sans_3")
end

if Char.IsTouching("wall", 12) then
    -- pressed against the wall with id 12
end

for _, obj in ipairs(Char.GetTouching("trigger")) do
    -- every trigger currently touched
end
```

---

## Facing and Teleporting

!!! example "Facing and position methods"
    - `Char.ApplyFace(dir)` turns immediately (`"up"` / `"down"` / `"left"` / `"right"`) and resets the walk animation to frame 1. An invalid string prints a warning and returns `false`.
    - `Char.Teleport(x, y)` moves the player so the sprite center lands on `(x, y)`, moves the physics body to the box center and zeroes its velocity. Cutscenes and save restoration use it.
    - `Char.SetPosition(x, y, direction)` only records the spawn point and facing for the next `Char.Init()`; it does not move the current player.

`Char.Face(dir)` is the facing step in a sequence below; use `Char.ApplyFace(dir)` when the turn must happen **right now**.

---

## Scripted Walks and Sequences

Opening doors, walking to a spot and other scripted moves can be queued with `Char.Sequence` instead of re-implementing a walkTo / lookAt / delay queue in every scene.

!!! example "Step constructors"
    - `Char.WalkTo(x, y, opts)` walks to sprite-space `(x, y)`. Every `opts` field is optional:
        - `dir` facing held for the whole walk; omitted, the facing follows the movement direction.
        - `speed` walk speed in pixels per second, default `Char.walk_speed`.
        - `first_dir` when `"horizontal"` or `"vertical"`, splits the walk into two axis-aligned legs and moves along that axis first, for L-shaped routes; omitted, the walk goes straight to the target. `"x"` / `"y"` are accepted as short forms.
        - `stopOnWall` default `true`: the walk drives the real physics body and stops the step when a wall blocks it; pass `false` to teleport through walls using coordinates only.
    - `Char.Face(dir)` turns and resets the walk frame to 1 without moving.
    - `Char.Delay(seconds, opts)` waits `seconds`; with `opts.hide = true` the player sprite is hidden meanwhile and restored on finish.
    - `Char.Do(fn)` runs a callback; it receives the owning sequence.
    - `Char.WaitUntil(predicate)` calls `predicate()` every frame and continues once it returns `true`. Useful to wait for a dialog (`not dialog:IsOpen()`) or external state.

!!! example "Sequence methods and behaviour"
    - `Char.Sequence(steps)` creates a sequence object from a step array; steps are copied, so one list can be reused.
    - `Char.Play(input)` starts a sequence object or step array; if one is already running it waits in a FIFO queue. It holds the `sequence` lock until the last queued sequence finishes.
    - `seq:OnDone(fn)` fires once on normal completion with the sequence as argument; calling it on a finished sequence invokes `fn` immediately.
    - `seq:Pause()` / `seq:Resume()` pauses or resumes; pausing freezes the current velocity at once.
    - `seq:Cancel()` cancels the sequence without firing `OnDone`.
    - `seq:IsDone()` whether it has finished.
    - `Char.ClearSequences()` stops every running and queued sequence and releases the `sequence` lock, without firing `OnDone`.

`Map.Update` advances sequences after the physics step and before `Char.Update` writes velocity, so:

- `Char.Update` ignores keyboard input while a sequence runs, and the `sequence` lock keeps manual input from competing with the script for velocity.
- Walls are handled by Box2D. When almost no displacement remains along the intended direction for two consecutive frames, the step is considered blocked: the current `WalkTo` ends, `seq.blocked` becomes `true`, and the queue continues with the next step. With the default `stopOnWall = true` the walk stops in front of the wall by itself.
- A zero-distance `WalkTo` is skipped without changing the facing.
- On reaching the end of each leg the player snaps exactly to the target coordinate and the facing resets to frame 1, matching a manual walk.
- `Overworld.ChangeScene` and `Overworld.Encounter` clear the active sequences.

```lua
local dialog = ow.dialogNew({"* 我去看看门。"})
dialog:PauseTypewriter()                -- freeze the typewriter during the walk

Char.Play({
    Char.Face("right"),
    Char.WalkTo(520, 140),              -- walk down the corridor to the door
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

The original game's easter egg of "press up+down against a wall". The switch is on the global variable `EnableFriskDance`, which the engine reads into `Char.friskdance` at startup.

- **Start**: facing up, pressed against a wall, holding up+down at the same time.
- **Maintain**: keep holding up+down, and the **vertical position doesn't move** (i.e. still against the wall), and it keeps dancing — **sliding left/right doesn't count as interruption**.
- **Interrupt**: the moment the vertical position moves (walking away from the wall, getting pushed through, falling down…), or releasing up/down, it stops immediately and turns back to facing up.

While dancing, the character toggles between the `up` / `down` sprite groups, while still being able to walk left/right.

To turn it off, write in the scene:

```lua
Char.friskdance = false
```

---

## How Movement Is Implemented

`Char.Update` does four things each frame:

1. Read the four arrow keys and compute velocity at `Char.walk_speed` (default `200` pixels per second), or use the velocity supplied by an active sequence. The input read is skipped and the velocity stays `0` while `Char.controlling` is `false` or `Char.cutscene` is `true`.
2. Remember the **first direction pressed**; it won't be stolen by another direction until released — so to turn around you must release first.
3. Write the velocity into the physics body and let Box2D handle wall collisions.
4. Let the sprite follow the physics body (using the box offset) and switch walking frames by velocity.

!!! tip "Why you must keep holding up"
    The engine determines "pressed against a wall" by: the physics body had **no vertical displacement** this frame. So pushing diagonally doesn't work — you must face the wall head-on first; likewise, the moment the vertical position slides during the dance, the check fails and the easter egg stops. <br>
    The check has a `0.5`-pixel tolerance, so the tiny jitter when against a wall won't falsely break it.

---

## Teleporting the Player

Without switching scenes, just move the player:

```lua
Char.Teleport(x, y)                 -- sprite center to (x, y), body follows
Char.SetPosition(x, y, "down")      -- also record it as the next spawn point
```

To switch scenes, use `Overworld.ChangeScene`. See [Interaction and Dialogue](./030_interact.md).
