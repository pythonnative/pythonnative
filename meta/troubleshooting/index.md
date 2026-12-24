# Troubleshooting

Find the message or symptom you're seeing. Your browser's search works well on this page, because
the headings and code blocks quote errors word for word.

If something won't build or run on a device, start with `pn doctor`. It checks your tools and your
`pythonnative.toml`, and says how to fix what it finds.

## Setup and the `pn` command

### `pn: command not found`

The environment you installed PythonNative in isn't active in this terminal. Activate it:

```bash
source .venv/bin/activate
```

On Windows, run `.venv\Scripts\activate`. To check whether PythonNative is installed at all, run
`python -m pythonnative.cli.pn --version`.

### `Error: no app/ directory in ...`

You're not in a project's directory. Change to the one that contains `pythonnative.toml`, or create a
project with `pn init my_app`.

### `Refusing to overwrite existing non-empty directory: my_app/`

`pn init` doesn't replace files unless you ask it to. Choose another name, or add `--force` to write
the project's files over the ones that are there. The same goes for `Refusing to overwrite
existing: app/, ...`.

### `Invalid project name: 'MyApp'`

A project's name can contain lowercase letters, digits, `-`, and `_`, and starts with a letter. The
error suggests one that works. The name that users see is separate: set `display_name` in
`pythonnative.toml`.

`Refusing to treat a path as a project name` means that the name contains a slash. Change to the
parent directory first, and pass only the name.

### A setting in `pythonnative.toml` has no effect

- Check the key's spelling and its table against [Configuration](../guides/configuration.md).
  Unknown keys are ignored without a message.
- Restart `pn start`, and run `pn run` again.
- If you replaced the icon or the splash image at the same path, run `pn run` with `--rebuild`.

### `Unknown permission(s): camara.`

The error lists the names you can use. For an Android permission that isn't one of them, use
[`[android].permissions`](../guides/permissions.md#add-an-android-permission-that-isnt-in-the-catalog).

### `Do not list 'pythonnative' in [requirements].packages`

Remove it from the list. The app always includes the version you have installed.

## Connecting to `pn start`

### `Error: could not start the dev server: ... address already in use`

Another `pn start` is running, perhaps in a terminal you forgot. Quit it, or pick another port with
`pn start --port 9000`. `pn go` and `pn run` need the same `--port`.

### `This dev server needs its token` or `Forbidden: wrong dev token`

You opened an address without the [dev token](../guides/dev-workflow.md#the-dev-token), or with an old
one. Use the address that `pn start` printed, which ends in `?token=...`, or press ++w++ for the
preview and ++j++ for DevTools. In a script, send the token in an `X-PN-Token` header.

### The app doesn't connect

If the app runs but the `pn start` terminal doesn't say `[pn] ios ... connected`:

- **On a phone,** check that it's on the same network as your computer, and that a firewall doesn't
  block port 8765. Guest and office networks often keep devices apart; a phone's hotspot is a quick
  way to rule that out.
- **On an iPhone,** check that the app is allowed under **Settings > Privacy & Security > Local
  Network**.
- **If you ran `pn run` before `pn start`,** the app has no server to look for. `pn run` says so:

    ```text
    Note: no dev server on port 8765. Run 'pn start' in another terminal and relaunch, or the app will run its bundled sources without Fast Refresh.
    ```

    Leave `pn start` running and run `pn run` again.

- **If the log says `refused the connection: the link is missing the dev token or carries an old
  one`,** scan the QR code again, or run `pn go` or `pn run` again.

### `can't run this project`

The versions or the native code don't match. The device shows the reason, and the command that fixes
it:

| Reason | Fix |
| --- | --- |
| `PythonNative Go X can't run a project that uses PythonNative Y` | `pn go ios` or `pn go android`, which installs the matching version |
| `This development build contains PythonNative X, but the project uses Y` | `pn run` with `--rebuild` |
| `The project's native plugins changed since this build` | `pn run` |
| `This build doesn't include X from [plugins].use` | `pn run` |
| `PythonNative Go doesn't include push`, or the project adds native code or packages with compiled code | Use [your own build](../guides/dev-workflow.md#go-or-your-own-build), with `pn run` |

### `[pn] can't sync X: install it in this environment`

`pn start` sends packages from its own environment to your devices, and this one isn't there. Install
it with `pip`, and restart `pn start`.

## Browser preview

### The page says "Waiting for `pn start`"

- **It ran before.** `pn start` has stopped, or you opened the preview in another tab, which takes
  over. Start the server again, or reload the tab you want to use.
- **You opened a bookmark.** The page may not have the dev token. Press ++w++ in the `pn start`
  terminal.

### The page is blank, or shows an import error

Something failed while importing `app/main.py`. Open the page's console with ++grave++ or look at the
terminal for the traceback. If it's a `ModuleNotFoundError` for a package, install it in the
environment that runs `pn start`.

After you fix the code, press ++shift+r++. A save alone doesn't recover from an error at startup.

### The preview shows old code

If you saved while the page was closed, it can come back with the version from before. Save again, or
choose **Reload** in the [dev menu](../guides/devtools.md#the-dev-menu).

## Fast Refresh

### Nothing happens when I save

Look at the `pn start` terminal while you save:

- **It prints nothing.** The file isn't under `app/`, or `pn start` is running in another project.
- **It prints `[pn] changed: ...`, but the app stays the same.** The app isn't
  [connected](#the-app-doesnt-connect), or it's a release build, which never updates.
- **It prints `[pn] reload failed:`.** The file has an error, shown below that line and in the app.

### My app starts over each time I save

Some edits [reset state](../guides/hot-reload.md#know-when-state-is-kept). Changing a class is the
usual one, and that includes a `Styles` class.

### `... which doesn't match its annotation Trail`

If the warning names the right class and appears after a save, the value was created before the save,
by the previous version of the class. Reload the app. If it appears right after a start, the prop
really has the wrong type.

## Errors in components

### `use_state must be called inside a @component function`

A hook ran where no component was rendering: at the top of a module, in a function without
`@pn.component`, or in an event handler. Call it at the top of a component, and use the value in the
handler. [`pn lint`](../guides/linting.md#pn102-hooks-only-run-in-components-and-custom-hooks) finds
these.

### `HookOrderError: ... rendered fewer hooks than the previous render`

A hook runs in some renders and not in others, usually because it's after an early `return` or inside
an `if`. Move it above them. The error can also say `rendered more hooks`, or that a component
`called 'use_ref' at position 2, but the previous render called 'use_state' there`. See
[PN101](../guides/linting.md#pn101-hooks-must-run-unconditionally).

### `RuntimeError: Too many re-renders`

The component changes its own state each time it renders, so it never settles. Look for an effect
that sets state and has no dependency list, or a setter that's called instead of passed, as in
`on_press=set_count(1)`. Write `on_press=lambda: set_count(1)`.

### `Row() got key=...; components don't take a key prop`

Set the key on the element that your component returns:
`Row(item).with_key(item.id)`.

### `CommitError: ... unknown View prop backgroud_color`

A style key is misspelled. The warning just before the error suggests the right one: `Did you mean
'background_color'?` Styles written with [`pn.style`][pythonnative.style.style] are checked by your editor
and `mypy`.

### `Ignoring non-Element child 1 (int) under Column`

Something that isn't a component was passed as a child, often from an expression such as
`len(items) and pn.Text("...")`, which is `0` for an empty list. Write
`pn.Text("...") if items else None`. To show a number, use `pn.Text(str(count))`.

### `use_navigation() was called outside a navigator`

The component isn't rendered by a screen of a navigator. Pass it what it needs as a prop, such as an
`on_open` function, or move the call to the screen. See [Navigation](../guides/navigation.md).

### Rows keep the wrong state when a list changes

Without keys, PythonNative matches rows by position, so state stays in place when an item is
inserted or removed. Give each row a key from its data; see
[Keys](../concepts/reconciliation.md#keyed-children).

### An effect or callback uses an old value

It captured the value from an earlier render. Add the value to its dependency list;
[PN103](../guides/linting.md#pn103-dependency-lists-must-be-complete) finds the ones you missed.

### `breakpoint() at ... was skipped: no debugger is attached`

Start **PythonNative: Attach** in VS Code before that line runs. If the debugger can't connect, check
the `pn start` output for `[pn] debugger proxy disabled`, which means another program uses port 5678.
See [Debugging](../guides/debugging.md).

## Capabilities and permissions

### `the 'camera' capability isn't in this build`

The full error is a `NativeModuleError` with the code `plugin_not_enabled`. Importing a capability
isn't enough: its native code has to be in the app. Add it, then run `pn run` again:

```toml
[plugins]
use = ["camera"]
```

`Permissions.request` raises the same error for a permission that
[no capability in the build handles](../guides/permissions.md#permission-providers).

### `Plugin 'camera' needs 'camera' declared under [permissions]`

Declare the permission with the reason that users will see:

```toml
[permissions]
camera = "Take photos of the trails you hike."
```

### `Plugin 'push' requires 'notifications': add it to [plugins].use`

List both: `use = ["notifications", "push"]`.

### `Permissions.request` always answers `"undetermined"`

That's the answer in the browser preview and in tests, where there's no prompt. Try it on a simulator
or a phone.

### The permission prompt doesn't appear

The user has already answered it. `Permissions.request` returns `"blocked"` when only the Settings app
can change that. To be asked again while you test, delete the app and install it again.

## Packages

### `No matching distribution found for ...` from `pn deps` or a build

There's no build of that package for the platform named above the message, or none for your version of
Python. [PyPI packages](../guides/pypi-packages.md) explains the options, such as an older version or
a package that's written in Python only.

### `Multiple top-level packages discovered in a flat-layout`

`pip install -e .` can't tell which directories of your project to install, because there's now
another one beside `app/`, such as `assets/`. Name it in `pyproject.toml`:

```toml
[tool.setuptools]
packages = ["app"]
```

## Android

### `'adb' not found on PATH`

Install the Android platform tools in Android Studio's SDK Manager, and add them to your `PATH`. On a
Mac:

```bash
export ANDROID_HOME="$HOME/Library/Android/sdk"
export PATH="$PATH:$ANDROID_HOME/platform-tools"
```

On Linux, the SDK is in `~/Android/Sdk`.

### `No Android device or emulator is available`

Create an emulator in Android Studio's **Device Manager**. For a phone, turn on USB debugging and
accept the prompt on its screen; `pn devices android` then lists it.

### Gradle complains about Java

The build needs a JDK from 17 to 23. Point `JAVA_HOME` at one. On a Mac:

```bash
export JAVA_HOME=$(/usr/libexec/java_home -v 17)
```

### `Gradle build failed`

The cause is in Gradle's own output, above that line. If it mentions the SDK, NDK, or CMake, install
the versions in [Set up your computer](../guides/android.md#set-up-your-computer).

### `INSTALL_FAILED_UPDATE_INCOMPATIBLE`

The device has a copy of your app that was signed with another key, such as a release build or one
from another computer. Remove it, which also deletes its data:

```bash
adb uninstall "$(pn app-id android)"
```

## iOS

### `xcodebuild` isn't found, or `pn doctor` doesn't find Xcode

Install Xcode from the App Store; the command-line tools alone aren't enough. If it's installed,
select it:

```bash
sudo xcode-select --switch /Applications/Xcode.app
```

### `No available iOS Simulators found`

Open **Xcode > Settings > Components**, and install an iOS Simulator.

### The build for an iPhone fails to sign

Set `[ios].development_team`, and sign in to that team's account in Xcode's settings. The phone needs
[Developer Mode](../guides/ios.md#run-on-an-iphone), too.

### `SHA256 mismatch for Python-Apple-support tarball`

The download of Python for iOS doesn't match what your version of PythonNative expects. Run the
command again in case the download was damaged. If it fails again, upgrade PythonNative.

## Release builds

`pn run ios --release` and `pn run android --release` run the release version on a simulator or an
emulator, which is the quickest way to reproduce a problem that only a release has.

### `ModuleNotFoundError: No module named 'pythonnative.testing'`

The app imports something that exists only for development. It also happens with `pythonnative.cli`,
`pythonnative.devclient`, and others. See
[What a release bundle leaves out](../guides/building-for-release.md#what-a-release-bundle-leaves-out).

### `Android release builds must be signed`

Create a keystore and name it under `[android.signing]`; see
[Sign the Android app](../guides/building-for-release.md#sign-the-android-app).

### `App Store validation requires an app icon` or `Store listings require an app icon`

Set `[assets].icon` to a 1024 by 1024 PNG.

### `Release builds need Pillow to generate the app icon`

Run `pip install 'pythonnative[build]'`.

### `Release dependencies need pn.lock`

Run `pn deps --lock` and commit `pn.lock`. If the error says that `pn.lock doesn't match this app`,
you've changed `[requirements]` since; run it again.

### `Some worklets can't run on the UI thread:`

The build lists each [worklet](../guides/worklets.md) that uses Python it can't compile, with the
line. `pn lint` finds them without a build.

### `No Python 3.13 interpreter is installed to compile bytecode`

Your computer needs the version of Python that the app uses. Install it, for example with
`uv python install 3.13`.

### `LOAD segment isn't 16 KB aligned`

A package contains a library that was built without support for 16 KB memory pages, which Google Play
requires. Upgrade the package that the message names. Changing your own NDK doesn't help.

### `No .ipa found` or `No release .aab found`

`pn submit` uploads what `pn build` made, so run that first. For iOS, the build also needs
`export_method = "app-store"`. A build with `--allow-unsigned` can't be uploaded.

### The app shows "Try again" in place of a screen

An error reached the top of the app. Send errors to your own service with
[`pn.set_error_handler`][pythonnative.set_error_handler], and decide what users see with an
[error boundary](../guides/error-boundaries.md).

## Tests

### `RuntimeError: No view backend is available off device`

Something rendered without [`render`][pythonnative.testing.render]. Use it in tests. To see an app on
your computer, use `pn preview` rather than running `app/main.py`.

### `get_by_text('Save'): no matches`

The error prints the screen under this line. If the text is there but longer, pass `exact=False`. If
it appears after some async work, use `find_by_text`. If it's on a screen that's covered by another,
pass `hidden=True`. See [Testing](../guides/testing.md#find-whats-on-the-screen).

## Next steps

- [FAQ](faq.md): what PythonNative can and can't do.
- [GitHub issues](https://github.com/pythonnative/pythonnative/issues): search for your error, or
  report one with the output of `pn doctor`.
