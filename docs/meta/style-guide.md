# Documentation style guide

How to write PythonNative's docs and docstrings, and how to check your work. The
[contributing guide](contributing.md) covers everything else.

## The short version

- Write for a developer who wants to get something done. Say what they get before
  how it works.
- Describe what PythonNative does today, not what changed.
- Give every page examples that run.
- Use Google-style docstrings, and let type hints carry the types.
- Run `mkdocs build --strict` and `scripts/check-docs.py` before you push.

## Choose the right kind of page

| Section | A page there | It leaves out |
| --- | --- | --- |
| Learn | Explains one idea, in the order a reader needs it | Every option |
| Guides | Takes one job from the simplest case to the details | Background theory |
| Capabilities | Covers one opt-in feature, from permission to working code | What other pages explain |
| Examples | Builds one realistic screen | Alternatives |
| API reference | Lists everything a name does | Teaching |

A new feature usually belongs in an existing page. Add a page when there's a lasting
job or idea to teach, and add it to `nav` in `mkdocs.yml`.

### Structure a page

1. A title in sentence case that names the job or the thing.
2. One or two sentences that say what the reader will be able to do.
3. The simplest complete example.
4. Sections with headings that say what to do, such as "Keep the keyboard out of the
   way", in the order a reader needs them.
5. "Next steps", with two to four links that each say why to follow them.

Keep page addresses and heading anchors stable. When you rename a heading that other
pages link to, keep its anchor with `## New name { #old-name }`.

## Write plainly

- Address the reader as "you", and use the present tense and active voice.
- Prefer short sentences and common words. Define a term the first time you use it.
- Use contractions where you'd say them.
- Say what to do, then why. Leave out "simply", "just", and "easily".
- State limits and platform differences where they affect a decision.
- Leave out implementation history, test counts, and RFC numbers. They belong in the
  pull request.

### Grammar and punctuation

Follow the *Chicago Manual of Style*, with these choices:

- No em dashes. Use a comma, parentheses, a colon, a semicolon, or two sentences.
- Straight quotes and apostrophes (`"` and `'`), so text can be pasted into code.
- A serial comma in lists of three or more.
- A comma after "e.g." and "i.e.", though "for example" and "that is" usually read
  better.
- Sentence case for headings and titles.
- A hyphen in a compound before a noun (a cross-platform toolkit), and none after it
  (the toolkit is cross platform).

## Write examples

`scripts/check-docs.py` type-checks every `python` block in the docs, the README, and
the docstrings with `mypy --strict`, and runs `pn lint` on the complete ones:

```bash
uv run --group docs python scripts/check-docs.py [path ...]
```

A block that contains `import pythonnative as pn` has to be complete: everything it
uses is defined in it. A shorter fragment may use names that the page introduced
earlier, but its calls, props, and styles are still checked. Annotate functions, as
you would in an app, and keep lines to 88 characters.

When a block is meant to be wrong, say so on the line before it. Readers don't see the
comment:

```markdown
<!-- check-docs: skip, it shows the error -->
```

### Make an example live

Add `live` to a complete block, and readers can run it on the page and edit it:

````markdown
```python live="counter-basic" height="180" alt="A count of 0 above a button"
import pythonnative as pn


@pn.component
def Counter() -> pn.Node:
    count, set_count = pn.use_state(0)
    return pn.Button(f"Count: {count}", on_press=lambda: set_count(count + 1))
```
````

| Attribute | What it's for |
| --- | --- |
| `live` | A name that's unique in the docs, starting with the page's name |
| `height` | The window's height in points. Its width is always 320. |
| `alt` | What the picture shows, for readers who can't see it |
| `title` | A file name to show above the code |

The page shows the component named `App`, or else the last component in the block. Until the reader
presses **Run it live**, it shows a picture. Take the pictures after you add or
change an example, and commit them:

```bash
uv run --group docs --with playwright python scripts/capture-docs.py counter-basic
```

The script runs the example in the same runtime the site uses, in light and dark mode.
It fails if the example raises an error, and CI runs all of them. Design for both
modes: take colors from [`use_theme`][pythonnative.use_theme], or set both the
background and the text.

Use a live example when seeing or touching the result teaches something. Camera code,
network calls, and native-only features are better as ordinary blocks.

### Other blocks

- Name the language of every block: `bash`, `toml`, `swift`, `kotlin`, `text`.
- Put commands and their output in separate blocks, without a `$` prompt.
- Add `title="app/main.py"` when it matters which file the code goes in.
- Use tabs (`=== "iOS"`) for alternatives that a reader chooses between.

## Link to the API

Link the first mention of an API name on a page, and use plain backticks after that:

```markdown
[`use_state`][pythonnative.use_state] remembers a value between renders.
```

Link other pages with relative paths, such as `[Styling](../guides/styling.md)`. The
strict build fails on a link to a page or a name that doesn't exist, and prints a
message about a missing heading.

## Call things out sparingly

Use an admonition for something a reader would be sorry to miss, at most a couple on a
page:

```markdown
!!! warning "Upload early"
    The stores review an app's first version by hand.

??? info "Why it works this way"
    Collapsed until the reader opens it.
```

Use `>` only to quote someone.

## Write docstrings

The API reference is generated from docstrings, and editors show them as you type. The
first line matters most, because it also appears in the
[API index](../api/pythonnative.md).

```python
def use_state(initial=None):
    """Remember a value, and re-render when it changes.

    The value belongs to one instance of the component and lasts as long as
    it's mounted. Setting an equal value does nothing.

    Args:
        initial: The first value, or a function that returns it. The function
            runs on the first render only.

    Returns:
        A ``(value, setter)`` pair. The setter takes a new value, or a function
        from the current value to the next.

    Raises:
        RuntimeError: If called outside a component.

    Example:
        ```python
        import pythonnative as pn

        @pn.component
        def Counter() -> pn.Node:
            count, set_count = pn.use_state(0)
            return pn.Button(f"{count}", on_press=lambda: set_count(count + 1))
        ```
    """
```

- Start with one plain sentence that ends in a period and says what the name is for.
  A component or a value can be a noun phrase: "A container that scrolls".
- Leave types out. The reference takes them from the annotations.
- Order the sections `Args`, `Returns`, `Yields`, `Raises`, `Note`, `Warning`, and
  `Example`, and skip the ones you don't need.
- Document attributes in the class's docstring, under `Attributes`.
- Start each module with a sentence that says what it's for.
- Give private helpers one line. They don't appear on the site.

When you add a public name, list it in `docs/api/pythonnative.md`. When you add a
component, give it a page in `docs/api/components/` and a tile in
`docs/api/components.md`. The build warns if a public name, a style property, or a `pn`
command isn't documented.

## Comment the reasons

A comment explains what the code can't: a constraint, a trade-off, an ordering that
matters, or a link to a platform bug. Don't narrate the next line, and don't leave a
TODO without an issue.

## Build the site

```bash
uv run --group docs mkdocs serve           # preview at localhost:8000
uv run --group docs mkdocs build --strict  # what CI runs
```

The theme, the home page, and the live-example runtime are in `docs/_site/`, and the
styles are in `docs/assets/site/`.

## Next steps

- [Contributing](contributing.md): set up the repository and open a pull request
- [Playground](../playground.md): try an example before you add it
