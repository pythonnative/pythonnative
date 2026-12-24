# Slider

A handle the user drags along a track to pick a number.

```python live="component-slider" height="130" alt="A slider at 40 with its value above it"
import pythonnative as pn


@pn.component
def Volume() -> pn.Node:
    volume, set_volume = pn.use_state(40.0)
    return pn.Column(
        pn.Text(f"Volume {volume:.0f}", style=pn.style(font_size=17)),
        pn.Slider(
            value=volume,
            min_value=0,
            max_value=100,
            step=1,
            minimum_track_color="#0287C3",
            on_change=set_volume,
            accessibility_label="Volume",
        ),
        style=pn.style(padding=24, gap=12),
    )
```

`on_change` fires throughout the drag. To save or send the value once, use `on_sliding_complete`.

## Reference

::: pythonnative.components.Slider
    options:
      heading_level: 3

## See also

- [Gestures](../../guides/gestures.md): build your own control
