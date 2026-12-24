# Suspense

Shows a fallback while something inside it is still loading.

```python live="component-suspense" height="130" alt="A loaded profile card reading Ada Lovelace"
import asyncio

import pythonnative as pn


@pn.component
async def Profile() -> pn.Node:
    await asyncio.sleep(0.3)  # load something here
    return pn.Text("Ada Lovelace", style=pn.style(font_size=20, bold=True))


@pn.component
def ProfileScreen() -> pn.Node:
    return pn.View(
        pn.Suspense(Profile(), fallback=pn.ActivityIndicator()),
        style=pn.style(padding=40, align_items="center"),
    )
```

When content that's already on screen loads again, it stays put until the new version is ready.

## Reference

::: pythonnative.components.Suspense
    options:
      heading_level: 3

## See also

- [Async and data](../../guides/async.md)
- [Suspense and resources](../suspense.md): `Resource`, `lazy`, and `start_resource`
- [`ErrorBoundary`](error-boundary.md): what to show when loading fails
