# Suspense and resources

Load data while a component renders, and let the nearest
[`Suspense`](components/suspense.md) boundary show something until it's ready.
[`use_resource`][pythonnative.use_resource] covers most screens. The functions here
start a load early, share it, or split code.

::: pythonnative.suspense
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Async and data](../guides/async.md): async components, resources, and errors
- [`Suspense`](components/suspense.md): the boundary itself
