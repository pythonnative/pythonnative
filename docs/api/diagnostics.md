# Diagnostics and profiling

Development mode, the warnings it prints, and how errors get reported. Use it to
warn about a mistake from your own component library, or to receive an app's
uncaught errors.

```python
from pythonnative import diagnostics

if diagnostics.is_dev():
    diagnostics.warn("This build talks to the staging server")
```

Development mode is on under `pn start`, in debug builds, and when `PN_DEV=1` is
set. Release builds skip these checks.

## Startup timeline

Every launch logs one line once the first screen is up, in release builds too:

```text
[PN] startup: framework 182 ms, contracts 9 ms, bridge 30 ms, app 310 ms, render 41 ms, commit 28 ms, total 640 ms
```

[`startup_timeline`][pythonnative.diagnostics.startup_timeline] returns the same
numbers, and its entry below says what each phase covers.

[](){ #pythonnative.diagnostics }

## Reference

::: pythonnative.diagnostics
    options:
      show_root_heading: false
      show_root_toc_entry: false

## Profiler

Record how long renders, commits, and layout take. See
[Profiling](../guides/dev-workflow.md#profiling).

::: pythonnative.profiling
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Error boundaries](../guides/error-boundaries.md): recover on screen
- [Debugging](../guides/debugging.md): find the cause
