# Store

A value that lives outside the component tree, for state that many screens share.
Components read it with [`use_store`][pythonnative.use_store] and re-render only
when the part they read changes.

```python live="api-store" height="190" alt="A signed-in name with an unread count of 2 and a Mark all read button"
from dataclasses import dataclass, replace

import pythonnative as pn


@dataclass(frozen=True)
class Session:
    user: str = "Ada"
    unread: int = 2


session = pn.Store(Session())


def mark_all_read() -> None:
    session.update(lambda state: replace(state, unread=0))


@pn.component
def Inbox() -> pn.Node:
    user = pn.use_store(session, lambda state: state.user)
    unread = pn.use_store(session, lambda state: state.unread)
    return pn.Column(
        pn.Text(f"Hi, {user}", style=pn.style(font_size=22, bold=True)),
        pn.Text(f"{unread} unread" if unread else "All caught up"),
        pn.Button("Mark all read", on_press=mark_all_read),
        style=pn.style(padding=24, gap=12, align_items="flex_start"),
    )
```

::: pythonnative.store
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Managing state](../guides/state.md): when to use state, context, or a store
- [`use_persisted_state`][pythonnative.use_persisted_state]: keep a value between
  launches
