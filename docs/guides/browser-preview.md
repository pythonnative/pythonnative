# Browser preview

`pn preview` runs your app in a browser tab, in a phone frame, and updates it when you save. It
needs no simulator, no Xcode, and no Android SDK.

```bash
pn preview
```

![The browser preview: a toolbar above an iPhone frame that runs a hiking app](../assets/guides/browser-preview-light.webp#only-light)
![The browser preview in dark mode: a toolbar above an iPhone frame that runs a hiking app](../assets/guides/browser-preview-dark.webp#only-dark)

Your code runs in the `pn preview` process with your computer's Python, so everything it imports
has to be installed there. The page lays out the app with the same engine that the iOS and Android
apps use, and draws it with HTML elements in place of native ones.

`pn preview` is [`pn start`](dev-workflow.md) plus a browser tab. Phones and simulators can
connect to it at the same time.

## Change the device

The toolbar switches what the app sees while it runs:

| Control | Shortcut | What it does |
| --- | --- | --- |
| Device menu | | Choose an iPhone, iPad, Pixel, or *Fill window*. The app gets that device's size and safe areas. |
| **Rotate** | ++r++ | Turn the device on its side. |
| **Dark** or **Light** | ++d++ | Switch the color scheme. |
| **Back** | ++esc++ | Go back, as Android's system back does. |
| **Reload app** | ++shift+r++ | Mount the app again with fresh state. |
| **Console** | ++grave++ | Show the app's output and errors in the page. |
| **Dev menu** | ++cmd+d++ or ++ctrl+d++ | Open the [dev menu](devtools.md#the-dev-menu). |
| **DevTools** | | Open [DevTools](devtools.md#devtools) in a new tab. |

Hooks such as [`use_window_dimensions`][pythonnative.use_window_dimensions],
[`use_safe_area_insets`][pythonnative.use_safe_area_insets], and
[`use_color_scheme`][pythonnative.use_color_scheme] follow the toolbar, so you can check a layout
on several devices without remounting it. The page remembers your choices.

The app is drawn at its real size in points and scaled down to fit a small window. The toolbar
shows the scale.

## Know what's the same as on a phone

These come from shared code, so what works in the preview works on a device:

- layout: flex, wrapping, percentages, absolute positions, and safe areas
- state, effects, context, stores, and error boundaries
- navigation state, params, and screen options
- [motion](motion.md) values, springs, and worklets
- list virtualization
- network requests, timers, and other async work

Expect these to differ:

- **Text.** The page uses your browser's system font, so lines can break in different places than
  with San Francisco or Roboto.
- **Controls.** `Switch`, `Slider`, `Picker`, `DatePicker`, and alerts are HTML versions of the
  native ones. A `Switch` can sit too low in its row, and one inside a `Pressable` doesn't respond.
- **Gestures.** You have one pointer, a mouse or trackpad, so pinches and rotations have to be
  tried on a device. iOS also uses its own gesture recognizers.
- **`WebView`.** It's an `<iframe>`, and many sites refuse to load in one.
- **Speed.** It says nothing about how fast the app is on a phone.
- **Permissions.** `pn.Permissions` answers `"undetermined"`, because there's no prompt to show.

A component that has no browser version shows a labeled box of the right size.

`AsyncStorage` and other saved data go in your project's `build/preview/storage` directory, so
they survive a restart. `pn clean` deletes them along with the builds.

### Device features and plugins { #plugins-in-the-preview }

Some [capabilities](capabilities/index.md) work in the preview through the browser's own APIs:

| Capability | In the preview |
| --- | --- |
| `audio` | Plays and records with the browser |
| `camera` | Uses the computer's webcam |
| `location` | Uses the browser's location |
| `maps` | Draws markers and lines in their relative places, with no map behind them |
| `pickers` | Opens the browser's file picker |
| `sensors` | Reports every sensor as unavailable on a computer |
| `video` | Plays with the browser |

The browser asks for access to the webcam, microphone, and location itself, and allows it only on
`localhost`, not at the LAN address. `notifications`, `biometrics`, and `push` do nothing in the
preview; their calls answer as if the feature were missing. `purchases` uses a
[fake store](capabilities/purchases.md), and `background` tasks run only when you call `run_now`.

Your own native plugin can include a browser version too. Declare a `web` entry in its manifest:

```json
{
  "name": "my_badge",
  "web": {"entry": "web/index.js"}
}
```

The entry is a JavaScript module that exports `components`, which maps element types to subclasses
of `ViewManager` from `/static/renderer.js`, and `modules(host)`, which returns implementations of
the plugin's native modules. If it implements a module, pass `browser=True` to `plugin_module` in
Python; otherwise, calls go to the Python fallback. The
[first-party capabilities](https://github.com/pythonnative/pythonnative/tree/main/src/pythonnative)
are examples. See [Native plugins](native-plugins.md) for the rest of the manifest.

## Run different code in the preview

[`Platform.OS`][pythonnative.Platform] is `"web"` in the preview:

```python
import pythonnative as pn


@pn.component
def ScanButton() -> pn.Node:
    hint = pn.Platform.select(
        {
            "web": "Scanning works on a phone",
            "default": "Point the camera at a code",
        }
    )
    return pn.Column(
        pn.Button("Scan", disabled=pn.Platform.OS == "web"),
        pn.Text(hint),
    )
```

In [`Platform.select`][pythonnative.Platform], the `"native"` key matches iOS and Android but not
the preview.

## Share the preview

One tab runs the app at a time, and the newest tab takes over. An older tab stops updating and
shows "Waiting for `pn start`" until you reload it.

Other devices on your network can open the LAN address that `pn start` prints. It includes your
[dev token](dev-workflow.md#the-dev-token), so give it only to people you'd give your source code
to. Use `--host 127.0.0.1` to turn that off.

If you close the tab, save a change, and open the preview again, it can show the code from before
the save. Save once more, or choose **Reload** in the dev menu.

## Next steps

- [Fast Refresh](hot-reload.md): which edits keep state and which reset it.
- [DevTools](devtools.md#devtools): inspect the components on the page.
- [Accessibility and platform code](platform-accessibility.md): adapt to iOS and Android.
- [Troubleshooting](../meta/troubleshooting.md#browser-preview): fixes for a preview that's blank
  or waiting.
