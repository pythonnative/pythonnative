# Fragment

Groups children without adding a view around them.

```python
import pythonnative as pn

TERMS = {"Yoga": "The layout engine", "Worklet": "A function on the UI thread"}


@pn.component
def Glossary() -> pn.Node:
    return pn.Column(
        [
            pn.Fragment(
                pn.Text(term, style=pn.style(bold=True)),
                pn.Text(meaning),
                key=term,
            )
            for term, meaning in TERMS.items()
        ],
    )
```

The pairs stay direct children of the `Column`, so its `gap` and alignment apply to each `Text`. A plain list groups children too; use a `Fragment` when the group needs a `key`.

## Reference

::: pythonnative.components.Fragment
    options:
      heading_level: 3

## See also

- [Components](../../concepts/components.md)
- [Child identity](../../concepts/reconciliation.md#child-identity)
