---
title: Playground
description: Write PythonNative code in your browser and run it live, with no install. Python and the renderer core both run in the page.
hide:
  - navigation
  - toc
---

# Playground

Write a PythonNative app here and it runs as you type, with component state
kept across edits. Nothing is installed and nothing leaves the page: Python
runs as WebAssembly, beside the same [renderer core](concepts/architecture.md#the-renderer-core)
that ships in iOS and Android apps. The first run downloads about 5 MB.

<div class="pn-playground" markdown>

<div data-example="habits" data-title="Habits: components and theming" markdown>

```python title="habits.py"
--8<-- "docs/_site/apps/habits.py"
```

</div>

<div data-example="counter" data-title="Counter: state" markdown>

```python title="counter.py"
--8<-- "docs/_site/apps/counter.py"
```

</div>

<div data-example="tasks" data-title="Tasks: input and layout animations" markdown>

```python title="tasks.py"
--8<-- "docs/_site/apps/tasks.py"
```

</div>

<div data-example="drag" data-title="Drag: gestures and springs" markdown>

```python title="drag.py"
--8<-- "docs/_site/apps/drag.py"
```

</div>

<div data-example="recipes" data-title="Recipes: tabs, a stack, and a list" markdown>

```python title="recipes.py"
--8<-- "docs/_site/apps/recipes.py"
```

</div>

</div>

## What works here

Components, hooks, layout, navigation, gestures, and motion behave as they do
under [`pn preview`](guides/browser-preview.md), because this page is the
preview with Python moved into it. It draws browser widgets, so fonts and
platform controls look different from a device.

Three things need the real toolchain: files under `app/assets/`, packages from
PyPI, and requests to servers that don't allow cross-origin access. When you
outgrow this page, [create a project](getting-started.md).
