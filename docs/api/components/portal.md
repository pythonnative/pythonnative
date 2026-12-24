# Portal

Draws its children above the whole screen, wherever it sits in your tree.

```python live="component-portal" height="220" alt="A dark toast reading Link copied near the bottom of the window"
import pythonnative as pn
from pythonnative.motion import FadeIn, FadeOut


@pn.component
def CopyLink() -> pn.Node:
    shown, set_shown = pn.use_state(True)
    toast = pn.style(
        position="absolute",
        left=24,
        right=24,
        bottom=24,
        padding=16,
        border_radius=12,
        background_color="#12202C",
    )
    return pn.View(
        pn.Button("Copy link", on_press=lambda: set_shown(not shown)),
        shown
        and pn.Portal(
            pn.View(
                pn.Text("Link copied", style=pn.style(color="#FFFFFF")),
                entering=FadeIn(),
                exiting=FadeOut(),
                style=toast,
            )
        ),
        style=pn.style(padding=24),
    )
```

- Children keep the state, context, and event handlers of the place where you wrote the portal. Only their views move.
- The overlay covers the window, so position children with `position="absolute"`. Empty areas let touches through.

## Reference

::: pythonnative.components.Portal
    options:
      heading_level: 3

## See also

- [`Modal`](modal.md): a dialog that blocks what's behind it
