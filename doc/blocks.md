# Blocks

A block is a part of the wall with several windows in it, which you handle as one thing. It is what workspaces are elsewhere, except that you still
see all of them on the same wall, next to each other, and arrange them however you like.

- **It is solid**: No other window gets in between its windows, and everything else makes room for it.
- **It moves as a whole**: The windows in it keep their arrangement.
- **It grows with its windows**: Whatever you open in a block belongs to it. It is gone once its last window is closed.

**You do not use blocks? Then nothing is different.** As long as there is no block, every key does exactly what it always did.

## The idea: What you see is what you move

There are no special keys for moving blocks. The same ones do the same thing, to whatever makes sense from where you are looking:

- **Nearby**, while working, it is about *windows*.
- **From afar**, in the overview or zoomed out to three or more tiles per row, it is about *blocks*.

| Keys                 | Nearby                      | From afar                                          |
|----------------------|-----------------------------|----------------------------------------------------|
| `Super+arrows`       | Focus the window next to it | Focus the block next to it                         |
| `Super+Shift+arrows` | Move the window             | Move the block, it changes places with the next one |
| `Super+Ctrl+arrows`  | Resize the window           | Merge with the block or window next to it          |

And these, from anywhere:

| Keys            |                                                                                            |
|-----------------|--------------------------------------------------------------------------------------------|
| `Super+g`       | Put the window into a new block, taking it out of the one it is in. Again: No block at all |
| `Super+Shift+g` | Dissolve the block, its windows stay where they are                                        |
| `Super+z`       | Go to the next block                                                                       |
| `Super+Tab`     | Go to the next window, also in the overview and within a block                             |
| `Super`         | Overview, and back                                                                         |

From afar, a window without a block is treated like a block of its own. Blocks are only visible from there, while working nothing distracts you.

## Try it

1. Open three windows.
2. Press `Super` for the overview, then `Super+g`. The window you are at is in a block now.
3. `Super+Ctrl+Left` (or whichever direction there is another window): It joins the block.
4. `Super+arrows` to the third window, then `Super+g`: A second block.
5. `Super+Shift+arrows`: The blocks change places.
6. `Super` to get back to work. Open another window, it is part of the block you are in.

## How do I ..

**.. add a window to a block?** From afar, focus either of them and press `Super+Ctrl+arrow` towards the other one. Nearby, move the window against the
block using `Super+Shift+arrow`. New windows join the block you are in.

**.. take a window out of a block?** Focus it (in the overview, `Super+Tab` gets you to every single window), then `Super+g`: It gets a block of its own next to it.
Press `Super+g` once more if you do not want it to be in any. Nearby, you can also move it away from the others.

**.. make one block out of two?** From afar, `Super+Ctrl+arrow` from one towards the other.

**.. give it a name or another color?** In a terminal within the block:

```sh
newm-cmd name-block "Project"
newm-cmd color-block "#ff8800"
```

## Good to know

- Blocks are not saved, they are gone after quitting newm.
- A block stays on the output it is on.
- There is no touchpad gesture for blocks yet.

## Setup

The keys above are part of the configuration written by the installer. Otherwise add to `key_bindings` in `~/.config/newm/config.py`:

```python
def key_bindings(layout):
    return [
        # ...
        ("L-g", lambda: layout.group_focused_view()),
        ("L-G", lambda: layout.dissolve_focused_block()),
        ("L-z", lambda: layout.go_to_next_block()),
        ("L-Tab", lambda: layout.move_next_view(1)),
    ]
```

The arrows need nothing new, `layout.move`, `layout.move_focused_view` and `layout.resize_focused_view` know about blocks. If you prefer separate keys:
`layout.merge_focused_block(delta_i, delta_j)`.

## Look

All of it is optional, these are the defaults:

```python
blocks = {
    'far': 3,              # This many tiles per row are "from afar"
    'colors': ["#5cc8c0ff", "#ffb454ff", "#e8a0ffff", "#8fd16aff", "#f0716aff", "#7aa8ffff"],
    'width': 3,            # Frame, 0 for none
    'radius': 16,          # .. its corners
    'fill': .75,           # Opacity of the area behind the windows in the overview, 0 for none
    'tint': .45,           # .. how colorful it is, 0 is black
    'window_scale': .82,   # Size of the windows seen from afar, leaves some space around them
    'gap': 8,              # Between blocks
    'inactive': .7,        # Opacity of the blocks you are not in
    'nearby': 0.,          # Opacity of the frame while working, e.g. .6 to always see where a block ends
    'label': "center",     # Name: "left", "center" or "right"
    'font': "Inter",
    'font_size': 17,
}
```

Just thin outlines:

```python
blocks = {'fill': 0, 'width': 1, 'radius': 4, 'window_scale': 1.}
```

Dark cards without a frame:

```python
blocks = {'fill': .9, 'tint': .12, 'width': 0, 'radius': 26, 'gap': 22}
```
