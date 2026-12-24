# BottomSheet

A sheet that rises from the bottom, follows the finger, and settles at the heights you choose.

```python live="component-bottom-sheet" height="420" alt="A sheet over the lower half of the window, with a grab handle and three options"
from functools import partial

import pythonnative as pn


@pn.component
def SortSheet() -> pn.Node:
    choice, set_choice = pn.use_state("Newest")
    sheet = pn.use_ref()
    theme = pn.use_theme()
    options: list[pn.Node] = [
        pn.Pressable(
            pn.Text(name, style=pn.style(font_size=17, bold=name == choice)),
            on_press=partial(set_choice, name),
            key=name,
            style=pn.style(padding=16),
        )
        for name in ("Newest", "Oldest", "Alphabetical")
    ]
    return pn.View(
        pn.Button(f"Sort by: {choice}", on_press=lambda: sheet.current.snap_to(0)),
        pn.BottomSheet(
            options,
            snap_points=(220, "80%"),
            ref=sheet,
            style=pn.style(background_color=theme.colors.surface),
        ),
        style=pn.style(flex=1, padding=24),
    )
```

- `snap_points` are heights in points or percentages of the window, and `index` counts them from the lowest. `-1` means closed.
- Control it from code through a `ref`; see [`BottomSheetHandle`][pythonnative.BottomSheetHandle].

## Reference

::: pythonnative.components.bottom_sheet.BottomSheet
    options:
      heading_level: 3

::: pythonnative.components.bottom_sheet.BottomSheetHandle
    options:
      heading_level: 3

::: pythonnative.components.bottom_sheet.SnapPoint
    options:
      heading_level: 3

## See also

- [`Modal`](modal.md): a dialog that doesn't move
- [Motion](../../guides/motion.md): the tools it's built with
