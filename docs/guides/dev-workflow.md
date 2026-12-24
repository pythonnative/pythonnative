# Development workflow

Run `pn start` once and leave it running. Open your app in a browser tab, a simulator, an
emulator, or a phone, or in all of them at the same time. Every time you save a file, each one
updates in place and keeps its state.

```bash
pn start
```

```mermaid
flowchart LR
    E["Your editor<br/>saves app/*.py"] --> S["pn start"]
    S <--> P["Browser preview"]
    S <--> G["PythonNative Go<br/>or your own build"]
    S <--> D["DevTools"]
    V["VS Code debugger"] <--> S
```

`pn start` prints a QR code and four addresses: the browser preview, DevTools, the address phones
on your network use, and the debugger. `pn preview` is the same command, and also opens the
preview in your browser.

## Open the app

While `pn start` runs, press a key in its terminal:

| Key | Action |
| --- | --- |
| ++w++ | Open the browser preview |
| ++i++, ++a++ | Open the app on the iOS Simulator or an Android emulator |
| ++shift+i++, ++shift+a++ | The same, but always in a build of your own app |
| ++j++ | Open DevTools |
| ++r++ | Reload every connected app |
| ++m++ | Open the dev menu on every connected device |
| ++d++ | Show which app the debugger attaches to |
| ++c++ | Clear the terminal |
| ++question++ | List the keys |
| ++q++ | Quit |

The keys aren't available when the input isn't a terminal. Run `pn go ios`, `pn go android`,
`pn run ios`, or `pn run android` from another terminal instead. Windows doesn't have the keys either,
and of those commands, only `pn go android` works there.

On a phone, scan the QR code with the camera. The phone needs a client installed first and has to
be on the same network as your computer; see
[Put Go on a phone](devtools.md#physical-devices).

### Go or your own build

++i++ and ++a++ open your project in **PythonNative Go**, a prebuilt app that loads your Python
code from `pn start`, so nothing has to compile. If your project needs native code that Go doesn't
have, they build and install your own app instead. [What runs in Go](devtools.md#what-runs-in-go)
says when that happens.

`pn run` builds your own app: its name, icon, permissions, and native plugins. Apart from that, a
debug build behaves like Go. It connects to `pn start`, updates on save, and has the same dev menu.

### Which one to use

| You're working on | Use |
| --- | --- |
| Layout, state, navigation, and most components | [Browser preview](browser-preview.md) |
| Fonts, native controls, and how a gesture feels | Simulator, emulator, or phone |
| The camera, location, notifications, and other device features | Phone |
| Speed | Phone, with a [release build](building-for-release.md#try-the-release-build) for final numbers |
| The app's icon, permissions, deep links, and plugins | Your own build, with `pn run` |

## Save and see the change

Saving a `.py` file under `app/` updates every connected app in well under a second. The terminal
shows what was reloaded:

```text
[pn] changed: app/screens/home.py
[pn] Fast Refresh: app.screens.home, app, app.main (18 ms)
```

State survives most edits. [Fast Refresh](hot-reload.md) explains the ones that reset it. Images,
fonts, and other files under `app/` update too. Changes to `pythonnative.toml` need a restart of
`pn start`, and usually a rebuild.

## See logs and errors

`print()` output, warnings, and tracebacks from every connected app appear in the `pn start`
terminal, marked with the device they came from. [DevTools](devtools.md#devtools) shows the same
lines with filters, along with the component tree and network requests.

An error in a render, an effect, or an event handler shows an
[error screen](devtools.md#the-development-error-screen) on the device, with the line that failed.
Fix the code and save to dismiss it.

For the platform's own logs, such as a native crash, run `pn logs android` or `pn logs ios`.

## When native rebuilds happen

`pn run` compiles your app with Gradle or Xcode the first time. After that, it reinstalls the last
build and starts it in seconds, unless something native changed:

- `pythonnative.toml`, which holds your permissions, plugins, packages, and app ID
- `pn.lock`
- a plugin directory listed in `[plugins].paths`
- the version of `pythonnative` you have installed
- the target: iOS or Android, simulator or device, debug or release

Python code never triggers a rebuild, because it's sent by `pn start`. That's also why `pn run`
always builds when no dev server is running: the code has to go into the app itself, and the app
won't update on save.

!!! note "A new icon needs `--rebuild`"
    `pn run` notices when you change the path in `[assets]`, but not when you replace the image
    file at that path. Run `pn run ios --rebuild` or `pn run android --rebuild` after you do.

`pn run <platform> --rebuild` always compiles. `pn clean` deletes the `build/` directory.

## Add a Python package

List the package in [`pythonnative.toml`](configuration.md#requirements), install it in the
environment that `pn start` runs in, and restart `pn start`:

```toml
[requirements]
packages = ["humanize"]
```

```bash
pip install humanize
```

The browser preview imports the installed copy, and `pn start` sends pure-Python packages to
connected devices. A package with compiled extensions, such as `numpy`, has to be built into your
own app with `pn run`. See [PyPI packages](pypi-packages.md).

## Change the entry point, port, or address

```bash
pn start app.screens.settings     # mount the App component from another module
pn start --port 9000
pn start --host 127.0.0.1         # refuse connections from other devices
```

`pn go` and `pn run` look for the dev server on port 8765, so give them the same `--port`. The
[CLI reference](../api/cli.md) lists every flag.

## The dev token

The dev server hands out your app's source code, so it answers only clients that know your **dev
token**. The addresses and the QR code that `pn start` prints include it, which means you rarely
have to think about it. Keep those addresses to your own devices: anyone on your network who has
one can read your code and, through DevTools, run code in your app.

The token is created the first time you run `pn start` and stored in `~/.pythonnative/dev-token`.
It stays the same between runs, so apps you've installed keep connecting. To replace it, stop
`pn start`, delete that file, and start again. Then scan the new QR code on each device and open
the new preview address.

Scripts can send the token in a header:

```bash
curl -H "X-PN-Token: $(cat ~/.pythonnative/dev-token)" localhost:8765/status
```

Set `PN_DEV_TOKEN` to use a token of your own, or `PN_DEV_TOKEN_FILE` to store it elsewhere. Both
have to be set the same way for `pn start`, `pn go`, and `pn run`.

## Profiling

For a quick look at what's slow, open **Performance** in [DevTools](devtools.md#performance). It
charts render and commit times while you use the app, and **Record trace** saves a trace of the
selected app that you can open in [Perfetto](https://ui.perfetto.dev).

To record the browser preview from startup, name a file in `PN_PROFILE`. The trace is written when
you quit:

```bash
PN_PROFILE=trace.json pn preview
```

To measure one piece of work in a script or a test, use
[`Profiler`][pythonnative.profiling.Profiler]:

```python
import pythonnative as pn
from pythonnative.profiling import Profiler
from pythonnative.testing import render


@pn.component
def Squares() -> pn.Node:
    return pn.Column(*[pn.Text(str(n * n)) for n in range(500)])


with Profiler() as profiler:
    render(Squares()).unmount()

print(profiler.summary())
profiler.export("trace.json")
```

Traces cover PythonNative's work: rendering, preparing commits, layout, and mounting. Timings from
a computer show which component is expensive, not how it feels on a phone. For native frames and
scrolling, use Instruments on iOS and the profiler in Android Studio.

## Next steps

- [Browser preview](browser-preview.md): the toolbar, and what differs from a phone.
- [Fast Refresh](hot-reload.md): which edits keep state and which reset it.
- [Go and DevTools](devtools.md): connect a phone, inspect components, and watch requests.
- [Debugging](debugging.md): set breakpoints in code that runs on a device.
