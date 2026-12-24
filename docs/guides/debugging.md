# Debugging

Set a breakpoint in your editor, and your app stops there, on a phone as well as in the browser
preview. You can look at variables, step through the code, and run expressions, as you would with a
script on your computer.

## Stop at a breakpoint

1. Run `pn start`, and open the app in the [preview or on a device](dev-workflow.md#open-the-app).
2. In VS Code, open **Run and Debug** and start **PythonNative: Attach**. It needs the Python
   extension.
3. Click in the margin next to a line under `app/`, and use the app until it runs that line.

`pn init` creates the configuration in `.vscode/launch.json`. For an older project, add it to the
`configurations` in that file:

```json
{
  "name": "PythonNative: Attach",
  "type": "debugpy",
  "request": "attach",
  "connect": {"host": "127.0.0.1", "port": 5678},
  "justMyCode": true
}
```

With `justMyCode` on, stepping skips PythonNative and other packages. Set it to `false` to step
into them.

### Choose which app to debug

With several apps connected, the debugger attaches to the device that connected last, or to the
preview if there's no device. To choose another, use **Debug this app** in
[DevTools](devtools.md#devtools), or **Debug with VS Code** in that device's
[dev menu](devtools.md#the-dev-menu). Press ++d++ in the `pn start` terminal to see which one it is.

Everything goes through `pn start`, so a phone on Wi-Fi works without a cable or an open port.

## Stop from code

`breakpoint()` stops in the attached debugger, which is handy inside a condition:

```python
import pythonnative as pn


@pn.component
def Cart(prices: list[float]) -> pn.Node:
    total = sum(prices)
    if total < 0:
        breakpoint()
    return pn.Text(f"Total: ${total:.2f}")
```

If no debugger is attached, the app prints a message and carries on:

```text
[pn dev] breakpoint() at app/main.py:8 was skipped: no debugger is attached. Attach with VS Code's 'PythonNative: Attach' (localhost:5678 on your computer).
```

## Know what stops

Your Python code stops. The native side doesn't, so you can still scroll, and running
[motion](motion.md) animations finish. A tap that calls Python waits until you continue, and so does
a save.

While stopped, the debug console evaluates expressions in the current frame, but it can't `await`.
To call async code in a running app, use the
[console in DevTools](devtools.md#console).

## Debug without stopping

Some problems are easier to see while the app runs:

- `print()` shows up in the `pn start` terminal and in DevTools, from every device.
- [Components](devtools.md#components) in DevTools shows each component's state, and lets you change
  it.
- [Problems](devtools.md#problems) collects warnings from development checks, such as an unknown
  style key or a hook that isn't called on every render.
- [`pn lint`](linting.md) finds conditional hooks and missing dependencies without running the app.

## Use another editor

Any editor that can attach to `debugpy` can use `127.0.0.1:5678`, including Zed, Neovim with
`nvim-dap-python`, and Emacs with `dap-mode`.

If another program has port 5678, pick a different one with `pn start --debug-port 5679`, and
change it in `launch.json`.

## Debug native code { #native-view-debuggers }

For Swift or Kotlin code, such as a [native plugin](native-plugins.md), open the project in its IDE
with [`--prepare-only`](ios.md#open-the-project-in-xcode) and debug it there.

Xcode's view debugger and Android Studio's Layout Inspector show native views. A `Row` or `Column`
that only arranges its children often has no native view of its own, so your tree looks flatter
there than in your code. Give a component a `test_id` to make sure that it has one, or see
[View flattening](../concepts/layout.md#view-flattening).

## Next steps

- [DevTools](devtools.md#devtools): inspect state, requests, and performance without stopping.
- [Testing](testing.md): turn the bug you found into a test that runs without a device.
- [Troubleshooting](../meta/troubleshooting.md): look up an error message.
