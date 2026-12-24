# Pressable

Makes any content respond to taps and long presses, with feedback while a finger is down.

```python live="component-pressable" height="130" alt="A rounded blue button with a heart icon and the label Like"
import pythonnative as pn


@pn.component
def LikeButton() -> pn.Node:
    liked, set_liked = pn.use_state(False)

    def look(state: pn.PressState) -> pn.Style:
        return pn.style(
            flex_direction="row",
            align_items="center",
            gap=10,
            padding=16,
            border_radius=14,
            background_color="#04587F" if state.pressed else "#0287C3",
        )

    return pn.View(
        pn.Pressable(
            pn.Icon("heart", color="#FFFFFF", fill="#FFFFFF" if liked else None),
            pn.Text(
                "Liked" if liked else "Like",
                style=pn.style(color="#FFFFFF", font_size=17),
            ),
            on_press=lambda: set_liked(not liked),
            style=look,
        ),
        style=pn.style(padding=24, align_items="flex_start"),
    )
```

- `style` and the child can each be a function of the [`PressState`][pythonnative.PressState].
- Without a style function, the content fades to `pressed_opacity` while it's pressed.
- Small targets are hard to hit. Add `hit_slop` to extend the touch area past the view's edges.

## Reference

::: pythonnative.components.Pressable
    options:
      heading_level: 3

::: pythonnative.components.PressState
    options:
      heading_level: 3

::: pythonnative.components.Ripple
    options:
      heading_level: 3

## See also

- [Gestures](../../guides/gestures.md): drags, pinches, and combinations of them
- [Accessibility](../../guides/platform-accessibility.md): label a control that has no text
