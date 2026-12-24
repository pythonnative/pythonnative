# Frequently asked questions

Short answers about what PythonNative is, what it can do, and what it can't do yet. For an error
message, see [Troubleshooting](troubleshooting.md).

## About PythonNative

### Are the widgets really native?

Yes. On iOS, `pn.Text` is a `UILabel` and `pn.Button` is a `UIButton`. On Android they're a
`TextView` and a `Button`. Scrolling, text selection, and the keyboard are the system's own.

Your Python code describes the screen, and Swift and Kotlin code included in the app creates and
updates the widgets. [Architecture](../concepts/architecture.md) follows an update from one end to
the other.

### Is it ready for production?

It's pre-alpha, and the API still changes between releases. Pin the version you build with, and read
the [changelog](changelog.md) before you upgrade.

Release builds are made and run in CI on every change, but uploading to the App Store and Google Play
has only been tested against stand-ins for their servers. If you're planning a launch, try
TestFlight and a Google Play internal track early.

### How does it compare with other Python app frameworks?

- **Toga, from BeeWare,** also uses native widgets, and covers desktop as well as mobile. You create
  widget objects and change them yourself. In PythonNative you describe what the screen should show
  for the current state, and the framework makes the changes.
- **Briefcase, from BeeWare,** packages Python apps and doesn't include widgets. In PythonNative
  the `pn` command does that job.
- **Kivy** draws its own widgets, so an app looks the same everywhere and doesn't look like the
  platform it's on.
- **React Native** has the same component model in JavaScript. See
  [Coming from React Native](../concepts/coming-from-react-native.md).

### Which versions of Python, iOS, and Android does it need?

Python 3.13 or newer on your computer, iOS 13 or newer, and Android 7 (API level 24) or newer. The
app carries its own Python, so there's nothing for your users to install.

### What does it cost?

Nothing. PythonNative is open source under the MIT license.

## Building apps

### Do I need a Mac?

Only for iOS. Apple's tools run on macOS, so building for an iPhone or the iOS Simulator needs a Mac
with Xcode. The browser preview and Android builds work without one.

### Can I use any Python package?

Packages written entirely in Python install on both platforms, though ones that start subprocesses or
open desktop windows won't be useful on a phone. Packages with compiled code need a wheel for iOS
or Android. NumPy, Pillow, and `cryptography` have both. At the last check, pandas and lxml had
Android wheels but none for iOS.

Run `pn deps` to see what your requirements resolve to on each platform before you build.
[PyPI packages](../guides/pypi-packages.md#compatibility-matrix) has a table of tested packages.

### Can I use the camera, location, or push notifications?

Yes. They're [capabilities](../guides/capabilities/index.md) that you turn on in
`pythonnative.toml`. An app that doesn't list the camera contains no camera code, which keeps its
permissions and its store review simple.

### What if I need something native that isn't included?

Write it in Swift and Kotlin, and call it from Python. A
[native module](../guides/native-modules.md) wraps a device feature, and a
[custom component](../guides/custom-native-components.md) wraps a view. To share either one between
apps, package it as a [plugin](../guides/native-plugins.md).

### Can I write code for only one platform?

Yes. Check [`pn.Platform`][pythonnative.Platform]:

```python
import pythonnative as pn

corner_radius = pn.Platform.select({"ios": 14, "android": 4, "default": 8})

if pn.Platform.OS == "android":
    ...
```

In the [browser preview](../guides/browser-preview.md), `pn.Platform.OS` is `"web"`.

### Can I ship the same app to the web or the desktop?

No. The browser preview runs your real app, but it's a development tool: device features are
simulated, and there's no way to package it as a website. There are no desktop builds either.

### Is Python fast enough for this?

For most screens, yes, because Python only runs when something changes. Native code handles scrolling,
drawing, and layout. Animations and [worklets](../guides/worklets.md) run on the UI thread without
waiting for the rest of your Python code.

Long computations and blocking calls do hold up your handlers and renders.
[Async and data](../guides/async.md#keep-slow-code-off-the-event-loop) shows how to keep them out of
the way, and [profiling](../guides/dev-workflow.md#profiling) helps you find them.

### How do I share data between screens?

Pass an ID as a screen parameter for what one screen should show, and keep shared data in a
[`Store`][pythonnative.Store]. [Managing state](../guides/state.md) helps you choose.

### Why does everything use functions instead of classes?

A component is a description of the screen for some props and state, and a function says that
directly. State lives in [hooks](../concepts/hooks.md), and since a hook is a function too, you can
move shared behavior into your own. Use classes freely for your data.

## Getting help

### Where do I report a bug or ask for a feature?

Open a [GitHub issue](https://github.com/pythonnative/pythonnative/issues). For a bug, include the
output of `pn --version`, the platform, and the smallest component that shows it. Small fixes are
welcome as pull requests without an issue first; see [Contributing](contributing.md).

## Next steps

- [Get started](../getting-started.md): install PythonNative and run an app in your browser.
- [Mental model](../concepts/mental-model.md): how state, components, and native views fit together.
- [Troubleshooting](troubleshooting.md): fixes for specific errors.
