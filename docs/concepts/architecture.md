# Architecture

A running PythonNative app has three parts: your Python code, a C++ library called the
renderer core, and the platform's own views. This page shows what each part does, then follows
one tap through all of them. You don't need any of it to build an app. It's here for when you're
chasing a bug, writing native code, or working on the framework itself.

## The three parts

```mermaid
flowchart TB
    A["Your components and the reconciler<br/>(Python, application thread)"]
    C["Renderer core<br/>(C++, worker thread)"]
    D["UIKit or Android views<br/>(Swift or Kotlin, UI thread)"]
    A -->|commit| C
    C -->|mount transaction| D
    D -->|events| A
```

- **Python decides what the screen should be.** It runs your components, keeps their state, and
  compares each new element tree with the last one. The differences go to the core as one
  message, a commit.
- **The renderer core works out how to get there.** It checks the commit, computes every
  frame with the Yoga layout engine, drops containers that only affect layout, and queues the
  resulting list of view changes. It also runs
  [animations](../guides/motion.md) and [worklets](../guides/worklets.md).
- **The platform owns the views.** Swift and Kotlin create the widgets, set their properties
  and frames, draw text, scroll, and report what the user does.

Python never holds a `UIView` or an Android `View`. Every view has an integer **tag**, and
messages in both directions refer to views by tag.

## Follow one tap

Here's a counter. When you tap the button, the text changes from "Count: 0" to "Count: 1".

```python
import pythonnative as pn


@pn.component
def Counter() -> pn.Node:
    count, set_count = pn.use_state(0)
    return pn.Column(
        pn.Text(f"Count: {count}"),
        pn.Button("Add one", on_press=lambda: set_count(lambda n: n + 1)),
        style=pn.style(padding=16, gap=8),
    )
```

The column is tag 1, the text is tag 2, and the button is tag 3. The tap makes this trip:

```mermaid
sequenceDiagram
    participant UI as UI thread
    participant App as Application thread
    participant Core as Worker (core)
    UI->>App: event: on_press, tag 3
    Note over App: run the handler,<br/>render, compare
    App->>Core: commit: update tag 2
    Note over Core: check, lay out,<br/>queue the mount
    Core-->>App: accepted
    Note over App: run effects
    Core->>UI: mount: update tag 2
    Note over UI: set the label's text
```

1. **The button reports the press.** UIKit or Android calls the button's listener on the UI
   thread. The listener passes the tag, the event name `on_press`, and any arguments to the core,
   which stamps them with the revision that's on screen and queues the event for Python. The UI
   thread carries on without waiting.

2. **Python runs the handler.** The application thread looks up the `on_press` handler for tag 3
   and calls it. `set_count` doesn't render anything yet. It records the update and schedules a
   render, so several setters called in one handler produce one render.

3. **The component renders.** `Counter` runs again and returns a new tree. The
   [reconciler](reconciliation.md) compares it with the old one. The column and the button have
   the same props as before, apart from a new lambda, which stays in Python. Only the text
   differs, so the commit has one operation:

    ```json
    ["u", 2, {"text": "Count: 1"}, []]
    ```

    That's an update (`u`) to tag 2, with the changed props and an empty list of removed ones.

4. **The core accepts the commit.** On a worker thread, the core checks the operation against
   the `Text` contract, measures the new string, and [lays out](layout.md) the views it affects.
   It queues the view changes for the UI thread and tells Python that the commit is accepted.

5. **Effects run.** Python publishes refs and frames, then runs layout effects and passive
   effects. The label may not have changed on screen yet, but anything an effect sends to a view
   queues behind this commit, so it arrives in order.

6. **The UI thread mounts it.** On its next turn, the UI thread takes the queued transaction and
   the text [component manager](native-views.md) sets the label's text. That's the only view
   that's touched.

