# Background tasks

Run Python while the app is closed. It's an opt-in [capability](../guides/capabilities/index.md), so turn it on in
`pythonnative.toml` first:

```toml title="pythonnative.toml"
[plugins]
use = ["background"]
```

The [background tasks guide](../guides/capabilities/background.md) covers permissions, platform
differences, and complete examples.

::: pythonnative.background
    options:
      show_root_heading: false
      show_root_toc_entry: false
