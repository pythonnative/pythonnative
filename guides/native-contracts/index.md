# Native contracts

A native contract describes a component's props or a module's methods in a form that Python, Swift,
and Kotlin all read. You write it once, as ordinary annotated Python. The build turns it into
Swift and Kotlin types, and PythonNative checks every value against it.

You need this page when you write a [native module](native-modules.md) or a
[custom component](custom-native-components.md) and want to know which types you can use, what they
become on the other side, or how to keep the two sides in step.

## See what your Python becomes

This module searches a library of books:

```python
from dataclasses import dataclass
from typing import Literal, Protocol

from pythonnative.sdk import plugin_module


@dataclass(frozen=True)
class Book:
    title: str
    pages: int
    rating: float | None = None
    tags: tuple[str, ...] = ()


class _LibraryService(Protocol):
    def count(self) -> int: ...
    async def search(
        self, query: str, order: Literal["title", "recent"] = "title"
    ) -> list[Book]: ...


class _Fallback:
    def count(self) -> int:
        return 0


plugin_module(
    "Library",
    _LibraryService,
    plugin="library",
    events={"added": Book},
    fallback=_Fallback,
)
```

To read the code that the build will generate from it, run `pn codegen` with the module that
contains the declarations:

```bash
pn codegen --module app.library --output generated
```

This writes the Swift and Kotlin files to `generated/`. They're for you to read, and to let an
editor complete names. The build generates its own copy, so don't add these to the app.

Search the files for `Library`. The interface that your native class implements is in
`NativeModules`, and the record and the enum are in `NativeValues`:

=== "Swift"

    ```swift
    public protocol LibraryImplementation {
        init()
        func count() throws -> Int64
        func search(
            query: String, order: PNLibrarySearchOrder,
            completion: @escaping (Result<[PNBook], Error>) -> Void
        ) -> (() -> Void)?
    }

    public struct PNBook: Codable {
        public let title: String
        public let pages: Int64
        public let rating: Double?
        public let tags: [String]
    }

    public enum PNLibrarySearchOrder: String, Codable {
        case title = "title"
        case recent = "recent"
    }
    ```

=== "Kotlin"

    ```kotlin
    interface LibraryImplementation {
        fun count(): Long
        fun search(
            query: String, order: PNLibrarySearchOrder,
            completion: (Result<List<PNBook>>) -> Unit
        ): (() -> Unit)?
    }

    data class PNBook(
        val title: String,
        val pages: Long,
        val rating: Double?,
        val tags: List<String>
    )

    enum class PNLibrarySearchOrder(val rawValue: String) {
        title("title"),
        recent("recent")
    }
    ```

These are shortened. The real files put backticks around names and include the code that converts
each type.

You also get:

- `LibraryModuleAdapter`, which you register in your plugin. It converts arguments and results, and
  connects cancellation.
- `LibraryEvents.added(book)`, which sends the event.
- For a component, `CoverProps` with a `has_` property for each field, and
  `PNComponentEvents.Cover` with a function for each callback.

## Types you can use

| In Python | In Swift | In Kotlin |
| --- | --- | --- |
| `str` | `String` | `String` |
| `int` | `Int64` | `Long` |
| `float` | `Double` | `Double` |
| `bool` | `Bool` | `Boolean` |
| `Optional[X]` | `X?` | `X?` |
| `list[X]`, `tuple[X, ...]`, `set[X]` | `[X]` | `List<X>` |
| `dict[str, X]` | `[String: X]` | `Map<String, X>` |
| A dataclass or `TypedDict` named `Book` | `struct PNBook` | `data class PNBook` |
| An `Enum` or a `Literal` of strings | An `enum` | An `enum class` |
| `Union[int, str]` and other unions | An `enum` with a case for each type | A generated type with a case for each |
| `Any` | `PNJSONValue` | `PNJSONValue` |
| `Callable[[X], Any]`, in props only | A function in `PNComponentEvents` | A function in `PNComponentEvents` |

You can also write a union with a bar, as in the dataclass above.

