# Platform

Which platform the app is running on, for the few places where that matters.

```python
import pythonnative as pn

padding = pn.Platform.select({"ios": 20, "android": 16}, default=16)
```

| Attribute | Value |
| --- | --- |
| `Platform.OS` | `"ios"`, `"android"`, `"web"` in the browser preview, or `"test"` |
| `Platform.Version` | The operating system's version, as a string |
| `Platform.is_ios`, `is_android`, `is_web`, `is_test` | `True` on that platform |

::: pythonnative.platform
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [`Device`][pythonnative.Device]: the model and system details
- [`use_window_dimensions`][pythonnative.use_window_dimensions]: adapt to the
  window's size, which often matters more than the platform
