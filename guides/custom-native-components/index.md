# Custom native components

Wrap a UIKit or Android view and use it like any other component. This page builds a star rating:
Android has one called `RatingBar`, iOS doesn't, and PythonNative doesn't either.

```python
import pythonnative as pn

from app.rating import Rating


@pn.component
def Review() -> pn.Node:
    stars, set_stars = pn.use_state(0)
    return pn.Column(
        pn.Text("How was the trail?"),
        Rating(value=stars, on_change=set_stars, style=pn.style(align_self="flex_start")),
        style=pn.style(padding=16, gap=8),
    )
```

Once it's written, layout, updates, and `style` work as they do for a built-in component. Before you
start, check that you need one:

- To combine components that exist, write an ordinary
  [component](../concepts/components.md) in Python. That's enough for most things you'd call a
  custom view, including one with its own shape or animation.
- To call an API with nothing to show on the screen, write a
  [native module](native-modules.md).
- To use a view from someone's iOS or Android SDK, start here, then make it a
  [native plugin](native-plugins.md) that adds the SDK to the build.

## Build the component

The files sit in your app's project, next to the Python code:

```text
myapp/
    pythonnative.toml
    generate_contracts.py
    app/
        rating.py
    native/
        rating/
            pn_plugin.json
            schema.json                 (generated)
            ios/
                RatingPlugin.swift
            android/
                com/example/rating/RatingPlugin.kt
```

### 1. Declare the props

`app/rating.py` lists the props in a dataclass and turns it into a component:

```python
from dataclasses import dataclass
from typing import Annotated, Any, Callable

from pythonnative.sdk import NativeField, Props, define_component


@dataclass(frozen=True)
class RatingProps(Props):
    value: int = 0
    stars: Annotated[int, NativeField(invalidates_layout=True)] = 5
    star_color: str = "#F5B301"
    on_change: Callable[[int], Any] | None = None


Rating = define_component("Rating", RatingProps, platforms=("ios", "android", "web"))
```

[`define_component`][pythonnative.sdk.define_component] returns the function your components call.
It accepts the fields of the dataclass, plus `style` and `key`. Three details here:

- `on_change` is a `Callable`, which makes it an event. The Swift and Kotlin code sends it an
  `int`.
- `NativeField(invalidates_layout=True)` marks a prop that changes the view's natural size. When
  `stars` changes, the view is measured again. When `value` changes, it isn't.
- `platforms` includes `"web"` so that the browser preview shows a labeled box in the component's
  place. Without it, a screen that contains a `Rating` fails in the preview with "Rating.value
  isn't supported on web".

### 2. Generate the contract

The build needs the same information in a file called `schema.json`. This script,
`generate_contracts.py`, writes it:

```python
import json
from pathlib import Path

import app.rating  # noqa: F401  (declares the component)
from pythonnative.sdk.schema import manifest

contracts = manifest()
contracts["components"] = {"Rating": contracts["components"]["Rating"]}
contracts["modules"] = {}
Path("native/rating/schema.json").write_text(json.dumps(contracts, indent=2) + "\n")
```

Run it now, and again whenever you change the dataclass:

```bash
python generate_contracts.py
```

### 3. Write a manager for each platform

A manager creates the native view, applies props to it, and sends events. One manager looks after
every `Rating` on the screen, so keep state in the view, never in the manager. `RatingProps` and
`PNComponentEvents.Rating` are generated from your contract:

