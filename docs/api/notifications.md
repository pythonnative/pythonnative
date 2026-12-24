# Notifications

Schedule notifications on the device, and respond when the user taps one. It's an opt-in [capability](../guides/capabilities/index.md), so turn it on in
`pythonnative.toml` first:

```toml title="pythonnative.toml"
[plugins]
use = ["notifications"]
```

The [notifications guide](../guides/capabilities/notifications.md) covers permissions, platform
differences, and complete examples.

::: pythonnative.notifications
    options:
      show_root_heading: false
      show_root_toc_entry: false
