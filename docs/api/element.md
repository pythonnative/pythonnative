# Elements

What a component returns: a description of the UI, not the UI itself. You make
elements by calling [components](components.md), and rarely touch the class
directly. The two names worth knowing are [`Node`][pythonnative.element.Node], the
return type of every component, and
[`with_key`][pythonnative.element.Element.with_key], which gives an element a stable
identity in a list.

::: pythonnative.element
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## See also

- [Components](../concepts/components.md): what you can return
- [Reconciliation](../concepts/reconciliation.md): how elements become views
