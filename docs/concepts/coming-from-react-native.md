# Coming from React Native

If you know React Native, you already know how to build with PythonNative. Components, props, hooks,
flexbox, and keys work the way you expect, and `pn.View` and `pn.Text` are native views. This page
covers how your habits translate and where they'd trip you up.

## The same component, twice

In React Native, a shopping list might look like this:

```tsx
import { useState } from "react";
import { StyleSheet, Text, TextInput, View } from "react-native";

export function Groceries() {
  const [items, setItems] = useState(["Lemons", "Bread"]);
  const [draft, setDraft] = useState("");

  function add() {
    if (draft) {
      setItems([...items, draft]);
      setDraft("");
    }
  }

  return (
    <View style={styles.screen}>
      <TextInput
        value={draft}
        onChangeText={setDraft}
        onSubmitEditing={add}
        placeholder="Add an item"
        style={styles.input}
      />
      {items.map((item) => (
        <Text key={item} style={styles.item}>{item}</Text>
      ))}
      {items.length === 0 && <Text style={styles.item}>Nothing to buy</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { padding: 20, gap: 12, backgroundColor: "#FFFFFF" },
  input: { height: 44, fontSize: 17, color: "#12202C", backgroundColor: "#EEF2F5" },
  item: { fontSize: 17, color: "#12202C" },
});
```

In PythonNative:

```python live="coming-from-react-native-list" height="180" alt="A text field reading Add an item, above a list with Lemons and Bread"
import pythonnative as pn


class Styles(pn.StyleSheet):
    screen = pn.style(padding=20, gap=12, background_color="#FFFFFF")
    input = pn.style(
        height=44, font_size=17, color="#12202C", background_color="#EEF2F5"
    )
    item = pn.style(font_size=17, color="#12202C")


@pn.component
def Groceries() -> pn.Node:
    items, set_items = pn.use_state(["Lemons", "Bread"])
    draft, set_draft = pn.use_state("")

    def add(text: str) -> None:
        if text:
            set_items([*items, text])
            set_draft("")

    return pn.View(
        pn.TextInput(
            value=draft,
            on_change=set_draft,
            on_submit=add,
            placeholder="Add an item",
            style=Styles.input,
        ),
        [pn.Text(item, key=item, style=Styles.item) for item in items],
        not items and pn.Text("Nothing to buy", style=Styles.item),
        style=Styles.screen,
    )
```

Children are positional arguments, props are keyword arguments, and names are in `snake_case`.
`setItems` becomes `set_items`, and the rest reads the same.

## Find the equivalent

### Language and components

| React Native | PythonNative |
| --- | --- |
| `<Card title="Hi">...</Card>` | `Card(..., title="Hi")` |
| `{children}` | `*children: pn.Node` in the parameters |
| `<Entry key={item.id} item={item} />` | `Entry(item).with_key(item.id)` |
| `<>...</>` | `pn.Fragment(...)` |
| `{ready ? <A /> : <B />}` | `A() if ready else B()` |
| `{ready && <A />}` | `ready and A()` |
| `items.map((item) => ...)` | `[... for item in items]` |
| `React.memo(Card)` | [`@pn.memo`][pythonnative.memo] above `@pn.component` |
| `StyleSheet.create({...})` | a [`pn.StyleSheet`][pythonnative.StyleSheet] subclass |
| `style={[styles.card, extra]}` | `style=[Styles.card, extra]` |
| `Platform.OS`, `Platform.select` | [`pn.Platform`][pythonnative.Platform], with `"web"` for the browser preview |

### Built-in components

| React Native | PythonNative |
| --- | --- |
| `View`, `Text`, `ScrollView`, `Pressable`, `Modal`, `Switch` | the same names |
| `<View style={{ flexDirection: "row" }}>` | [`pn.Row`][pythonnative.Row], or `pn.View` with the same style |
| `<Button title="Save" onPress={save} />` | `pn.Button("Save", on_press=save)`; it also takes a `style` |
| `<Image source={{ uri }} resizeMode="cover" />` | `pn.Image(uri, scale_type="cover")` |
| `require("./logo.png")` | [`pn.asset("logo.png")`][pythonnative.asset], from `app/assets/` |
| `onChangeText`, `onSubmitEditing` | `on_change`, `on_submit`; both receive the text |
| `secureTextEntry` | `secure=True` |
| `numberOfLines={2}` | `max_lines=2` in the style |
| `FlatList`, `SectionList` | the same names; `FlatList` calls `render_item(item, index)` |

### Hooks and data

`use_state`, `use_reducer`, `use_effect`, `use_layout_effect`, `use_memo`, `use_callback`, `use_ref`,
`use_context`, `use_transition`, `use_deferred_value`, and `use_imperative_handle` do the same jobs
as their React counterparts.

| You'd reach for | PythonNative |
| --- | --- |
| Zustand or Redux | [`pn.Store`][pythonnative.Store] with [`pn.use_store`][pythonnative.use_store] |
| TanStack Query | [`pn.use_query`][pythonnative.use_query] and [`pn.use_mutation`][pythonnative.use_mutation] |
| `useSyncExternalStore` | [`pn.use_subscription`][pythonnative.use_subscription] |
| Async Storage | [`pn.AsyncStorage`][pythonnative.AsyncStorage] or [`pn.use_persisted_state`][pythonnative.use_persisted_state] |
| `fetch` | [`pn.fetch`][pythonnative.fetch], or any Python HTTP library |
| `Alert.alert` with callbacks | `await pn.Alert.confirm(...)`, which returns the answer |

