# Audio

Play sounds, record from the microphone, and choose how your audio mixes with other apps. It's an opt-in [capability](../guides/capabilities/index.md), so turn it on in
`pythonnative.toml` first:

```toml title="pythonnative.toml"
[plugins]
use = ["audio"]
```

The [audio guide](../guides/capabilities/audio.md) covers permissions, platform
differences, and complete examples.

::: pythonnative.audio
    options:
      show_root_heading: false
      show_root_toc_entry: false
