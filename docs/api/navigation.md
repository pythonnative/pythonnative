# Navigation

Stacks, tabs, and drawers of screens. A screen is a component whose parameters are
its route's parameters, so moving to one looks like calling it:
`nav.push(ItemScreen(id=42))`.

| To | Use |
| --- | --- |
| Define screens | [`StackNavigator`][pythonnative.StackNavigator], [`TabNavigator`][pythonnative.TabNavigator], [`DrawerNavigator`][pythonnative.DrawerNavigator] |
| Render them, and accept deep links | [`NavigationContainer`][pythonnative.NavigationContainer] |
| Move between them | [`use_navigation`][pythonnative.use_navigation] |
| Set a title or header buttons | [`use_screen_options`][pythonnative.use_screen_options] |
| React to a screen appearing | [`use_focus_effect`][pythonnative.use_focus_effect] |
| Navigate from outside a component | [`NavigationRef`][pythonnative.NavigationRef] |

::: pythonnative.navigation
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members: false

## Navigators

::: pythonnative.navigation.navigators
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Container and deep linking

::: pythonnative.navigation.container
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members: ["NavigationContainer"]

::: pythonnative.navigation.linking
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members: ["LinkTable"]

## Navigation ref

::: pythonnative.navigation.ref
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Hooks

::: pythonnative.navigation.hooks
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## The `Navigation` handle

::: pythonnative.navigation.handle
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Screens and options

::: pythonnative.navigation.screen
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## State

::: pythonnative.navigation.state
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Host bridge

::: pythonnative.navigation.host
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## See also

- [Navigation](../guides/navigation.md): build each kind of navigator, step by step
- [Testing](../guides/testing.md): test a flow without a device
