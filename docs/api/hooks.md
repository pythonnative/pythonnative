# Hooks

Functions a component calls to remember state, run effects, and read the world
around it. Call them at the top level of a component or of another hook, never
inside a condition or a loop. [`pn lint`](../guides/linting.md) checks that, along
with each effect's dependencies.

New to hooks? Start with [the hooks guide](../concepts/hooks.md).

## State

Values that belong to one component and re-render it when they change.

```api
use_state use_reducer use_persisted_state use_store
```

::: pythonnative.hooks.use_state
    options:
      heading_level: 3

::: pythonnative.hooks.use_reducer
    options:
      heading_level: 3

## Effects

Code that runs after the screen updates: subscriptions, timers, requests.

```api
use_effect use_layout_effect use_subscription use_focus_effect use_back_handler
```

::: pythonnative.hooks.use_effect
    options:
      heading_level: 3

::: pythonnative.hooks.use_layout_effect
    options:
      heading_level: 3

::: pythonnative.hooks.use_subscription
    options:
      heading_level: 3

::: pythonnative.hooks.use_back_handler
    options:
      heading_level: 3

## Refs

Values that survive a render without causing one, and handles to native views.

```api
use_ref use_imperative_handle Ref
```

::: pythonnative.hooks.use_ref
    options:
      heading_level: 3

::: pythonnative.hooks.use_imperative_handle
    options:
      heading_level: 3

::: pythonnative.hooks.Ref
    options:
      heading_level: 3

## Context

Values shared with a whole subtree.

```api
create_context use_context Context
```

::: pythonnative.hooks.create_context
    options:
      heading_level: 3

::: pythonnative.hooks.use_context
    options:
      heading_level: 3

::: pythonnative.hooks.Context
    options:
      heading_level: 3

## Async and data

Load data while rendering, or track a request's progress.

```api
use_resource use_query use_mutation QueryResult MutationState MutationCall
```

::: pythonnative.hooks.use_resource
    options:
      heading_level: 3

::: pythonnative.hooks.use_query
    options:
      heading_level: 3

::: pythonnative.hooks.use_mutation
    options:
      heading_level: 3

::: pythonnative.hooks.QueryResult
    options:
      heading_level: 3

::: pythonnative.hooks.MutationState
    options:
      heading_level: 3

::: pythonnative.hooks.MutationCall
    options:
      heading_level: 3

## Performance

Skip work that hasn't changed, and let urgent updates go first.

```api
use_memo use_callback use_transition use_deferred_value start_transition batch_updates
```

::: pythonnative.hooks.use_memo
    options:
      heading_level: 3

::: pythonnative.hooks.use_callback
    options:
      heading_level: 3

::: pythonnative.hooks.use_transition
    options:
      heading_level: 3

::: pythonnative.hooks.use_deferred_value
    options:
      heading_level: 3

::: pythonnative.scheduler.start_transition
    options:
      heading_level: 3

::: pythonnative.scheduler.batch_updates
    options:
      heading_level: 3

## Window and system

The device around your app. Each of these re-renders the component when the value changes.

```api
use_window_dimensions use_safe_area_insets use_keyboard_height use_color_scheme use_app_state use_net_info use_locales use_reduce_motion use_screen_reader_enabled
```

::: pythonnative.hooks.use_window_dimensions
    options:
      heading_level: 3

::: pythonnative.hooks.use_safe_area_insets
    options:
      heading_level: 3

::: pythonnative.hooks.use_keyboard_height
    options:
      heading_level: 3

::: pythonnative.hooks.use_color_scheme
    options:
      heading_level: 3

## Types

::: pythonnative.hooks.StateSetter
    options:
      heading_level: 3

::: pythonnative.hooks.Deps
    options:
      heading_level: 3

::: pythonnative.hooks.ColorScheme
    options:
      heading_level: 3

## Hooks documented elsewhere

- Navigation: [`use_navigation`][pythonnative.use_navigation],
  [`use_route`][pythonnative.use_route],
  [`use_screen_options`][pythonnative.use_screen_options],
  [`use_is_focused`][pythonnative.use_is_focused], and
  [`use_focus_effect`][pythonnative.use_focus_effect]
- Motion: [`use_shared_value`][pythonnative.use_shared_value],
  [`use_animated_style`][pythonnative.use_animated_style], and the rest of the
  [Motion reference](motion.md#hooks)
- Theme: [`use_theme`][pythonnative.use_theme] and
  [`use_styles`][pythonnative.use_styles]

## Next steps

- [Managing state](../guides/state.md): choose between state, context, and a store
- [Async and data](../guides/async.md): see the data hooks work together
- [Custom hooks](../concepts/hooks.md): a function that calls hooks is a hook
