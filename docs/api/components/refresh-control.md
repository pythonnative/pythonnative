# RefreshControl

Pull to refresh, for a scroll view or a list.

```python
import asyncio

import pythonnative as pn


@pn.component
def Inbox() -> pn.Node:
    refreshing, set_refreshing = pn.use_state(False)

    async def reload() -> None:
        set_refreshing(True)
        await asyncio.sleep(1)  # fetch your data here
        set_refreshing(False)

    return pn.ScrollView(
        pn.Text("Pull down to refresh"),
        refresh_control=pn.RefreshControl(refreshing=refreshing, on_refresh=reload),
        style=pn.style(flex=1),
    )
```

Pass it as `refresh_control=`; it isn't a child. The spinner stays until you set `refreshing` back to `False`, so do that on failure too.

## Reference

::: pythonnative.components.RefreshControl
    options:
      heading_level: 3

## See also

- [`ScrollView`](scroll-view.md), [`FlatList`](flat-list.md), and [`SectionList`](section-list.md) accept it
- [`use_query`][pythonnative.use_query]: has `refetch` and `loading` ready to plug in
