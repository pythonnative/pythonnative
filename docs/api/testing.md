# Testing

Render components in ordinary Python tests, then find and use what's on screen the
way a person would. No device or simulator is involved.

```python
import pythonnative as pn
from pythonnative.testing import render


@pn.component
def Counter() -> pn.Node:
    count, set_count = pn.use_state(0)
    return pn.Button(f"Count: {count}", on_press=lambda: set_count(count + 1))


def test_counter() -> None:
    screen = render(Counter())
    screen.press(screen.get_by_text("Count: 0"))
    assert screen.get_by_text("Count: 1")
```

::: pythonnative.testing
    options:
      show_root_heading: false
      show_root_toc_entry: false

## Queries

Each query comes in four forms. [`RenderResult`][pythonnative.testing.RenderResult]
and [`within`][pythonnative.testing.within] have all of them.

| Form | Returns | When nothing matches |
| --- | --- | --- |
| `get_by_*` | The one match | Raises `LookupError` |
| `query_by_*` | The first match | Returns `None` |
| `get_all_by_*` | Every match | Returns an empty list |
| `find_by_*` | The one match, after waiting for it | Raises when time runs out |

::: pythonnative.testing.queries.Queries
    options:
      show_root_heading: false
      show_root_toc_entry: false

## pytest plugin

Installing PythonNative registers this plugin, so your tests need no
`conftest.py`. To turn it off, pass `-p no:pythonnative` to pytest.

::: pythonnative.testing.pytest_plugin
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Testing](../guides/testing.md): test navigation, async work, and native calls
