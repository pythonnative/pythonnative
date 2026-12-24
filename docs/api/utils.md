# Utilities

!!! note "Internal"

    Apps don't need this module, and it can change in any release. It's documented
    for contributors and for tools that build on PythonNative.

Platform detection and Android context helpers, which the rest of the package builds
on. In an app, use [`Platform`][pythonnative.Platform].

::: pythonnative.utils
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Next steps

- Check the platform from an app with [Platform](platform.md).
- Read about the broader runtime in [Architecture](../concepts/architecture.md).
