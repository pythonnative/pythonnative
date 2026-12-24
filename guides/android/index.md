# Android

Set up your computer to build your app for Android, run it on an emulator or a phone, and read its
logs. You need this for [your own build](dev-workflow.md#go-or-your-own-build);
[PythonNative Go](devtools.md#pythonnative-go) needs only an emulator or `adb`.

## Set up your computer

You can build on macOS or Linux. `pn run android` and `pn build android` don't work on Windows yet;
use the [browser preview](browser-preview.md) or PythonNative Go there.

1. Install [Android Studio](https://developer.android.com/studio), and open it once so that it
   installs the Android SDK.
2. In Android Studio, open **SDK Manager**, turn on **Show Package Details**, and install:
    - under **SDK Platforms**, Android API 36
    - under **SDK Tools**, NDK 28.2.13676358 and CMake 3.22.1
3. Install a JDK, version 17 to 23.
4. Check the result:

    ```bash
    pn doctor android
    ```

`pn doctor` marks what blocks a build with `[x]` and says how to fix it. `pn` finds the SDK in
Android Studio's usual location and looks for `java` on your `PATH`. If yours are somewhere else, set
`ANDROID_HOME` and `JAVA_HOME`.

If your app has `[requirements]`, the build also needs the Python version in your `pythonnative.toml`
installed on your computer, 3.13 unless you changed it.

## Run on an emulator

Create a virtual device in Android Studio's **Device Manager**. Then:

```bash
pn run android
```

This builds and installs the app, opens it, and shows its logs. If no device is connected, it starts
your first emulator. The first build downloads Gradle and other tools and takes several minutes. Later
runs [skip the build](dev-workflow.md#when-native-rebuilds-happen) unless something native changed.

Keep `pn start` running in another terminal to have the app update when you save.

## Run on a phone

1. On the phone, open **Settings > About phone** and tap **Build number** seven times to turn on
   developer options.
2. In **Developer options**, turn on **USB debugging**.
3. Connect the phone with a cable, and allow the connection on its screen.

Then find its ID and run the app there:

```bash
pn devices android
pn run android --device R5CT10ABCDE
```

## Read the logs

`pn run` shows your `print()` output and tracebacks until you press ++ctrl+c++, which leaves the app
running. To see them again later:

```bash
pn logs android
```

These lines come from Android's log, filtered to your Python code, PythonNative, and crashes. Run
`adb logcat` for everything on the device.

## Open the project in Android Studio

To use Android Studio's debugger, profiler, or Layout Inspector, create the Android project without
building it:

```bash
pn run android --prepare-only
```

Then open `build/android/android_template` in Android Studio. The project is created again by the
next `pn run`, so edits you make there are lost. To add Kotlin code that stays, write a
[native plugin](native-plugins.md).

## Know the limits

- Apps run on Android 7 (API 24) and later.
- They're 64-bit only, for `arm64-v8a` and `x86_64`. Python doesn't support 32-bit Android.

## Next steps

- [Development workflow](dev-workflow.md): update the app when you save.
- [Building for release](building-for-release.md): sign the app and make a bundle for Google Play.
- [Troubleshooting](../meta/troubleshooting.md#android): fixes for errors from Gradle and `adb`.
