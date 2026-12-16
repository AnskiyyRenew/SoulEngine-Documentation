---
title: Object Inspector
icon: material/update
---

`Debugger` is an **in-game object inspector** built on the engine's [GUI library](../020_basic/160_gui.md): it lists every selectable sprite, lets you click and drag them on screen, edits their transform values in real time, and exports the result as code. It replaces the first-generation debugger, which drew everything by hand and edited values through the keyboard.

Library path: `Scripts/Libraries/Engine/Debugger.lua`

!!! warning "Development build only"
    This is a development tool, loaded only when `_RELEASED` is `false` (see `conf.lua`, imported by `main.lua`). It is not loaded in packaged release builds, so there's no leftover to worry about.

---

## Hotkeys

| Key | Action |
| --- | --- |
| `F3` / `Ctrl` + `D` | Open / close the inspector |
| `F9` | Hide / show the two panels, leaving only the selection outline |
| `R` | Rescan the object list (also happens automatically) |
| `Esc` | Close, or leave the field being edited |

While the inspector is open it is **modal for input**: mouse clicks, wheel and keys are consumed by the panels, and the engine's keyboard polling is suspended (`Keyboard.AllowPlayerInput(false)`), so typing a number never moves the player. Input is restored when you close it.

---

## Layout

The overlay is drawn **after** the scene, in canvas space, so the panels always stay above the game — battle boxes and full-screen effects included.

| Area | Contents |
| --- | --- |
| Left panel | `OBJECTS` list of every selectable sprite, topmost first |
| Right panel | `INSPECTOR`: object name and folder, the six editable fields, the action buttons, the colour swatches |
| Canvas | Selection outline, sprite name tag, four-point handles |

Sprites that are invisible, on an inactive layer, or flagged `debugger_ignored` are left out of the list and cannot be picked.

---

## Object list

The list is sorted the same way the renderer draws: highest layer first, then newest first, so the row at the top is the sprite in front. Each row shows the sprite id and file name.

- **Click a row** to select that sprite; the list scrolls to it when you pick on the canvas instead.
- **Wheel over the list** to scroll; a thin bar on the right shows the position.
- The header shows the total count; when more than 200 sprites match, the rest are reported as `N hidden`.

---

## Picking and dragging

- **Left-click** a sprite on the canvas to select it. The topmost sprite under the cursor wins, using the axis-aligned box of its pivot and scale (rotation is ignored).
- **Hold and drag** to move it. A small threshold keeps a plain click from shifting anything, and the property fields follow the drag live.
- **Click empty space** to clear the selection.

---

## Property fields

`X`, `Y`, `SX`, `SY`, `ROT`, `ALPHA` are real text inputs, not key polling:

- Click a field, type a value (decimals and the minus sign included), press `Enter` to apply or `Esc` to discard.
- `Backspace` deletes, and holding it repeats.
- Values are refreshed from the sprite every frame, so animations and gameplay code show up immediately.
- `ALPHA` is clamped to `0`–`1`.

!!! note "Four-point mode ignores these"
    While `_four_point.enabled` is on, the sprite is drawn from its four corners and `x` / `y` / `scale` / `rotation` no longer apply. The fields keep showing the values, but moving the sprite means dragging a corner.

---

## Actions

| Button | Action |
| --- | --- |
| `Flip X` / `Flip Y` | Negate the scale on that axis |
| `Rot -90` / `Rot +90` | Rotate by ±90 degrees |
| `4-Point` | Toggle four-point deformation; the corners are initialised from the current rect the first time |
| `Reset 4P` | Put the four corners back on the sprite's rectangle |
| `Clone` | Create a copy with the same path, layer, transform, colour and corners |
| `Export` | Write the sprite as code to `Debug/exported_object.lua` |
| `Delete` | Destroy the sprite |
| `Pause` / `Resume` | Freeze the running scene (`scene.pausing`) while you tune it |

The result of the last action appears for a few seconds in the status line at the bottom.

---

## Colour swatches

Below the actions, 24 swatches tint the selected sprite by writing `sprite.color`. The swatch matching the current colour is outlined in yellow. Sprites without a `color` field hide this block.

---

## Four-point deformation

Each handle has its own colour:

| Handle | Position | Colour |
| --- | --- | --- |
| `TL` | Top-left | Red |
| `TR` | Top-right | Green |
| `BL` | Bottom-left | Blue |
| `BR` | Bottom-right | Yellow |

- Drag a handle to move that corner; handles win over the sprite body when both are under the cursor.
- When four-point mode is on, dragging the body moves all four corners together.

---

## Exporting objects

`Export` writes the current state as runnable code to `Debug/exported_object.lua`, and prints it to the console. The generated form is roughly:

```lua
-- Exported by Debugger
local spr = Sprites.CreateSprite("poseur.png", 0)
spr:MoveTo(320, 240)
spr:Scale(1, 1)
spr.rotation = 0
spr.alpha = 1
spr.color = {1, 1, 1}
spr.visible = true
spr:SetFourPointMode(true)
spr:SetFourPoint(
    260, 200,  -- top-left
    380, 200,  -- top-right
    260, 280,  -- bottom-left
    380, 280   -- bottom-right
)
```

If the directory is missing or read-only, the status line reports the failure instead of failing silently.

---

## Making a sprite ignored

Some sprites are not meant to be selected or dragged — a full-screen overlay, or a decorative background layer. Give them a flag:

```lua
spr.debugger_ignored = true
```

Once set, this sprite is **completely skipped** — it cannot be listed, picked, dragged, inspected or exported.
