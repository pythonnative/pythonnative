# Push notifications

Receive notifications that your server sends. It's an opt-in [capability](../guides/capabilities/index.md), so turn it on in
`pythonnative.toml` first:

```toml title="pythonnative.toml"
[plugins]
use = ["notifications", "push"]
```

`push` builds on `notifications`, so list both.

The [push notifications guide](../guides/capabilities/push.md) covers permissions, platform
differences, and complete examples.

::: pythonnative.push
    options:
      show_root_heading: false
      show_root_toc_entry: false