Anything else, such as `bytes` or `datetime`, raises a `TypeError` when Python reads the
declaration. Send a date as a string or a timestamp. Write a large blob to a file, and send the
path.

A few rules follow from sending values as JSON:

- Dictionary keys are strings.
- An `int` has to fit in 53 bits plus a sign, and a `float` can't be infinite or NaN.
- A dataclass can't contain itself, directly or through another one.
- Records are closed. A missing field without a default is an error, and so is a field you didn't
  declare.

Records come back as what you declared. In Python, `search` returns `Book` objects, with the
defaults filled in for anything native code left out.

### Tell a missing value from None

In a dataclass, a field that's missing gets its default, so the native side always sees a value. In
a `TypedDict`, a `NotRequired` field can really be missing. If it can also be `None`, the generated
type is `PNPresence`, which keeps the two apart:

```python
from typing import NotRequired, TypedDict


class Changes(TypedDict):
    title: NotRequired[str]  # String?: nil means "don't change it"
    rating: NotRequired[float | None]  # PNPresence<Double?>: missing, or set to None
```

For props, `has_rating` tells you whether the update includes `rating` at all. If it does and the
value is `nil`, go back to the default.

### Say more about a prop

Annotate a prop with [`NativeField`][pythonnative.sdk.schema.NativeField] when its type isn't the
whole story:

```python
from dataclasses import dataclass
from typing import Annotated

from pythonnative.sdk import NativeField, Props


@dataclass(frozen=True)
class CoverProps(Props):
    title: Annotated[str, NativeField(invalidates_layout=True)] = ""
    elevation: Annotated[float, NativeField(platforms=("android",))] = 0.0
```

`invalidates_layout` measures the view again when the prop changes. `platforms` limits the prop to
some platforms, and [`Platform.supports("Cover", "elevation")`][pythonnative.Platform] then tells
the rest of your app where it works.

## Know when values are checked

A wrong value stops at the first place that can see it's wrong:

- **When you call it.** The component or module checks its arguments, so the traceback points at
  your line. `TypeError: Library.search.query must be string, received int` is one of these.
- **When a result or an event arrives.** Native code that returns the wrong type raises a
  `TypeError` in Python, such as `Library.count result must be integer, received str`.
- **When a render commits.** The renderer core checks each prop again before it reaches a native
  view, on a device, in the preview, and in tests.

## Keep schema.json in step

The build doesn't import your Python. It reads `schema.json`, the file that your
`generate_contracts.py` writes. So if you change the Python and forget to generate the file again,
the native side still has the old contract.

Nothing warns you about that. A new prop has no effect on the device, and a new method fails when
you call it. Tests that use the fallback pass. Add one that compares the two:

```python
import json
from pathlib import Path

import app.speech  # noqa: F401  (declares the module)
from pythonnative.sdk.schema import manifest


def test_schema_matches_the_python_code() -> None:
    saved = json.loads(Path("native/speech/schema.json").read_text())
    current = json.loads(json.dumps(manifest()))
    assert saved["modules"]["Speech"] == current["modules"]["Speech"]
    assert saved["protocol"] == current["protocol"]
```

The last line catches a PythonNative upgrade that changes how the two sides talk. The file records
that version, and a build stops if it doesn't match the PythonNative that's installed:

```text
Native contracts require protocol 8 and Yoga 3.2.1
```

Run `generate_contracts.py` with the new version of PythonNative to fix it. If you publish a
plugin, release a new version of it, too.

!!! note "Contracts changed. Rebuild the app"
    When the app starts, it checks that its Python files and its native code come from the same
    build. If you see "Native component contracts changed. Rebuild the app with 'pn run'", they
    don't, and `pn run` fixes it.

## Next steps

- [Native modules](native-modules.md): write a module from the contract to the Swift and Kotlin.
- [Custom native components](custom-native-components.md): do the same for a view.
- [The native bridge](../concepts/bridge.md): see the messages that carry these values.
- [Native SDK](../api/sdk.md): look up `NativeField`, `ModuleSchema`, and the rest.
