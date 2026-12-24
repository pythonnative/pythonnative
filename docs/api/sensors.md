# Sensors

Read motion, rotation, compass, and pressure, in the same units on every platform. It's an opt-in [capability](../guides/capabilities/index.md), so turn it on in
`pythonnative.toml` first:

```toml title="pythonnative.toml"
[plugins]
use = ["sensors"]
```

The [sensors guide](../guides/capabilities/sensors.md) covers permissions, platform
differences, and complete examples.

::: pythonnative.sensors
    options:
      show_root_heading: false
      show_root_toc_entry: false