=== "Swift"

    ```swift
    // native/rating/ios/RatingPlugin.swift
    import UIKit

    public enum RatingPlugin: PNPlugin {
        public static func register(into registry: PNRegistry) {
            registry.registerComponent("Rating") { RatingManager() }
        }
    }

    final class RatingManager: PNTypedComponentManager<RatingProps> {
        init() { super.init(RatingProps.self) }

        override func makeView(props: [String: Any]) -> UIView {
            RatingView(frame: .zero)
        }

        override func createView(tag: Int64, props: [String: Any]) -> UIView {
            let view = super.createView(tag: tag, props: props)
            guard let rating = view as? RatingView else { return view }
            PNActionTarget.attach(rating, events: .valueChanged) { [weak rating] in
                guard let rating = rating else { return }
                PNComponentEvents.Rating.on_change(rating, Int64(rating.value))
            }
            return rating
        }

        override func applyTyped(view: UIView, props: RatingProps, initial: Bool) {
            PNViewStyler.applyCommon(view, props.values)
            guard let rating = view as? RatingView else { return }
            if initial || props.has_stars { rating.stars = Int(props.stars ?? 5) }
            if initial || props.has_value { rating.value = Int(props.value ?? 0) }
            if initial || props.has_star_color {
                rating.tintColor = PNColor.parse(props.star_color ?? "#F5B301")
            }
        }
    }

    final class RatingView: UIControl {
        private let row = UIStackView()

        var stars = 0 {
            didSet {
                row.arrangedSubviews.forEach { $0.removeFromSuperview() }
                for _ in 0..<stars {
                    let star = UIImageView()
                    star.contentMode = .scaleAspectFit
                    row.addArrangedSubview(star)
                }
                showValue()
            }
        }
        var value = 0 { didSet { showValue() } }

        override init(frame: CGRect) {
            super.init(frame: frame)
            row.distribution = .fillEqually
            row.isUserInteractionEnabled = false
            addSubview(row)
            isAccessibilityElement = true
            accessibilityTraits = .adjustable
        }

        required init?(coder: NSCoder) { fatalError("init(coder:) isn't used") }

        override func layoutSubviews() {
            super.layoutSubviews()
            row.frame = bounds
        }

        override func sizeThatFits(_ size: CGSize) -> CGSize {
            CGSize(width: 32 * stars, height: 32)
        }

        override func endTracking(_ touch: UITouch?, with event: UIEvent?) {
            super.endTracking(touch, with: event)
            guard let touch = touch, bounds.width > 0 else { return }
            let position = touch.location(in: self).x / bounds.width
            choose(Int(position * CGFloat(stars)) + 1)
        }

        // VoiceOver calls these when someone swipes up or down.
        override func accessibilityIncrement() { choose(value + 1) }
        override func accessibilityDecrement() { choose(value - 1) }

        private func choose(_ newValue: Int) {
            value = min(stars, max(1, newValue))
            sendActions(for: .valueChanged)
        }

        private func showValue() {
            for (index, star) in row.arrangedSubviews.enumerated() {
                let name = index < value ? "star.fill" : "star"
                (star as? UIImageView)?.image = UIImage(systemName: name)
            }
            accessibilityValue = "\(value) of \(stars)"
        }
    }
    ```

=== "Kotlin"

    ```kotlin
    // native/rating/android/com/example/rating/RatingPlugin.kt
    package com.example.rating

    import android.content.Context
    import android.content.res.ColorStateList
    import android.view.View
    import android.widget.RatingBar
    import com.pythonnative.generated.PNComponentEvents
    import com.pythonnative.generated.RatingProps
    import com.pythonnative.runtime.bridge.PNPlugin
    import com.pythonnative.runtime.bridge.PNRegistry
    import com.pythonnative.runtime.components.PNColor
    import com.pythonnative.runtime.components.TypedComponentManager
    import com.pythonnative.runtime.components.ViewStyler
    import org.json.JSONObject

    object RatingPlugin : PNPlugin {
        override fun register(registry: PNRegistry) {
            registry.registerComponent("Rating") { RatingManager() }
        }
    }

    class RatingManager : TypedComponentManager<RatingProps>(
        { values, partial -> RatingProps(values, partial) }
    ) {
        override fun createView(context: Context, tag: Long, props: JSONObject): View =
            RatingBar(context).apply {
                stepSize = 1f
                setOnRatingBarChangeListener { bar, rating, fromUser ->
                    if (fromUser) PNComponentEvents.Rating.on_change(bar, rating.toLong())
                }
            }

        override fun applyTyped(view: View, props: RatingProps, initial: Boolean) {
            ViewStyler.apply(view, props.values)
            val bar = view as RatingBar
            if (initial || props.has_stars) bar.numStars = (props.stars ?: 5L).toInt()
            if (initial || props.has_value) bar.rating = (props.value ?: 0L).toFloat()
            if (initial || props.has_star_color) {
                val color = PNColor.parseOr(props.star_color, 0xFFF5B301.toInt())
                bar.progressTintList = ColorStateList.valueOf(color)
            }
        }
    }
    ```

