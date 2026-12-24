# iOS

Set up your Mac to build your app for iOS, run it in the Simulator or on an iPhone, and read its
logs. You need this for [your own build](dev-workflow.md#go-or-your-own-build);
[PythonNative Go](devtools.md#pythonnative-go) in the Simulator needs only Xcode.

## Set up your Mac

iOS apps can be built only on a Mac.

1. Install [Xcode](https://developer.apple.com/xcode/) from the App Store. Release builds need
   Xcode 26 or later.
2. Open it once, and let it install its components and an iOS Simulator.
3. Check the result:

    ```bash
    pn doctor ios
    ```

`pn doctor` marks what blocks a build with `[x]` and says how to fix it.

The first build for iOS downloads a copy of Python, about 32 MB, and keeps it for all your projects.

## Run in the Simulator

```bash
pn run ios
```

This builds and installs the app, opens it, and shows its logs. It uses the Simulator that's open, or
starts one. To choose another, name it:

```bash
pn devices ios
pn run ios --device "iPhone 16 Pro"
```

Later runs [skip the build](dev-workflow.md#when-native-rebuilds-happen) unless something native
changed. Keep `pn start` running in another terminal to have the app update when you save.

## Run on an iPhone

1. Put your team's ID in `pythonnative.toml`. You'll find it on your
   [Apple developer account](https://developer.apple.com/account) page, under **Membership
   details**.

    ```toml
    [ios]
    development_team = "ABCDE12345"
    ```

2. Connect the iPhone with a cable and trust the computer.
3. On the iPhone, turn on **Settings > Privacy & Security > Developer Mode**.

Then run the app by the phone's name or ID:

```bash
pn devices ios
pn run ios --device "My iPhone"
```

The first time the app connects to `pn start` over Wi-Fi, iOS asks whether it may find devices on
your network. Allow it, or the app can't update when you save.

## Read the logs

`pn run` shows your `print()` output and tracebacks from the Simulator. Press ++ctrl+c++ to stop
watching, which also closes the app. To see logs from an app that's running:

```bash
pn logs ios
```

This works for the Simulator only. An iPhone's output appears in the `pn start` terminal and in
[DevTools](devtools.md#console) while it's connected. For everything else on the phone, use the
Console app on your Mac.

## Open the project in Xcode

To use Xcode's debugger, Instruments, or its view debugger, create the Xcode project without
building it:

```bash
pn run ios --prepare-only
```

Then open `build/ios/ios_template/ios_template.xcodeproj`. The project is created again by the next
`pn run`, so edits you make there are lost. To add Swift code that stays, write a
[native plugin](native-plugins.md). For `Info.plist`, use
[`[ios].extra_info_plist`](configuration.md#ios).

## Know the limits

- Apps run on iOS 13 and later.
- Python packages with compiled extensions need builds for iOS, which many don't have yet. Check
  with `pn deps ios`.

## Next steps

- [Development workflow](dev-workflow.md): update the app when you save.
- [Building for release](building-for-release.md): sign the app and send it to App Store Connect.
- [Troubleshooting](../meta/troubleshooting.md#ios): fixes for errors from Xcode and the Simulator.
