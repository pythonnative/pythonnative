# StrictMode

Runs components and effects twice in development, so impure ones show themselves.

```python
import pythonnative as pn


@pn.component
def Home() -> pn.Node:
    return pn.Text("Home")


@pn.component
def App() -> pn.Node:
    return pn.StrictMode(Home())
```

If wrapping your app changes what it does, a component is changing something outside itself while it renders, or an effect's cleanup is missing. Release builds ignore it.

## Reference

::: pythonnative.components.StrictMode
    options:
      heading_level: 3

## See also

- [Hooks](../../concepts/hooks.md): the rules it helps you keep
