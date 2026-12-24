# The native bridge

The bridge is everything that passes between Python, the
[renderer core](architecture.md#the-renderer-core), and the platform. This page is the reference
for it: which thread does what, and what each message looks like. It's written for people who work
on PythonNative itself, write native code against it, or read a trace. For the overall picture,
read [Architecture](architecture.md) first.

```mermaid
flowchart TB
    P[Python]
    C[Renderer core]
    U[UI thread]
    P -->|commits, commands, motion requests| C
    C -->|mount transactions, motion writes| U
    U -->|view events, sizes| C
    C -->|events, frames, results| P
    P <-->|module calls and events| U
```

Python calls the core through a C API, `native/core/include/pn_core.h`, using `ctypes`. The
Swift, Kotlin, and JavaScript runtimes call the same API. The current protocol version is 8.
Native module calls skip the core's tree and go straight to the platform.

## Threads and the deadlock rule

| Thread | What it does | What it may wait for |
| --- | --- | --- |
| Application thread | Runs all your Python code. Sends commands, motion requests, and module calls | The core's lock, and the UI thread during a module call |
| Commit worker | Runs `pn_core_commit` with Python's GIL released | The core's lock, and the UI thread to measure a control |
| Core worker | Lays out again after a native size change (`pn_core_work`) | The core's lock, and the UI thread to measure a control |
| Events thread | Hands messages from native code to Python's event loop | Nothing on the native side |
| UI thread | Mounts transactions, reports events, and runs worklets and animations | Nothing |

One rule keeps this free of deadlocks: **the UI thread never waits for another thread, and never
takes the core's commit lock.** It takes finished transactions from a queue and leaves requests in
another. Because it never waits, any other thread can safely wait for it.

Follow the same rule in native code you write. Don't block the UI thread on a result from Python.
Send an event, and let Python call you back.

Two parts of the table have practical consequences:

- **Module calls run on the UI thread.** The application thread waits until the method returns, or
  until it says that the result will come later. Do slow work on another queue, and settle the
  promise from there.
- **Messages from native code are queued.** They arrive in order, even those sent before Python has
  finished starting. Scroll positions and gesture updates are the exception: when several are
  waiting for the same view, Python sees only the latest.

## The life of a commit

1. The reconciler collects its operations, and the backend serializes them into one JSON envelope.
2. The commit worker calls `pn_core_commit`. The core checks every operation, applies them to the
   shadow tree, lays out, decides which views to flatten, and queues a mount transaction. It
   returns an acknowledgement without waiting for the mount.
3. Python sets refs, updates their frames, and runs effects.
4. The UI thread takes the transaction with `pn_core_mount_next`, applies it, and calls
   `pn_core_mount_finished`.

Effects therefore run after a commit is accepted, which can be before its views exist. Commands and
motion requests from an effect wait in the same queue as the mount, so they always find their view.

Python keeps running while a commit is on its way. State changes that arrive in the meantime are
collected for the next render, and events for the views in the commit are held until it's done.

## Commits

This is the first commit of a screen with a text and a button in a column:

```json
{
  "version": 8,
  "application": "c97b4328-47bb-4ac9-88fb-98022fcf5046",
  "surface": 1,
  "revision": 1,
  "ops": [
    ["c", 1, "Column", {"padding": 16, "gap": 8, "flex_direction": "column"}],
    ["c", 2, "Text", {"text": "Count: 0", "_pn_layout": true}],
    ["i", 1, 2, 0],
    ["c", 3, "Button", {"title": "Add one", "_pn_events": ["on_press"]}],
    ["i", 1, 3, 1]
  ],
  "layout": {"roots": [1], "width": 390.0, "height": 844.0, "selective": true}
}
```

There are four operations:

| Operation | Fields |
| --- | --- |
| `c`, create | tag, component name, props |
| `u`, update | tag, changed props, names of removed props |
| `i`, insert or move | parent tag, child tag, index |
| `d`, destroy | tag. Children are destroyed before their parent |

In an update, `null` is a value like any other. A prop that should go back to its default is named
in the list of removed props.

`application` is a new UUID each time the tree is mounted from scratch, and `revision` goes up by
one with each commit. `layout` lists the tags of the screen's roots and the space they have. Frames
never appear in a commit, because the core computes them. Python asks for the ones it needs by
setting `_pn_layout` on views with a ref or an `on_layout` handler. `selective: false`, which tests
use, returns all frames that changed.

The core answers:

```json
{
  "ok": true,
  "application": "c97b4328-47bb-4ac9-88fb-98022fcf5046",
  "surface": 1,
  "revision": 1,
  "metrics": {"validate_ns": 29847, "commit_ns": 279436, "operations": 7},
  "layout": {
    "application": "c97b4328-47bb-4ac9-88fb-98022fcf5046",
    "surface": 1,
    "revision": 1,
    "frames": [[2, 16.0, 16.0, 358.0, 16.0]],
    "metrics": {"layout_ns": 172857, "visited": 3, "views": 3}
  }
}
```

`operations` counts what was queued for the UI thread, frames included, so it differs from the
number of operations in the commit. A frame is `[tag, x, y, width, height]`, relative to the view's parent in the component tree. When
only the size of the screen changes, `pn_core_layout` returns the same `layout` object without a
commit.

## When a commit fails

There are two kinds of failure, and they're handled differently.

**The core rejects the commit.** Before changing anything, the core checks the whole envelope: the
protocol version, the exact next revision, that every tag exists, and that every prop matches the
component's contract. If anything is wrong, it changes nothing and says why:

```json
{
  "ok": false,
  "failed": false,
  "application": "c97b4328-47bb-4ac9-88fb-98022fcf5046",
  "surface": 1,
  "revision": 1,
  "error": "invalid op 0: invalid Text.text: 3",
  "op": 0
}
```

The screen stays as it was, and Python raises a
[`CommitError`][pythonnative.native_views.bridge_backend.CommitError]. These checks run in release
builds too.

**The UI thread can't mount a transaction.** By then some views may already have changed, so the
tree can't be trusted. The core marks the surface as failed, sends Python a `surface_failed`
message, and refuses further updates. The only way forward is to mount everything again under a new
`application` id. In development you see the error screen. In a release build the host remounts by
itself, once. If it fails again within a minute, it mounts a fallback screen with a retry button
instead of looping. Either way, [`pn.set_error_handler`][pythonnative.set_error_handler] receives
the error with the phase `"mount"`.

## Mount transactions

What the UI thread receives is a binary buffer. It's shorter than the commit that caused it when
the core [flattens](layout.md#view-flattening) views, and it contains frames. All numbers are
little-endian:

| Part | Encoding |
| --- | --- |
| Header | `u32` magic `PNMT`, `u16` format (1), `u16` reserved, `i64` surface, `i64` revision, `i64` transaction id, `u32` number of operations |
| `0` reset | Destroy every view on the surface |
| `1` create | `i64` tag, `str` component, `value` props |
| `2` update | `i64` tag, `u8` flags (1 means make a new widget), `value` changed props, `u32` count, `str` removed keys |
| `3` insert | `i64` parent, `i64` child, `u32` index |
| `5` delete | `i64` tag |
| `6` frame | `i64` tag, `f64` x, y, width, height |
| `7` command | `i64` tag, `str` name, `value` arguments, `i64` call id |
| `8` exit | `i64` tag, `u8` owner |

A `str` is a `u32` length in bytes followed by UTF-8. A `value` starts with a `u8` for its kind:
`0` null, `1` false, `2` true, `3` an `i64`, `4` an `f64`, `5` a `str`, `6` an array (a `u32`
count, then the values), and `7` an object (a `u32` count, then pairs of `str` and value).

Tags, parents, and indices refer to mounted views only, and frames are relative to the nearest
mounted ancestor. A layout change that starts on the native side produces a transaction with only
frames in it.

`exit` takes the place of `delete` for a view that animates out. The view stays where it is, stops
receiving touches, and isn't counted in the indices of later inserts. With owner 0, the core runs
the animation. With owner 1, the platform does, as when a screen slides away, and it calls
`pn_core_exit_finished` at the end. The core then sends the actual removal as a motion write.

[`decode_transaction`][pythonnative.bridge.core.decode_transaction] is the reference decoder.

## Messages to Python

Everything that comes back enters Python through
[`native_callback`][pythonnative.bridge.native_callback], with a kind, a tag, a name, and a JSON
payload:

| Kind | Sent when |
| --- | --- |
| `event` | A view reports something, such as a press or a text change |
| `layout` | Frames changed without a commit |
| `command` | A command finished |
| `motion` | An awaited animation ended, a worklet called `run_on_python`, or a worklet failed |
| `module` | A native module sent an event or settled a call |
| `host` | A screen was created, resized, resumed, or closed, or a surface failed |

### Events

A press on the button in the example sends this payload, along with tag 3 and the name `on_press`:

```json
{
  "application": "c97b4328-47bb-4ac9-88fb-98022fcf5046",
  "surface": 1,
  "revision": 1,
  "sequence": 1,
  "args": [],
  "edit_revision": 0
}
```

The core adds the revision that was on screen and a sequence number. Python uses them to drop an
event that no longer makes sense: one from an earlier mount, one for a view that's gone, or a
duplicate.

An event whose handler is a [worklet](../guides/worklets.md) runs in the core instead and isn't sent.

`edit_revision` is for text fields. Each edit gets a new number, and Python sends the latest one it
has seen back with a controlled `value`. If the user has typed more since then, the field ignores
the older value. That's how a controlled field stays responsive while Python is busy.

## Commands

`pn_core_command(surface, tag, name, arguments, call_id)` checks the arguments against the
component's contract and queues the command. It returns `{"ok": true, "queued": true}`, or an error
if the view is gone or was flattened. When the UI thread has run it, a `command` message brings
`{"call_id", "ok", "value"}`, and the future that the handle's method returned gets the value.

`pn_core_measure(surface, tag)` answers right away from the shadow tree, with the frame relative to
the parent and to the window. It works for flattened views too.

## Motion

Worklets, shared values, and animations run in the core on the UI thread. Python installs them with
`pn_core_motion` requests, which wait in the same queue as commits. A request has an `op`:

| `op` | Effect |
| --- | --- |
| `program` | Install a compiled worklet |
| `shared` | Define a shared value |
| `set`, `animate`, `cancel` | Change a shared value |
| `bind` | Attach a derived value, a reaction, a frame callback, an animated style, or an event handler |
| `release` | Forget shared values or bindings |
| `batch` | Several requests at once |

On each display frame the platform calls `pn_core_animation_frame`, which moves the animations
forward. It then calls `pn_core_take_writes` to get what changed. It does the same after each event
and each mount. The answer is a `u32` count followed by records:

| Record | Encoding |
| --- | --- |
| `0` prop | `i64` tag, `str` prop, `value`. A null goes back to the static value |
| `1` frame | `i64` tag, `f64` x, y, width, height |
| `2` remove | `u32` count, then `i64` tags to destroy, children first |

When an animated style changes a layout property, such as `width`, the core lays out again on its
worker, and the frames arrive as a mount transaction.

`pn_core_shared_elements` returns the pairs of views that two screens share by `shared_tag`, so the
platform can fly one to the other during a screen transition.

## Module calls

A [native module](../guides/native-modules.md) call sends a module name, a method name, and
`{"call_id": 7, "args": {...}}`. The platform checks the arguments against the module's contract,
and runs the method on the UI thread. There are three possible answers:

| Answer | Meaning |
| --- | --- |
| `{"ok": true, "value": ...}` | Done |
| `{"ok": false, "error": "...", "code": "..."}` | Failed. Python raises [`NativeModuleError`][pythonnative.sdk.NativeModuleError] |
| `{"pending": true}` | The result follows in a `module` message with the same `call_id` |

If the Python coroutine that's waiting is canceled, native code is told, and can stop the work.
Events that a module sends on its own have the form `{"event": "...", "payload": ...}`.

Any views that are queued are mounted before a module call runs, so a module can rely on the views
that Python has committed.

## Lists

A `FlatList` or `SectionList` sends its rows as a dataset, separately from the row components. The
dataset holds a key, a revision, and an estimated height for each row. The native list needs only
that to scroll, and it asks Python for the components of the rows it's about to show.

After the first full copy, a commit carries a patch in the list's `dataset` prop, with the revision
it applies to:

| Change | Payload |
| --- | --- |
| `reset` | A list of `[key, revision, extent, sticky]` rows. It must be the first change |
| `i` | Index, row |
| `u` | Row, replacing the one with the same key |
| `d` | Key |
| `m` | Key, new index |

Keys are unique, nonempty strings. The core keeps one copy of the dataset to check patches against
and another for the UI thread to read, so scrolling never waits for a commit.

## Contracts

A contract lists a component's props, events, and commands, or a module's methods, with their
types. PythonNative derives contracts from Python dataclasses and type annotations.
[`pn codegen`](../guides/native-contracts.md) turns them into Swift and Kotlin types.

At startup Python checks two things before anything is rendered: that the core has the same
protocol version, and that the native code was compiled with the same contracts, by comparing a
fingerprint. The contracts include those of the app's capabilities and plugins, so the fingerprint
differs from app to app. A mismatch stops the app with this message:

```text
Native component contracts changed. Rebuild the app with 'pn run'.
```

## The browser preview

In `pn preview`, the core runs in the page as WebAssembly, and the calls Python would make through
`ctypes` go over the dev server's WebSocket instead. The messages are the same. Python waits for
each answer, and the page never waits for Python.

A page has one thread, so what's separate on a device takes turns here. Text and controls are
measured in the middle of a commit, using the page's own fonts. Mounting happens in a microtask
after it, and animations run in `requestAnimationFrame`. A page that reloads starts with an empty
core, so Python sends the contracts again and mounts the app from the start.

See [Browser preview](../guides/browser-preview.md) for what the preview can and can't show.

## Trace the bridge

Set `PN_PROFILE` to record rendering, serialization, and the core's work for each commit.
[Profiling](../guides/dev-workflow.md#profiling) explains how to collect and open the trace. The
`validate_ns`, `commit_ns`, and `layout_ns` values from the acknowledgements show up in it as native
samples.

## Next steps

- [Native views](native-views.md): what happens to a mount transaction when it arrives.
- [Bridge API](../api/bridge.md): the Python classes that send and decode these messages.
- [Testing what the platform mounts](../guides/testing.md#testing-what-the-platform-mounts): read
  transactions, commands, and module calls in a test.
