# Shared props and events

Keywords that many components accept, and the typed values their callbacks
receive. Factories declare the shared keywords as `**props: Unpack[...]`, so your
editor completes them and a type checker verifies them on every call.

## Shared props { #shared-props }

`View`, `Column`, `Row`, and `Pressable` accept all of
[`ViewProps`][pythonnative.ViewProps]. Most other components accept
[`CommonProps`][pythonnative.CommonProps]; each component's signature shows which.

::: pythonnative.components.props
    options:
      heading_level: 3
      show_root_heading: false
      show_root_toc_entry: false

## Event payloads { #typed-event-payloads }

Callbacks such as `on_layout` and `on_scroll` receive these frozen dataclasses.
An `on_scroll` [worklet](../guides/worklets.md) reads the same fields by name.

::: pythonnative.components.events
    options:
      heading_level: 3
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Handles](handles.md): what a `ref` gives you
- [Accessibility](../guides/platform-accessibility.md): use the accessibility
  props well
- [Motion](../guides/motion.md): `entering`, `exiting`, `layout`, and
  `shared_tag`
