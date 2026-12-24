# Defining components

[`@pn.component`][pythonnative.component.component] turns a function into a
component. Its parameters are the component's props, so a type checker verifies
every use.

```python
import pythonnative as pn


@pn.component
def Greeting(name: str, *, excited: bool = False) -> pn.Node:
    return pn.Text(f"Hello, {name}{'!' if excited else '.'}")


hello = Greeting("Ada", excited=True)
```

::: pythonnative.component
    options:
      heading_level: 2
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Development prop checks

::: pythonnative.prop_checks
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members: false

## See also

- [Components](../concepts/components.md): props, children, keys, and composition
- [Hooks](hooks.md): give a component state
