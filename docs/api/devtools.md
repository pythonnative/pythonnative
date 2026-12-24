# DevTools agent

!!! note "Internal"

    Apps don't need this module, and it can change in any release. It's documented
    for contributors and for tools that build on PythonNative.

The in-app half of [PythonNative Go and DevTools](../guides/devtools.md):
the agent that answers DevTools, the inspector it uses, the REPL, live
performance sampling, and the debugger integration. Development builds
only; release bundles omit `pythonnative.devtools`.

## `pythonnative.devtools`

::: pythonnative.devtools.agent
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

### Inspector

::: pythonnative.devtools.inspector
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

### Console

::: pythonnative.devtools.console
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

### Performance

::: pythonnative.devtools.perf
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

### Debugger

::: pythonnative.devtools.debugger
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## `pythonnative.errors`

::: pythonnative.errors
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]