You can watch the same messages from a test: [Testing what the platform
mounts](../guides/testing.md#testing-what-the-platform-mounts) shows how.

## Why Python can be slow without freezing the app

The UI thread never waits for Python or for the core. While a render or a slow callback runs,
the app can still scroll, animate, track a gesture in a worklet, and accept typing. What has to
wait is everything that needs Python: handlers, state changes, and new screens.

That's also the reason blocking calls hurt. All of your components, handlers, effects, and
coroutines share one asyncio loop on the application thread, so a `time.sleep(2)` in a handler
delays every other callback by two seconds. Use `async` functions for I/O, and move CPU-heavy
work off the thread. [Async and data](../guides/async.md) shows both.

The threads and what each may wait for are listed in
[The native bridge](bridge.md#threads-and-the-deadlock-rule).

## The renderer core

The core is one C++ library, and every target runs the same source:

| Target | How the core gets there | What it mounts |
| --- | --- | --- |
| iOS app | Compiled by Xcode as the `PNCore` Swift package | UIKit views |
| Android app | Compiled by Gradle as `libpncore.so` | Android views |
| Browser preview | Shipped as WebAssembly | DOM elements |
| Your tests | The `pythonnative._core` extension in the wheel | Fake views you can inspect |

So a layout that passes a test is computed by the code that runs on a phone, and a prop the core
rejects on a phone is rejected in the test too. What differs is what the platform supplies: fonts,
control sizes, and system behavior. The browser and the test renderer don't have UIKit's text
metrics, so check those on a simulator, an emulator, or a device.

PythonNative's wheels for macOS, Linux, and Windows include a compiled extension. If you install
from a source distribution, you need a C++20 compiler.

## Starting up

1. The native app starts, and a background thread starts the embedded Python interpreter.
2. Python checks that the native library speaks the same protocol version and was compiled with
   the same component contracts. If not, startup stops and tells you to rebuild. This is what you
   see when you add a native plugin without running a new build.
3. Python imports your entry module.
4. The platform asks for the screen, and Python mounts your root component and commits it.

Debug builds also connect to `pn start` here, which is how [Fast Refresh](../guides/hot-reload.md)
gets new source into the app.

## What a build puts in the app

`pn build` compiles the framework's Swift or Kotlin and the core together with the native code of
each [capability](../guides/capabilities/index.md) you list under `[plugins].use` and each
[plugin](../guides/native-plugins.md) your packages contain. A capability you don't list isn't
compiled in, so an app without `camera` contains no reference to the camera APIs.

Your Python source, your packages, and CPython go in next to it. Because the native part is
compiled, changing it always takes a new build, while a change to Python code doesn't.

## Runtime limits

- **A render can't be paused partway through a component.** Transitions give way to user input
  [between components](reconciliation.md#transitions-and-preemption), but one long component
  body runs to the end. Move expensive work out of rendering.
- **Shared layout doesn't mean identical pixels.** iOS and Android use different fonts and
  control sizes, so text can wrap differently.
- **One app is one tree.** Navigation, modals, and portals all belong to a single
  component tree, which is why context and stores work across them. The host doesn't mount several
  independent PythonNative trees in one app.
- **A mount that fails isn't repaired in place.** The app remounts instead. See
  [When a commit fails](bridge.md#when-a-commit-fails).

## Source map

All paths are under `src/pythonnative` in the
[repository](https://github.com/pythonnative/pythonnative).

| Area | Location |
| --- | --- |
| Components, hooks, and the application loop | `component.py`, `element.py`, `hooks.py`, `runtime.py` |
| Styles, themes, and stores | `style.py`, `theme.py`, `store.py` |
| Reconciler | `reconciler/`, `mutations.py`, `events.py` |
| Bridge | `bridge/`, `native_views/bridge_backend.py` |
| Renderer core | `native/core/` (its C API is `native/core/include/pn_core.h`) |
| Swift and Kotlin runtimes | `native/ios/`, `native/android/` |
| Browser preview | `preview.py`, `bridge/web.py`, `devserver/static/` |
| Navigation and lists | `navigation/`, `components/lists.py` |
| Motion | `motion/`, and `motion_*.cpp` in the core |
| Device modules | `native_modules/` |
| Component contracts, code generation, and plugins | `sdk/`, `project/plugins.py` |
| Builds and the command line | `project/`, `cli/` |
| Testing library | `testing/` |

## Next steps

- [Reconciliation](reconciliation.md) explains step 3: how Python finds what changed, and why
  keys matter.
- [Layout engine](layout.md) explains step 4: where frames come from, and which views are never
  created.
- [Native views](native-views.md) explains step 6: what a component manager does with a mount.
- [The native bridge](bridge.md) is the reference for threads and message formats.
