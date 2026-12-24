# Mutations

!!! note "Internal"

    Apps don't need this module, and it can change in any release. It's documented
    for contributors and for tools that build on PythonNative.

Four record types describe every change to the native view tree:
create, update, insert, and destroy. The
[`Reconciler`][pythonnative.reconciler.Reconciler] emits them; the
view backend from [`get_backend`][pythonnative.native_views.get_backend]
applies them in one `apply_mutations` call per commit. Geometry isn't an
op: the renderer core lays out each commit.

::: pythonnative.mutations
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Next steps

- See where the callables stripped from these payloads go in
  [Events](events.md).
- See how each op is applied to a concrete widget in
  [Native views](native_views.md).
- Read what component managers size themselves against in
  [Platform metrics](platform_metrics.md).
- Read the diffing pass that produces these lists in
  [Reconciliation](../concepts/reconciliation.md).
