# Command line

The `pn` command creates, runs, checks, and builds apps. Run it from your
project's folder, the one with `pythonnative.toml` in it. `pn <command> --help`
prints the options listed here, and `pn --version` prints the installed version.

## Create a project

### pn init

```cli
init
```

Creates an app folder, `pythonnative.toml`, a test, editor and debugger settings,
and a CI workflow. With a name, everything goes in a new folder called that.
Without one, it uses the current folder. See
[Getting started](../getting-started.md).

### pn doctor

```cli
doctor
```

Checks that this machine can build your app, and that `pythonnative.toml` is
valid. It exits with a nonzero status when something would block a build, so it's a
good first step in CI.

### pn deps

```cli
deps
```

Finds the wheel that each PyPI requirement would use on every kind of device,
without installing anything. See [PyPI packages](../guides/pypi-packages.md).

## Develop

### pn start

```cli
start
```

Serves your project to phones, simulators, and the browser, and sends every save
to all of them. See [Development workflow](../guides/dev-workflow.md). While it runs,
these keys work in its terminal:

| Key | What it does |
| --- | --- |
| ++i++, ++a++, ++w++ | Open the app on iOS, on Android, or in the browser |
| ++shift+i++, ++shift+a++ | Build and run your own development app |
| ++j++ | Open DevTools |
| ++r++ | Reload every connected app |
| ++m++ | Open the dev menu on every device |
| ++d++ | Show how to attach a debugger |
| ++c++ | Clear the terminal |
| ++question++ | Show these commands |
| ++q++ | Quit |

### pn preview

```cli
preview
```

Does what `pn start` does, and opens the
[browser preview](../guides/browser-preview.md) too.

### pn go

```cli
go
```

Installs [PythonNative Go](../guides/devtools.md#pythonnative-go), an app that's
already built, and opens your project in it. Your project isn't compiled, but the
iOS Simulator and iPhones still need Xcode, and Android needs `adb`.

### pn run

```cli
run
```

Builds your own app, installs it, and connects it to the running `pn start`. The
native build only repeats when something native changed. If no Android device is
running, it starts an emulator.

### pn devices

```cli
devices
```

Lists what `--device` accepts elsewhere.

### pn logs

```cli
logs
```

Follows the logs of an app that's already running. For a physical iPhone, use
Console on a Mac instead.

## Check

### pn lint

```cli
lint
```

Finds broken hook rules without running your code. It exits with 1 when there are
findings and 2 when a path doesn't exist. See [Linting](../guides/linting.md).

## Release

### pn build

```cli
build
```

Builds the files you upload to a store. It stops early when an icon, signing, or a
permission is missing. See
[Building for release](../guides/building-for-release.md).

### pn submit

```cli
submit
```

Uploads a build to App Store Connect or Google Play. Credentials come from
environment variables:

| Store | Variables |
| --- | --- |
| App Store Connect | `PN_ASC_KEY_PATH`, `PN_ASC_KEY_ID`, `PN_ASC_ISSUER_ID` |
| Google Play | `PN_PLAY_SERVICE_ACCOUNT` |

### pn links

```cli
links
```

Prints the files to host on your site so that its `https` links open the app. See
[Navigation](../guides/navigation.md).

### pn app-id

```cli
app-id
```

Prints the identifier the stores know your app by, for use in scripts.

## Maintain

### pn clean

```cli
clean
```

Deletes the `build` folder. The next `pn run` starts from scratch.

### pn codegen

```cli
codegen
```

Writes the Swift and Kotlin types for a plugin's components. See
[Native contracts](../guides/native-contracts.md).

## Next steps

- [Getting started](../getting-started.md): run your first app
- [Configuration](../guides/configuration.md): what goes in `pythonnative.toml`