The iOS version is longer because it draws the control itself. When UIKit has the view you want,
`makeView` returns it, and there's nothing below the manager.

`applyTyped` is where most of the work happens. When the view is created, `initial` is true and you
get every prop. After that you get only the ones that changed, so check `has_value` before you read
`value`. Pass `props.values` to the shared styler first, as both versions do. It applies the
background, border, opacity, and the rest of `style`.

### 4. Add it to the build

`native/rating/pn_plugin.json` names the two objects that register the manager:

```json
{
  "name": "rating",
  "contracts": "schema.json",
  "ios": {"entry": "RatingPlugin"},
  "android": {"entry": "com.example.rating.RatingPlugin"}
}
```

List the folder in `pythonnative.toml`, and run the app:

```toml
[plugins]
paths = ["native/rating"]
```

```bash
pn run ios
pn run android
```

After you change the Swift or Kotlin, use `pn run` again. After you change the dataclass, run
`generate_contracts.py` first. If you forget, the new prop does nothing on the device, and
[a test](native-contracts.md#keep-schemajson-in-step) can catch that. Changes to other Python code
reload as usual.

PythonNative Go can't show your component, because it has only the native code it was built with.

## Know which props you have to declare

The keywords that built-in components share, such as `accessibility_label`, `test_id`, `on_layout`,
and `gestures`, aren't added for you. There are two ways to get them:

- Declare `accessibility_label`, `accessibility_hint`, or `test_id` in the dataclass, as
  `str | None = None`. The shared styler in `applyTyped` applies them with no code of yours.
- Put the component in a [`View`][pythonnative.View], and give the `View` the gesture, `on_layout`,
  or entrance animation.

For motion, `style` accepts the result of
[`use_animated_style`][pythonnative.use_animated_style], as it does everywhere else.

## Choose how it's measured { #measurement }

Before the layout engine can place a view, it needs the view's natural size. The `measurement`
argument of `define_component` says how to find it:

| `measurement` | Where the size comes from | Use it for |
| --- | --- | --- |
| `"intrinsic"`, the default | A spare copy of the view, measured on the UI thread | Almost everything |
| `"native"` | Your `measureNative` method, on a background thread | A size you can compute without a view, in a long list |
| `"container"` | The style and the children | A view that holds other components, or fills the space it gets |

With `"intrinsic"`, UIKit views answer from `sizeThatFits`, and Android views from `onMeasure`. To
add padding or correct the result, override `measure` in the manager. The result is cached, so it
may depend only on the view's props.

The natural size is only what the view asks for. In a `Column`, children stretch to the full width
unless you say otherwise, and a stretched `RatingBar` draws extra stars to fill the space. That's
why the example at the top sets `align_self="flex_start"`.

If you choose `"native"`, implement `measureNative` on both platforms. Without it, Android falls
back to measuring a view, but iOS uses a size of zero.

## Send events

Each `Callable` prop gets a function in `PNComponentEvents` that takes the view and then the
callable's arguments. The callable's annotation decides their types:

| In the dataclass | In Swift | In Kotlin |
| --- | --- | --- |
| `on_press: Callable[[], Any]` | `on_press(view)` | `on_press(view)` |
| `on_change: Callable[[int], Any]` | `on_change(view, Int64(4))` | `on_change(view, 4L)` |

If nobody passed the prop, the call does nothing, so you don't need to check.

Send an event only for something the user did. Setting `rating` in Kotlin also calls the listener,
and without the `fromUser` check, every update from Python would come back as an event.

## Add commands { #commands }

A command tells a mounted view to do something once, such as shake when someone sends a review
without choosing a star. In Python, you call it on a [ref](../concepts/hooks.md):

```python
import pythonnative as pn

from app.rating import Rating, RatingHandle


@pn.component
def Review() -> pn.Node:
    stars, set_stars = pn.use_state(0)
    rating: pn.Ref[RatingHandle] = pn.use_ref(None)

    def send() -> None:
        if stars == 0 and rating.current is not None:
            rating.current.shake()

    return pn.Column(
        Rating(value=stars, on_change=set_stars, ref=rating),
        pn.Button("Send", on_press=send),
    )
```

The function that `define_component` returns doesn't take a `ref`, and it has no argument for
commands. You add both yourself, by declaring the command and wrapping the function:

```python
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Annotated, Any

import pythonnative as pn
from pythonnative.handles import HANDLE_TYPES
from pythonnative.sdk import NativeField, Props, define_component, register_schema
from pythonnative.sdk.schema import COMPONENTS


@dataclass(frozen=True)
class RatingProps(Props):
    value: int = 0
    stars: Annotated[int, NativeField(invalidates_layout=True)] = 5
    star_color: str = "#F5B301"
    on_change: Callable[[int], Any] | None = None


_rating = define_component("Rating", RatingProps, platforms=("ios", "android", "web"))

SHAKE = {"arguments": {}, "required": [], "result": {"type": "null"}, "defaults": {}}
register_schema(replace(COMPONENTS["Rating"], commands={"shake": SHAKE}))


class RatingHandle(pn.ViewHandle):
    """What `ref.current` is for a `Rating`."""

    __slots__ = ()

    def shake(self) -> None:
        self.command("shake")


HANDLE_TYPES["Rating"] = RatingHandle


def Rating(
    value: int = 0,
    *,
    stars: int = 5,
    on_change: Callable[[int], Any] | None = None,
    style: pn.StyleProp = None,
    key: str | None = None,
    ref: pn.Ref[RatingHandle] | None = None,
) -> pn.Element:
    element = _rating(value=value, stars=stars, on_change=on_change, style=style, key=key)
    if ref is None:
        return element
    return pn.Element(element.type, {**element.props, "ref": ref}, key=key)
```

Generate the contract again, and handle the command in both managers:

=== "Swift"

    ```swift
    override func command(view: UIView, name: String, args: [String: Any]) -> Any? {
        guard name == "shake" else { return super.command(view: view, name: name, args: args) }
        let shake = CAKeyframeAnimation(keyPath: "transform.translation.x")
        shake.values = [0, -8, 8, -4, 4, 0]
        shake.duration = 0.4
        view.layer.add(shake, forKey: "shake")
        return nil
    }
    ```

=== "Kotlin"

    ```kotlin
    // Also: import android.animation.ObjectAnimator
    override fun command(view: View, name: String, args: JSONObject): Any? {
        if (name != "shake") return super.command(view, name, args)
        ObjectAnimator.ofFloat(view, "translationX", 0f, -20f, 20f, -10f, 10f, 0f)
            .setDuration(400)
            .start()
        return null
    }
    ```

If something can be a prop, make it one. A prop is still right after the next render, and a command
is forgotten once it has run.

## Test it

Tests don't run Swift or Kotlin. A `Rating` in a test is a view with props, a frame, and events, and
its props are checked against your dataclass:

```python
import pythonnative as pn
from pythonnative.testing import render

from app.rating import Rating


@pn.component
def Review() -> pn.Node:
    stars, set_stars = pn.use_state(0)
    return pn.Column(Rating(value=stars, on_change=set_stars))


def test_choosing_a_star_updates_the_rating() -> None:
    screen = render(Review())
    screen.fire(screen.get_by_type("Rating"), "on_change", 4)
    assert screen.get_by_type("Rating").props["value"] == 4
```

A misspelled prop or a wrong type raises an error where you wrote it, in tests and in the app:

```text
TypeError: Invalid props for 'Rating': RatingProps.__init__() got an unexpected keyword
argument 'valu'. Did you mean 'value'?
TypeError: Rating.value must be integer, received str
```

The size isn't realistic in tests, because there's no native view to measure. Check that on a
device or simulator. To see the real component in the browser preview as well, add a
[browser version](browser-preview.md#plugins-in-the-preview).

## Next steps

- [Native plugins](native-plugins.md): put the component in a package that any app can install.
- [Native contracts](native-contracts.md): see which types a prop can have, and what they become in
  Swift and Kotlin.
- [Native views](../concepts/native-views.md): learn what a manager does for the built-in
  components.
- [Inbox extension](https://github.com/pythonnative/pythonnative/tree/main/examples/inbox-extension):
  read a complete package with a component, a module, resources, and SDK dependencies.