### Libraries, tools, and Expo { #libraries-and-tools }

| You'd reach for | PythonNative |
| --- | --- |
| React Navigation | Built in; see [Navigation](../guides/navigation.md) |
| Reanimated | Built in, with the same shape: `use_shared_value`, `use_animated_style`, `with_spring`; see [Motion](../guides/motion.md) |
| Gesture Handler | [`pythonnative.gestures`][pythonnative.gestures] with the `gestures=` prop |
| Expo modules, such as camera or location | [Capabilities](../guides/capabilities/index.md) |
| `npx expo start` | `pn start`, or `pn preview` for the browser |
| Expo Go | [PythonNative Go](../guides/devtools.md), which `pn go` installs |
| `app.json` | [`pythonnative.toml`](../guides/configuration.md) |
| Jest and React Native Testing Library | pytest and [`pythonnative.testing`](../guides/testing.md) |
| `eslint-plugin-react-hooks` | [`pn lint`](../guides/linting.md) |
| Native modules with codegen | [Native modules](../guides/native-modules.md) and `pn codegen` |

## Navigate by calling the screen

Screens take ordinary parameters. There's no `route.params` and no param-list type to maintain,
because you navigate with a call to the component and your type checker already knows its signature:

=== "React Native"

    ```tsx
    type Params = { Home: undefined; Item: { id: number } };

    function ItemScreen({ route }: NativeStackScreenProps<Params, "Item">) {
      return <Text>Item {route.params.id}</Text>;
    }

    navigation.navigate("Item", { id: 42 });
    ```

=== "PythonNative"

    ```python
    @pn.component
    def ItemScreen(id: int) -> pn.Node:
        return pn.Text(f"Item {id}")


    nav.navigate(ItemScreen(id=42))
    ```

[Navigation](../guides/navigation.md) covers stacks, tabs, drawers, and deep links.

## Use async where React won't let you

React rejects an `async` effect, so you write an inner function and a flag to ignore late results.
PythonNative accepts a coroutine function, and cancels it when the dependencies change or the
component goes away:

```python
import pythonnative as pn


@pn.component
def Forecast(city: str) -> pn.Node:
    report, set_report = pn.use_state("Loading")

    async def load() -> None:
        response = await pn.fetch("https://example.com/forecast", params={"city": city})
        set_report(response.text())

    pn.use_effect(load, [city])
    return pn.Text(report)
```

Event handlers can be `async def` too. For most requests `use_query` is shorter still;
see [Async and data](../guides/async.md).

## Watch out for these

**Eight-digit colors put alpha first.** `"#80FF0000"` is half-transparent red. In React Native it
would be `"#FF000080"`. `rgba(255, 0, 0, 0.5)` means the same in both.

**A key isn't a prop on your own components.** `Entry(item, key=item.id)` raises a `TypeError`. Write
`Entry(item).with_key(item.id)`. Built-in components accept `key=`.

**A lambda in a loop sees the last item.** Python closures capture the variable, and a comprehension
has only one. Every button here picks the last name:

```python
[pn.Button(name, on_press=lambda: pick(name), key=name) for name in names]
```

Give each row its own component, so each has its own `name`, or bind it with
`functools.partial(pick, name)`.

**`Pressable` fades while it's pressed.** React Native gives no feedback unless you add it.
PythonNative defaults to an opacity of 0.6; pass `pressed_opacity=1` to turn it off.

**Equality is by value.** State and dependencies compare with `==` when they aren't the same object,
where React uses `Object.is`. Setting a new list with equal contents doesn't render, and
`[filters]` works as a dependency even if `filters` is a new dictionary each time. Functions still
compare by identity.

**Copy with Python's tools.** `[...items, item]` is `[*items, item]`, `{...user, name}` is
`{**user, "name": name}`, and for a dataclass it's `dataclasses.replace(user, name=name)`. Changing a
list in place doesn't render, as in React, and PythonNative logs a warning when you do it.

**Worklets are a subset of Python.** They're compiled to run on the UI thread, so f-strings and most
libraries aren't available inside one. [Worklets](../guides/worklets.md) lists what is.

## What's different underneath

- **There's no JavaScript.** CPython runs in your app, and there's no Metro, Node, or npm.
  Dependencies come from [PyPI](../guides/pypi-packages.md), and compiled ones need a wheel for iOS
  and Android.
- **React Native packages don't work here.** For native code that isn't built in, you write a
  [module](../guides/native-modules.md) or a
  [component](../guides/custom-native-components.md) in Swift and Kotlin.
- **The browser is for development.** [The preview](../guides/browser-preview.md) isn't a
  deployment target the way React Native for Web is.
- **PythonNative Go isn't in the app stores.** `pn go` installs it on your device.

## Next steps

- [Build your first app](../tutorial.md): see these pieces together in a small, finished app.
- [Navigation](../guides/navigation.md): where the API differs most from what you're used to.
- [Worklets](../guides/worklets.md): what carries over from Reanimated.
- [Managing state](../guides/state.md): stores, context, and saved state.
