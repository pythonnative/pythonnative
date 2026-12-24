# Native views

A [`Text`][pythonnative.Text] is a `UILabel` on iOS and a `TextView` on Android. This page covers
the code that makes that happen: the Swift and Kotlin classes that create the views, how taps get
back to your Python handlers, and what stands in for the platform in the browser preview and in
tests. Read it before you write [a component of your own](../guides/custom-native-components.md)
or debug one.

## Component managers

Each element type has one component manager per platform. It's a class that knows how to make that
kind of view and keep it up to date. A single instance looks after every view of its type.

Here's the shape of the iOS manager for [`Switch`][pythonnative.Switch], shortened to one prop:

```swift
public final class PNSwitchManager: PNComponentManager {
    public override func makeView(props: [String: Any]) -> UIView {
        UISwitch(frame: .zero)
    }

    public override func apply(view: UIView, props: [String: Any], initial: Bool) {
        let typed = SwitchProps(props)
        guard let control = view as? UISwitch else { return }
        if typed.has_value {
            control.setOn(typed.value ?? false, animated: !initial)
        }
        PNViewStyler.applyCommon(control, props)
    }
}
```

`apply` runs once with all the props, and again with only the ones that changed. That's what the
`has_value` check is for: if a render changed only the tint color, the value isn't in `props`, and
the switch keeps its position. A prop you remove arrives as null, so the manager can go back to the
default. `applyCommon` handles the styles that every view shares, such as the background, border,
shadow, opacity, and transform.

The UI thread works through each mount transaction in order and calls these methods:

| What happens | iOS | Android |
| --- | --- | --- |
| Create the view | `makeView(props:)`, then `apply` | `createView(context, tag, props)`, then `applyProps` |
| Change props | `apply(view:props:initial:)` | `applyProps(view, props, initial)` |
| Add or move a child | `insertChild(parent:child:index:)` | `insertChild(parent, child, index)` |
| Take a child out | `removeChild(parent:child:)` | `removeChild(parent, child)` |
| Set the frame | `setFrame(view:x:y:w:h:)` | `setFrame(view, x, y, width, height)` |
| Run a [command](#handles-and-commands) | `command(view:name:args:)` | `command(view, name, args)` |
| Remove the view | `teardown(view:)` | `teardown(view)` |

The base classes, `PNComponentManager` and `ComponentManager`, implement everything except creating
the view and applying its props. Most managers override two or three methods.

Managers don't do layout. The [core computes every frame](layout.md), and the manager only sets it.
The exception is controls that decide their own size, like a switch: when the core needs that size,
it asks the manager to measure a spare control with the same props.

## Views have tags

The reconciler gives every view an integer tag when it first renders, before the native view
exists. From then on, everything refers to the view by that tag: updates, frames, commands,
events, and animations. Tags are never reused, so a late message can't reach the wrong view.

The mounted tree can be smaller than your component tree. The core leaves out containers that only
affect layout, and their children go into the nearest ancestor that exists. See
[View flattening](layout.md#view-flattening).

Some props can't change on a live widget. When one of those changes, the platform makes a new
widget with the same tag, moves the children over, and keeps the focus and selection. Your
component doesn't notice.

## Events go to Python by name

Handlers never leave Python. The button element carries your `on_press` function, but the native
button is only told that a handler with that name exists, so it knows which listeners to attach.
When the listener fires, the manager sends the tag, the event name, and the arguments:

=== "Swift"

    ```swift
    PNComponentEvents.Switch.on_change(control, control.isOn)
    ```

=== "Kotlin"

    ```kotlin
    PNComponentEvents.Switch.on_change(control, isChecked)
    ```

On the application thread, Python looks up the tag and the name in its table of mounted views and
calls the handler from the latest render. That's why a render that only creates new lambdas costs
nothing on the native side.

Events don't return a value to native code, since the UI thread doesn't wait for Python. The
managers are written with that in mind. A text field, for example, shows a character as soon as it's
typed, and a `value` prop that arrives late doesn't overwrite newer typing.

## Handles and commands

Some things aren't props. "Scroll to the end" and "take the keyboard focus" are actions, so they go
to the view as commands. You send them through the [handle](../api/handles.md) that a ref gives
you:

```python
import pythonnative as pn


@pn.component
def Search() -> pn.Node:
    field: pn.Ref[pn.TextInputHandle] = pn.use_ref(None)

    def clear() -> None:
        if field.current is not None:
            field.current.clear()
            field.current.focus()

    return pn.Row(
        pn.TextInput(placeholder="Search", ref=field, style=pn.style(flex=1)),
        pn.Button("Clear", on_press=clear),
    )
```

The core checks a command's name and arguments, and queues it behind any commit that hasn't been
mounted yet. So a layout effect can focus a field that was created in the same render. Commands
that answer, such as [`get_value`][pythonnative.handles.TextInputHandle.get_value], return their result
through `await`.

## Where commits go

The reconciler doesn't know which platform it's on. It hands each commit to the view backend it
gets from [`get_backend`][pythonnative.native_views.get_backend]:

| Running | Backend | The views are |
| --- | --- | --- |
| On iOS or Android | [`BridgeBackend`][pythonnative.native_views.bridge_backend.BridgeBackend] | Native widgets |
| `pn preview` | The same `BridgeBackend`, over a WebSocket to the page | DOM elements |
| Under pytest | [`FakeBackend`][pythonnative.testing.FakeBackend] | Python objects you can inspect |

All three commit to the renderer core, so a prop with the wrong type or a child inserted into a view
that's gone fails in a test just as it does on a device. Off a device and with no backend
installed, `get_backend` raises an error.

[`render`][pythonnative.testing.render] sets up the fake backend for you. It keeps the operations
it was sent, which lets a test check how much work an update did:

```python
import pythonnative as pn
from pythonnative.testing import render


@pn.component
def Counter() -> pn.Node:
    count, set_count = pn.use_state(0)
    return pn.Column(
        pn.Text(f"Count: {count}"),
        pn.Button("Add one", on_press=lambda: set_count(count + 1)),
    )


def test_a_tap_changes_one_view() -> None:
    result = render(Counter())
    result.backend.ops.clear()
    result.press(result.get_by_text("Add one"))
    assert len(result.backend.ops) == 1
```

The Swift and Kotlin managers aren't involved in Python tests. They have their own XCTest and JUnit
suites.

## Next steps

- [Custom native components](../guides/custom-native-components.md): write a manager and use it from
  Python.
- [The native bridge](bridge.md): the messages that travel between Python, the core, and the UI
  thread.
- [Testing](../guides/testing.md): queries, events, and assertions for your components.
