# Alerts

System alerts and action sheets, shown with one call from any handler. They aren't
components, so there's nothing to add to your tree.

| To | Use |
| --- | --- |
| Tell the user something | [`Alert.show`][pythonnative.alerts.Alert.show] |
| Ask yes or no | [`Alert.confirm`][pythonnative.alerts.Alert.confirm] |
| Offer several choices | [`Alert.choose`][pythonnative.alerts.Alert.choose] |

```python live="api-alerts" height="150" alt="A red Delete note button"
import pythonnative as pn


@pn.component
def DeleteButton() -> pn.Node:
    deleted, set_deleted = pn.use_state(False)

    async def confirm() -> None:
        if await pn.Alert.confirm("Delete this note?", "You can't undo this."):
            set_deleted(True)

    return pn.Column(
        pn.Button("Delete note", on_press=confirm, style=pn.style(color="#D6453D")),
        pn.Text("Deleted" if deleted else "", style=pn.style(text_align="center")),
        style=pn.style(padding=24, gap=12),
    )
```

::: pythonnative.alerts
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [`Modal`](components/modal.md): a dialog with your own content
- [Testing](../guides/testing.md): answer an alert from a test
