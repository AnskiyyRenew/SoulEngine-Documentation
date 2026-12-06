---
title: Asset Preloading
icon: material/update
---

Decode an entire directory of assets into the cache in advance, so that the first use of `Sprites.CreateSprite` and `Audio.PlaySound` / `PlayMusic` afterwards **no longer stutters**.

Once the resources under `Game/Resources/` grow, entering a scene often "hitches" for a moment — because each image and each piece of audio is decoded only the first time it is referenced. `SE.Preload` lets you decode them all at the right moment (e.g. during a scene transition, or in a loading screen), so subsequent calls hit the cache directly.

Preloading only walks the **Game area** (`Game/Resources/`), and won't touch the main `Resources/`. The main resource directory often has thousands of files; running through it all could freeze for tens of seconds, so the engine deliberately leaves it alone.

---

## SE.Preload

```lua
SE.Preload("Sprites/Test")          -- All images under Game/Resources/Sprites/Test/
SE.Preload("Music", "Sounds/ui")    -- Preload multiple directories at once
SE.Preload("Sprites/")              -- Trailing slash optional
```

The parameter is a variable number of path strings; each path is normalized to a Game-area directory and then traversed **recursively** (including all subfolders).

| Path syntax | Directory actually traversed |
|---|---|
| `"Music"` | The whole `Game/Resources/Music/` tree |
| `"Sprites/Test"` | The whole `Game/Resources/Sprites/Test/` tree |
| `"Sounds/ui/voice"` | The whole `Game/Resources/Sounds/ui/voice/` tree (multi-level sub-paths also work) |
| `"Game/Resources/Music"` | Equivalent to `"Music"` |

The return value is **the number of files actually handed to a loader**. A directory passed twice counts once; files whose extension is not in the dispatch table, and font files (no preload hook yet), are not counted.

### Type names in the path

The first segment of the path must be a resource type the engine knows:

| Type name | Loaded into | Corresponding basics page |
|---|---|---|
| `Sprites` | Sprite cache (`sprites.cache`) | [Sprites](../020_basic/020_sprites.md) |
| `Sounds` | Sound cache (`Audio.cache`, static) | [Audio](../020_basic/050_audio.md) |
| `Music` | Music cache (`Audio.cache`, stream) | [Audio](../020_basic/050_audio.md) |
| `Fonts` | Skipped: fonts have no cache and no preload hook | Fonts |

A non-matching type name prints a WARNING and skips that path, without crashing.

### Extension dispatch

The loader is chosen by file extension, and when it disagrees with the folder type, **the extension wins** (a `.wav` placed under `Sprites/` is still treated as audio):

- Images: `png` / `jpg` / `jpeg` / `bmp` / `tga` / `hdr` / `dds`
- Audio: `wav` / `ogg` / `mp3` / `flac` / `aiff` / `it` / `xm` / `mod` / `s3m`
- Fonts: `ttf` / `ttc` / `otf` / `fnt`

Other suffixes (`README.md`, `.txt`, etc.) are silently skipped.

---

## SE.PreloadAll

```lua
SE.PreloadAll()
```

Run through the entire `Game/Resources/` once. Returns the number of files loaded.

!!! warning "Use PreloadAll with care"
    This traverses all resources in the Game area; if your Game area also has hundreds of files, calling it once before entering the game still causes noticeable stutter. The recommended approach is to `SE.Preload` just those sub-directories per scene, on demand.

---

## Progressive loading (loading bar)

`SE.Preload` blocks until every queued file is decoded, so a bar drawn by that same call only ever shows 0 % or 100 %. `SE.Preload.Begin` splits the work: the directories are walked and the work list is built when it is called (nothing is decoded yet), and each `SE.Preload.Step` decodes one time-limited slice.

```lua
local preloader = SE.Preload.Begin("Sprites/Intro", "Music/Intro")
local finished = false

function LoadingScene:update()
    finished = SE.Preload.Step(preloader, 8)   -- at most 8 ms this frame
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

`Step` returns `true` once every queued file has been attempted, so the loop needs no separate counter.

| Call | Returns | Notes |
|---|---|---|
| `SE.Preload.Begin(...)` | job | Same path syntax as `SE.Preload`. Builds the list, decodes nothing. |
| `SE.Preload.BeginAll()` | job | Same, over the whole `Game/Resources/` tree. |
| `SE.Preload.Step(job, ms)` | `done` | `ms` is a time budget; `nil` or `0` finishes the job in that one call. |
| `SE.Preload.GetProgress(job)` | `0 .. 1` | Attempted files divided by queued files; an empty job reports `1`. |
| `SE.Preload.IsDone(job)` | `boolean` | Also `true` after `Cancel`. |
| `SE.Preload.Finish(job)` | `integer` | Blocking form of the same job; returns the number of queued files. |
| `SE.Preload.Cancel(job)` | — | Drops the remaining files; those already decoded stay cached. |

A job is a plain table and stays readable while it runs: `job.total` (queued files), `job.index` (files attempted), `job.loaded` (loaders that reported success). `SE.Preload(...)` and `SE.PreloadAll()` remain the blocking form and still return the file count, so existing calls need no change.

The budget is checked between files, not inside one decode, so a single large image still takes the time it needs in that frame; pick a budget the target machine's slowest asset fits in.

---

## When to call

Preloading itself is a traversal plus decode. For a single blocking pass, place it at **moments with no rendering pressure**:

- A loading screen (if you have a custom loading scene).
- Inside a scene's init callback, **before creating the first batch of sprites / playing the first batch of audio**.
- A transition frame before switching scenes.

When the loading screen itself has to keep drawing, use `SE.Preload.Begin` and `SE.Preload.Step` above to spread the decode over several frames.

Don't call it every frame, and don't stuff it into `update` — the whole point of preloading is "once ahead of time"; repeated calls only refresh the timestamp and won't redo the decode, but they still traverse the directory for nothing. A stepped job is the exception: it is expected to be advanced once per frame until `Step` reports done.

---

## Relationship with CreateSprite / PlaySound

After preloading, the caller is **completely unaware**:

- `Sprites.CreateSprite("foo.png")` still looks up `sprites.cache` by path as usual — hits it and uses it directly, otherwise decodes; preloading just makes the "hit" happen earlier.
- `Audio.PlaySound("foo.wav")` / `PlayMusic` **clones** a template Source from `Audio.cache` to use; the clone shares the underlying decoded buffer (sound) or file handle (music), so it doesn't re-decode on every play.

In other words: **after calling `SE.Preload`, write your game logic's `CreateSprite` / `PlaySound` exactly as before** — cache reuse is automatic.

---

## Design notes

- **Game area only**: The main `Resources/` is deliberately left alone. Put the resources you want to preload under `Game/Resources/Sprites/<subdir>/` and the like, then use `SE.Preload("Sprites/<subdir>")` to precisely warm them up.
- **Idempotent**: Re-preloading the same path won't re-decode, only refreshes the cache timestamp. So repeatedly entering/leaving a scene is safe.
- **Doesn't create instances**: `Sprites.PreloadFile` only stuffs the image and ImageData into the cache, it doesn't actually draw to the screen. Whether to display it, and where, is still decided by your later `CreateSprite`.
- **LRU still applies**: Images loaded by preloading are still subject to LRU reclamation via `OPT_LRU_SPRITES`; those not referenced by any sprite for a long time get cleared — following the same lifecycle as normally loaded images.
