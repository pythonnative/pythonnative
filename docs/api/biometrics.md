# Biometrics

Confirm it's the owner, with a face, a fingerprint, or the device passcode. It's an opt-in [capability](../guides/capabilities/index.md), so turn it on in
`pythonnative.toml` first:

```toml title="pythonnative.toml"
[plugins]
use = ["biometrics"]
```

The [biometrics guide](../guides/capabilities/biometrics.md) covers permissions, platform
differences, and complete examples.

::: pythonnative.biometrics
    options:
      show_root_heading: false
      show_root_toc_entry: false
