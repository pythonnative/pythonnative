# Building for release

`pn build` makes the files you send to the App Store and Google Play, and `pn submit` uploads them.

```bash
pn doctor android       # check your tools and settings
pn build android        # an APK and an app bundle
pn submit android       # upload the bundle
```

A release build contains your app and its packages as compiled Python, without your source code. It
doesn't connect to `pn start`, and has no dev menu.

!!! warning "Upload early"
    PythonNative's own tests build and run release apps, but can't upload to the real stores. Send a
    first version to TestFlight and to an internal track in Google Play well before your deadline.

## Get ready

Release builds are strict, so that problems show up on your computer and not in review. You need:

- **An icon.** Set `[assets].icon` to a 1024 by 1024 PNG and install Pillow, which resizes it:
  `pip install 'pythonnative[build]'`. The icon can't be transparent on iOS, so transparent areas
  turn white.
- **Locked packages,** if your app has `[requirements]`. See [Lock your packages](#frozen-dependencies).
- **Signing** for [iOS](#sign-the-ios-app) or [Android](#sign-the-android-app).
- **Permissions** for every [capability](capabilities/index.md) that needs one.
- **The matching Python on your computer,** the `python_version` in your `pythonnative.toml`. iOS
  builds always need it, and Android builds need it if the app has `[requirements]`.

`pn doctor ios` and `pn doctor android` check these and your tools, and exit with an error if
something would block the build. Set up the tools with the [iOS](ios.md) and [Android](android.md)
guides.

### Lock your packages { #frozen-dependencies }

A release has to contain the versions you tested. Record them in `pn.lock`:

```bash
pn deps --lock
```

Commit the file, and run the command again when you change `[requirements]`. Every platform has to
resolve for the lock to be written. If you release for one platform only, name it, as in `pn deps
android --lock`.

### Set the version

```toml
[app]
version = "1.2.0"
build = 7
```

`version` is what users see. `build` is for the stores, which reject an upload whose number they've
seen before, so raise it each time.

## Try the release build

```bash
pn run ios --release
pn run android --release
```

This runs the release version in a simulator or an emulator. It's a good way to find code that only
works during development. On an Android phone, install the signed APK with `adb install`. On an
iPhone, use TestFlight, or build with `export_method = "ad-hoc"`.

### What a release bundle leaves out

Parts of PythonNative that exist for development aren't in a release: `pythonnative.testing`, the
dev server and its client, Fast Refresh, and the `pn` command. If your app imports one of them, it
fails with `ModuleNotFoundError` in the release only. Import `pythonnative.testing` from your tests,
never from `app/`.

[Worklets](worklets.md#release-builds) are compiled during the build, which stops if one can't be.
`pn lint` finds the same problems sooner.

## Release for Android

### Sign the Android app

Create a keystore once, and keep a backup. Google Play accepts updates only if they're signed with
the same key.

```bash
keytool -genkeypair -v -keystore release.keystore \
  -alias trailhead -keyalg RSA -keysize 2048 -validity 10000
```

Name it in `pythonnative.toml`:

```toml
[android.signing]
keystore = "release.keystore"
key_alias = "trailhead"
```

The passwords come from the environment. Don't commit them, or the keystore:

```bash
export PN_ANDROID_KEYSTORE_PASSWORD="..."
export PN_ANDROID_KEY_PASSWORD="..."
pn build android
```

The build prints where it put the files:

```text
build/android/android_template/app/build/outputs/bundle/release/app-release.aab
build/android/android_template/app/build/outputs/apk/release/app-release.apk
```

The `.aab` goes to Google Play. The `.apk` is for installing directly on a phone.

Android phones can use 16 KB memory pages, and Google Play requires apps to support them. The build
checks every compiled library and names the package if one doesn't. Upgrade that package, or build it
again with NDK 28 or later.

### Upload to Google Play

Create a service account with access to your app in the Play Console, under **Users and
permissions**, and download its JSON key. Then:

```bash
export PN_PLAY_SERVICE_ACCOUNT=play-service-account.json
pn submit android --track internal
```

The tracks are `internal`, `alpha`, `beta`, and `production`. An app's first release has to be
finished in the Play Console, so add `--draft` until then.

## Release for iOS

### Sign the iOS app

Set your team, and choose how the app will be distributed:

```toml
[ios]
development_team = "ABCDE12345"

[ios.signing]
export_method = "app-store"
```

Xcode creates the certificates and profiles if you're signed in to it. On a computer where you
aren't, such as a CI runner, use an App Store Connect API key, as
[below](#upload-to-app-store-connect), or name a `provisioning_profile` that's installed there.

```bash
pn build ios
```

The build puts an `.ipa` in `build/ios/export/`, and the Xcode archive with its debug symbols in
`build/ios/ios_template.xcarchive`.

### Add your privacy manifest { #privacy-manifest }

Apple requires a [privacy manifest](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)
that says what data an app collects and why it uses certain system APIs. PythonNative writes one for
itself, for Python, and for the capabilities you use. What your app collects is up to you to declare:

```toml
[ios]
privacy_manifest = "assets/PrivacyInfo.xcprivacy"
```

The two are merged.

### Upload to TestFlight and the App Store { #upload-to-app-store-connect }

Create an API key in App Store Connect, under **Users and Access > Integrations**. Then:

```bash
export PN_ASC_KEY_PATH=AuthKey_ABC123.p8
export PN_ASC_KEY_ID=ABC123
export PN_ASC_ISSUER_ID=00000000-0000-0000-0000-000000000000
pn submit ios
```

The build shows up in TestFlight when Apple has processed it. To publish it, pick that build for a
version in App Store Connect and submit it for review.

## Release from CI { #submitting-to-the-stores }

`pn build` and `pn submit` ask no questions, so the commands above work in a CI job:

```bash
pip install 'pythonnative[build]'
pn doctor android
pn build android
pn submit android --track internal
```

Keep the keystore and keys in your CI's secret storage, and write them to files when the job starts.
iOS jobs need a macOS runner with Xcode 26 or later. `pn submit --path` uploads a specific file, for
when another job made the build.

To check on every change that a release still builds, without any keys, pass `--allow-unsigned`. It
skips the icon and signing checks, and the result can't go to a store.

## Next steps

- [Handling errors](error-boundaries.md): decide what users see when something breaks.
- [Configuration](configuration.md): every key in `pythonnative.toml`.
- [Troubleshooting](../meta/troubleshooting.md#release-builds): errors from release builds.
