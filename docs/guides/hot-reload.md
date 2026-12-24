# Fast Refresh

Save a file, and your running app shows the change in a fraction of a second, still on the same
screen, with the same text in its fields. There's nothing to turn on: it works in the browser
preview and in every app connected to [`pn start`](dev-workflow.md).

## Try it

Run `pn preview` in a new project and tap **Tap me** a few times. Then change some text in
`app/main.py` and save:

```python
pn.Text(f"You've tapped {count} times", style=styles.body)
```

The text changes and the count doesn't reset. The terminal reports the modules that were reloaded:

```text
[pn] Fast Refresh: app, app.main (18 ms)
```

## Know when state is kept

A save keeps state when you change what a component renders: its text, props, inline styles,
children, and event handlers. It also keeps state when you change functions and constants that components use.

These edits reset state, because the old state might not fit the new code:

| You change | What resets |
| --- | --- |
| The hooks a component calls: adding, removing, or reordering them, or renaming the variables they're assigned to | Every instance of that component, and everything inside it |
| A component's name | That component, because it's a new one |
| A class: its fields, their defaults, or the code of its methods, including a `Styles` class | The whole app |
| Code that then raises an error while rendering | The whole app |

The hooks of your own custom hooks count too, so adding a `use_effect` to `use_cart` resets the
components that call `use_cart`.

A changed class resets the app because an instance of the old version could be anywhere in its
state. Adding a class, editing a docstring, and changing a `TypedDict` or a `Protocol` don't count.

!!! tip "Tune styles outside the class"
    The class you pass to [`use_styles`][pythonnative.use_styles] is a class like any other, so
    changing a font size in it resets the app. While you're trying out values, put them in the
    component, as in `style={**styles.title, "font_size": 30}`. Move them to the class when
    they're right.

The terminal says "Remounted" instead of "Fast Refresh" when the whole app was reset:

```text
[PN] reload: class definitions changed (app.models.Trail); remounting
[pn] Remounted: app.models, app, app.main (4 ms)
```

To reset the app yourself, press ++r++ in the `pn start` terminal, or use **Reload** in the
[dev menu](devtools.md#the-dev-menu).

## Recover from a mistake

If the file you saved has a syntax error, the app keeps running the previous version and shows the
error on top. If a component raises an error, you see the
[error screen](devtools.md#the-development-error-screen). In both cases, fix the code and save.

!!! warning "An error at startup needs a reload"
    If `app/main.py` fails to import when the app starts, there's no screen to refresh yet. Fix the
    code, then press ++shift+r++ in the preview, or relaunch the app on a device.

## Avoid work at the top of a module { #common-pitfalls }

A save runs the changed module again, and also the other modules of your app that are loaded,
because they may have imported something from it. Code at the top level of any of them runs again:

```python
print("Connecting...")  # runs on every save
connection = open_connection()  # opens another one each time
drafts: list[str] = []  # empty again after each save
```

Keep values that have to outlive a save in component state or storage. A [store](state.md) created
at the top of a module starts over, too. Put connections and subscriptions in an effect, which cleans
up after itself:

```python
def subscribe() -> pn.EffectCleanup:
    connection = open_connection()
    return connection.close


pn.use_effect(subscribe, [])
```

Running a module again also creates its classes again, even when they haven't changed. A value that
was created before the save belongs to the old class, so comparing it with a new one can surprise
you until the app reloads: an `Enum` member kept in state isn't equal to the same member in the new
code, and `isinstance` returns `False`. For the same reason, a warning can say that a prop "doesn't
match its annotation" and name the right class. Reload the app if one of these gets in your way.

## Know what isn't refreshed

- **Files outside `app/`.** Only the `app/` directory is watched. That includes images and fonts
  in `app/assets/`, which update on save.
- **`pythonnative.toml`.** Restart `pn start`, and run `pn run` again if you changed permissions,
  plugins, or packages.
- **Native code,** including plugins in your project. Run `pn run` again; it
  [rebuilds when something native changed](dev-workflow.md#when-native-rebuilds-happen).
- **Installed packages.** Restart `pn start` after you upgrade one.
- **Release builds.** They don't connect to `pn start` at all.

## Next steps

- [Development workflow](dev-workflow.md): connect more devices to the same server.
- [DevTools](devtools.md#devtools): change a component's state without editing code.
- [Troubleshooting](../meta/troubleshooting.md#fast-refresh): what to check when a save doesn't
  show up.
