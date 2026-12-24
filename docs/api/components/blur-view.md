# BlurView

A container that blurs whatever is behind it.

```python live="component-blur-view" height="200" alt="Colored circles with a frosted panel over them"
import pythonnative as pn


@pn.component
def Frosted() -> pn.Node:
    circle = pn.style(position="absolute", width=120, height=120, border_radius=60)
    return pn.View(
        pn.View(style=[circle, {"left": 30, "top": 20, "background_color": "#F6CE53"}]),
        pn.View(
            style=[circle, {"right": 30, "top": 60, "background_color": "#0287C3"}]
        ),
        pn.BlurView(
            pn.Text(
                "Frosted", style=pn.style(font_size=20, bold=True, color="#12202C")
            ),
            blur_type="light",
            intensity=60,
            style=pn.style(
                position="absolute",
                left=50,
                right=50,
                top=60,
                height=80,
                border_radius=16,
                overflow="hidden",
                align_items="center",
                justify_content="center",
            ),
        ),
        style=pn.style(flex=1),
    )
```

Android has no system blur for this, so PythonNative blurs a snapshot of the content behind the view. Over fast animation it's an approximation.

## Reference

::: pythonnative.components.BlurView
    options:
      heading_level: 3

::: pythonnative.components.BlurType
    options:
      heading_level: 3

## See also

- [`ImageBackground`](image-background.md)
