# Native SDK

Declare native components and modules of your own, for an app or a package that you
publish. [Custom native components](../guides/custom-native-components.md) and
[Native modules](../guides/native-modules.md) show both sides, Python and native.

Everything a plugin needs comes from `pythonnative.sdk`, so it's the only module to
import.

## Re-exports

The following names are re-exported from `pythonnative.sdk` for
convenience and are documented on their canonical pages:

| Symbol | Defined in |
|---|---|
| [`Element`][pythonnative.element.Element] | [Element](element.md) |
| [`UNSET`][pythonnative.mutations.UNSET], [`UnsetType`][pythonnative.mutations.UnsetType] | [Mutations](mutations.md) |
| [`Style`][pythonnative.style.Style], [`StyleProp`][pythonnative.style.StyleProp], [`Color`][pythonnative.style.Color], [`Dimension`][pythonnative.style.Dimension], [`EdgeInsets`][pythonnative.style.EdgeInsets], [`EdgeValue`][pythonnative.style.EdgeValue], [`FlexDirection`][pythonnative.style.FlexDirection], [`JustifyContent`][pythonnative.style.JustifyContent], [`Overflow`][pythonnative.style.Overflow], [`Position`][pythonnative.style.Position], [`TransformSpec`][pythonnative.style.TransformSpec], [`style`][pythonnative.style.style] | [Style](style.md) |
| [`NativeModule`][pythonnative.native_modules.registry.NativeModule], [`NativeModuleError`][pythonnative.native_modules.registry.NativeModuleError], [`PythonModule`][pythonnative.native_modules.registry.PythonModule], [`native_module`][pythonnative.native_modules.registry.native_module], [`register_python_module`][pythonnative.native_modules.registry.register_python_module], [`emit`][pythonnative.native_modules.registry.emit], [`event_stream`][pythonnative.native_modules.registry.event_stream] | [Native modules](native_modules.md) |
| [`parse_color_int`][pythonnative.native_views.parse_color_int] | [Native views](native_views.md) |

## Custom-component primitives

[](){ #pythonnative.sdk }

::: pythonnative.sdk
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      members:
        - ENTRY_POINT_GROUP
        - Props
        - define_component
        - element_factory
        - unregister_component
        - list_components
        - get_props_type

## Contract schemas

`define_component` registers the props dataclass as a
[`ComponentSchema`][pythonnative.sdk.schema.ComponentSchema]; native
modules declare a [`ModuleSchema`][pythonnative.sdk.schema.ModuleSchema]
from a `Protocol`. Field-level options such as layout invalidation and
platform support are declared with
[`NativeField`][pythonnative.sdk.schema.NativeField]. `pn codegen`
compiles the registered schemas into Swift and Kotlin; see
[Native contracts](../guides/native-contracts.md).

::: pythonnative.sdk.schema
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      members:
        - ComponentSchema
        - ModuleSchema
        - NativeField
        - register_schema

## Plugin declarations

A plugin's facade uses these instead of `define_component` and
`register_schema` when its native code is opt-in, as every
[first-party capability](../guides/capabilities/index.md) does. See
[Native plugins](../guides/native-plugins.md).

::: pythonnative.sdk.plugin
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      members:
        - PluginNotEnabledError
        - plugin_module
        - plugin_component

## Entry-point discovery

Third-party packages can define components automatically by exposing
an entry point in the `pythonnative.handlers` group (the value of
[`ENTRY_POINT_GROUP`][pythonnative.sdk.ENTRY_POINT_GROUP]). The view
backend loads every registered entry point exactly once, before the
first native commit is validated. A misbehaving plugin raises an
exception that is caught and logged; it never breaks PythonNative
startup.

```toml
# In your plugin's pyproject.toml
[project.entry-points."pythonnative.handlers"]
my_widget = "my_pkg:register"
```

The module pointed at by the entry point should perform whatever
imports are needed to run its
[`define_component`][pythonnative.sdk.define_component] calls.

## See also

- [Custom native components](../guides/custom-native-components.md): a complete
  widget for iOS and Android
- [Native plugins](../guides/native-plugins.md): options, permissions, and lifecycle
  hooks
- [Native views](../concepts/native-views.md): what happens to your component's props
