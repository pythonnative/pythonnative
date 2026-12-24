# PyPI packages

Your app can use packages from PyPI. Pure Python ones, such as `httpx` and `humanize`, install on
iOS and Android as they do on your computer. Packages with compiled code need a build for each
platform, and one command tells you whether they have it.

If you're looking for the camera, notifications, or another device feature, you may not need a
package. See [which one you need](native-modules.md#which-of-these-do-you-need).

## Add a package

List it in `pythonnative.toml`, as you would for `pip`:

```toml
[requirements]
packages = ["humanize"]
```

Install it on your computer as well. Your editor, your tests, and the browser preview use that copy:

```bash
pip install humanize
```

Then import it:

```python
from datetime import datetime

import humanize

import pythonnative as pn


@pn.component
def Posted(at: datetime) -> pn.Node:
    return pn.Text(humanize.naturaltime(at))
```

`pn run` builds the package into the app. `pn start` sends pure Python packages to
[PythonNative Go](devtools.md#pythonnative-go) from the environment it runs in, which is one more
reason to install them there. Packages with compiled code need your own build, so use `pn run`.

Don't list `pythonnative` itself. It's always included, and listing it is an error.

## Check that it works on a phone

`pn deps` looks for a build of each package, and of everything it needs, for every kind of device:

```bash
pn deps ios
```

```text
Resolving 2 requirement(s) for Python 3.13 across 3 target(s)...

iOS device (arm64, iOS 13.0+)
  [ok] anyio 4.16.0              pure Python
  [ok] certifi 2026.11.20        pure Python
  [ok] h11 0.16.0                pure Python
  [ok] httpcore 1.0.9            pure Python
  [ok] httpx 0.29.0              pure Python
  [ok] idna 3.22                 pure Python
  [ok] pillow 13.0.0             binary wheel  ios_13_0_arm64_iphoneos  (PyPI)
  [ok] typing_extensions 4.16.0  pure Python
...
All 3 targets resolved.
```

Without `ios` or `android`, it checks both. If a target can't be satisfied, the command exits with
an error, so you can also run it in CI.

Each line starts with one of three marks:

- `[ok]` means the newest version works on that target.
- `[!!]` means the newest version has no build there, so you get an older one. Pin a version if the
  difference matters to you.
- `[x]` means there's no build at all:

```text
iOS device (arm64, iOS 13.0+)
  [x] ERROR: Could not find a version that satisfies the requirement pandas (from versions: none)
      ERROR: No matching distribution found for pandas
```

A phone can't compile a package when it's installed, and neither can `pn`, so a build has to exist
already. PythonNative looks on PyPI first. It also looks in
[BeeWare's index](https://pypi.anaconda.org/beeware/simple) for iOS, and in
[Chaquopy's](https://chaquo.com/pypi-13.1/) for Android, which build some popular packages that
don't publish their own.

### When there's no build

- **Try an older version.** Loosen the pin and run `pn deps` again.
- **Look for a pure Python package that does the same.** `ruamel.yaml` can stand in for PyYAML, for
  example.
- **Do the work on a server.** Data analysis with pandas often belongs there anyway.
- **Use the platform's own API.** A [native module](native-modules.md) can call it.
- **Ask the maintainers for mobile wheels.** PyPI accepts them for both platforms.

### When it installs but doesn't work

`pn deps` checks that a package can be installed, not that it runs. Some don't, because a phone
isn't a small desktop. An app can't start other programs, so a package that calls `subprocess`
fails. So does one that opens a window with Tk or Qt. Try the package on a device or simulator
before you build on it.

## Lock versions for release { #lock-dependencies }

A lock file records the exact version and hash of every package, so the app you ship has the
packages you tested. Create it, and commit it:

```bash
pn deps --lock
```

This writes `pn.lock`. From then on, builds install what it says, and check each file's hash.

A release build needs a lock if the app has any requirements. If there isn't one, or it no longer
matches `pythonnative.toml`, the build stops and tells you to run `pn deps --lock`. A development
build prints a warning and carries on without it.

The lock covers devices and simulators, including both kinds of Mac, so everyone on a team can share
it. To update one platform, run `pn deps ios --lock` or `pn deps android --lock`.

## Use a private index

List it under `extra_index_urls`. It's searched as well as PyPI:

```toml
[requirements]
packages = ["mycompany-sdk"]
extra_index_urls = ["https://wheels.mycompany.example/simple"]
```

A requirement can also be the path of a wheel, such as
`"vendor/mycompany_sdk-1.0-py3-none-any.whl"`.

## Choose the Python version

Your app runs on its own Python, whatever version you have installed. The default is 3.13, and you
can choose 3.14:

```toml
[app]
python_version = "3.14"
```

Fewer packages have mobile builds for 3.14, so run `pn deps` before you switch.

## Know what happens on each platform

You don't need this to use a package, but it helps when you read a build log:

- **iOS:** `pn` installs the packages itself, once for devices and once for the simulator, and Xcode
  copies the right set into the app.
- **Android:** `pn` hands the list to [Chaquopy](https://chaquo.com/chaquopy/), a Gradle plugin,
  which installs the packages during the build. That's why `pn deps` calls its Android results a
  preview.

A package can contain Swift and Kotlin, too. See [Native plugins](native-plugins.md).

## Compatibility matrix

A weekly job checks these packages against the live indexes and records the version you get. When
that's older than the newest one, both are shown. "No wheel" means that there's no build for that
target.

<!-- matrix:start -->
<!-- Generated by scripts/package-matrix.py on 2026-10-08 for Python 3.13. Edit tests/packages/matrix.toml, not this table. -->
| Package | Kind | iOS device | iOS Simulator | Android arm64-v8a | Android x86_64 | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `httpx` | pure | 0.28.1 | 0.28.1 | 0.28.1 | 0.28.1 | HTTP client; PythonNative's own `fetch` is a lighter alternative. |
| `attrs` | pure | 26.1.0 | 26.1.0 | 26.1.0 | 26.1.0 |  |
| `python-dateutil` | pure | 2.9.0.post0 | 2.9.0.post0 | 2.9.0.post0 | 2.9.0.post0 |  |
| `rich` | pure | 15.0.0 | 15.0.0 | 15.0.0 | 15.0.0 |  |
| `emoji` | pure | 2.16.0 | 2.16.0 | 2.16.0 | 2.16.0 |  |
| `numpy` | binary | 2.5.2.post1 (latest 2.5.3), binary | 2.5.2.post1 (latest 2.5.3), binary | 1.26.2 (latest 2.5.3), binary | 1.26.2 (latest 2.5.3), binary | iOS wheel from BeeWare (current release); Android wheel from Chaquopy's index (1.26 line). Exercised on device by the E2E suite. |
| `pillow` | binary | 12.3.0, binary | 12.3.0, binary | 11.0.0 (latest 12.3.0), binary | 11.0.0 (latest 12.3.0), binary | iOS wheel on PyPI itself (PEP 730); Android from Chaquopy's index. |
| `cryptography` | binary | 47.0.0 (latest 50.0.2), binary | 47.0.0 (latest 50.0.2), binary | 42.0.8 (latest 50.0.2), binary | 42.0.8 (latest 50.0.2), binary | Pulls cffi, also binary. BeeWare's iOS build lags the newest release line. |
| `cffi` | binary | 2.1.1, binary | 2.1.1, binary | 1.17.1 (latest 2.1.1), binary | 1.17.1 (latest 2.1.1), binary |  |
| `markupsafe` | binary | 3.0.4, binary | 3.0.4, binary | 3.0.4, binary | 3.0.4, binary | iOS and Android wheels since 3.0.4. |
| `pandas` | binary | no wheel | no wheel | 2.1.3 (latest 3.0.6), binary | 2.1.3 (latest 3.0.6), binary | No iOS wheel published yet. |
| `lxml` | binary | no wheel | no wheel | 5.3.0 (latest 6.1.3), binary | 5.3.0 (latest 6.1.3), binary | No iOS wheel published yet. |
| `pyyaml` | binary | no wheel | no wheel | 6.0.3, binary | 6.0.3, binary | No iOS wheel; `ruamel.yaml` is a pure-Python alternative. |
| `pydantic` | pure | 1.10.26 (latest 2.14.0) | 1.10.26 (latest 2.14.0) | 1.10.26 (latest 2.14.0) | 1.10.26 (latest 2.14.0) | Resolves to the 1.x line: pydantic 2 needs pydantic-core, which has no iOS or Android wheel. Pin `pydantic<2` explicitly or expect the older API. |
<!-- matrix:end -->

To add a package, see `tests/packages/matrix.toml` in the
[repository](https://github.com/pythonnative/pythonnative/tree/main/tests/packages).

## Next steps

- [Networking](networking.md): make requests with the built-in `fetch`, which may save you a
  package.
- [Native modules](native-modules.md): reach a platform API when no package does.
- [Configuration](configuration.md#requirements): look up the keys in `[requirements]`.
- [Troubleshooting](../meta/troubleshooting.md): fix a build that fails on a package.
