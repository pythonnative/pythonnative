# Examples

Each of these pages takes something most apps need and does it properly. The examples run right here: press
**Run it live** on one, change the code, and see what happens.

<div class="pn-gallery" markdown>

<a class="pn-tile" href="hello-world/" markdown="span"><span class="pn-tile__stage">![](assets/screens/hello-world-greeting-light.webp#only-light){ width="320" loading=lazy } ![](assets/screens/hello-world-greeting-dark.webp#only-dark){ width="320" loading=lazy }</span><span class="pn-tile__name">Hello world</span><span class="pn-tile__text">The smallest app, and a greeting that knows your name.</span></a>
<a class="pn-tile" href="counter/" markdown="span"><span class="pn-tile__stage">![](assets/screens/counter-stepper-light.webp#only-light){ width="320" loading=lazy } ![](assets/screens/counter-stepper-dark.webp#only-dark){ width="320" loading=lazy }</span><span class="pn-tile__name">Counter</span><span class="pn-tile__text">A stepper with limits that repeats while you hold it.</span></a>
<a class="pn-tile" href="forms/" markdown="span"><span class="pn-tile__stage">![](assets/screens/forms-validation-light.webp#only-light){ width="320" loading=lazy } ![](assets/screens/forms-validation-dark.webp#only-dark){ width="320" loading=lazy }</span><span class="pn-tile__name">Forms</span><span class="pn-tile__text">Errors at the right moment, sending, and the return key.</span></a>
<a class="pn-tile" href="lists/" markdown="span"><span class="pn-tile__stage">![](assets/screens/lists-select-light.webp#only-light){ width="320" loading=lazy } ![](assets/screens/lists-select-dark.webp#only-dark){ width="320" loading=lazy }</span><span class="pn-tile__name">Lists</span><span class="pn-tile__text">Search, delete with an undo, and select several rows.</span></a>
<a class="pn-tile" href="navigation/" markdown="span"><span class="pn-tile__stage">![](assets/screens/navigation-steps-light.webp#only-light){ width="320" loading=lazy } ![](assets/screens/navigation-steps-dark.webp#only-dark){ width="320" loading=lazy }</span><span class="pn-tile__name">Navigation</span><span class="pn-tile__text">Sign-in, a few questions in a row, and deleting a record.</span></a>
<a class="pn-tile" href="collapsing-header/" markdown="span"><span class="pn-tile__stage">![](assets/screens/collapsing-header-light.webp#only-light){ width="320" loading=lazy } ![](assets/screens/collapsing-header-dark.webp#only-dark){ width="320" loading=lazy }</span><span class="pn-tile__name">Collapsing header</span><span class="pn-tile__text">A header that hides as you scroll, on the UI thread.</span></a>
<a class="pn-tile" href="fieldnotes/" markdown="span"><span class="pn-tile__stage">![](assets/screens/fieldnotes-store-light.webp#only-light){ width="320" loading=lazy } ![](assets/screens/fieldnotes-store-dark.webp#only-dark){ width="320" loading=lazy }</span><span class="pn-tile__name">Field Notes</span><span class="pn-tile__text">A tour of a complete app, from its database to its tests.</span></a>

</div>

## Start from a whole screen

The [playground](playground.md) has room for more code, and what you write there gets a link you can share. Start from one of
these:

- [Habits](playground.md#example=habits): cards, a gradient, and a progress bar that springs. It's the app on the home page.
- [Tasks](playground.md#example=tasks): typing, checking off, and rows that fade and slide into place.
- [Recipes](playground.md#example=recipes): two tabs, with a list that opens a recipe on its own screen.
- [Drag](playground.md#example=drag): a card you can throw, and springs that catch it.
- [Counter](playground.md#example=counter): almost nothing, for starting something of your own.

## Find an example of one thing

| To see | Look at |
| --- | --- |
| Any single component, live | [Components](api/components.md) |
| Rows, columns, footers, and grids | [Layout](guides/layout.md) |
| Colors, dark mode, shadows, and text | [Styling](guides/styling.md) |
| State that's shared, saved, or undone | [State](guides/state.md) |
| Loading data, with its waiting and its failures | [Async and data](guides/async.md) |
| Springs, gestures, and layout animations | [Motion](guides/motion.md) and [Gestures](guides/gestures.md) |
| The camera, maps, notifications, and purchases | [Capabilities](guides/capabilities/index.md) |

## Read a complete app { #complete-apps }

These are in the repository's
[`examples`](https://github.com/pythonnative/pythonnative/tree/main/examples) directory:

- **[Field Notes](https://github.com/pythonnative/pythonnative/tree/main/examples/fieldnotes)** is a journal with photos, voice
  notes, a map, reminders, and live sync. It keeps working offline. [Take the tour](examples/fieldnotes.md).
- **[Inbox](https://github.com/pythonnative/pythonnative/tree/main/examples/inbox)** is an issue tracker with 2,000 rows of
  different heights, search as you type, and edits that show at once and roll back if saving fails. It's also the example to read
  if you're writing a native extension, because it uses
  [one](https://github.com/pythonnative/pythonnative/tree/main/examples/inbox-extension).
- **[The feature catalog](https://github.com/pythonnative/pythonnative/tree/main/examples/e2e-suite)** has a screen per
  feature. PythonNative's own tests run it on both platforms, so it's a good place to check how something is called.

To run one, clone the repository, go to its directory, and start the preview:

```bash
git clone https://github.com/pythonnative/pythonnative
cd pythonnative/examples/fieldnotes
pn preview
```

Inbox needs its extension built first. Its
[README](https://github.com/pythonnative/pythonnative/blob/main/examples/inbox/README.md) has the command.

## Use an example in your own project

Any example here works as an app. Create a project, put the code in `app/main.py`, and make sure the last component is called
`App`:

```bash
pn init my_app
cd my_app
pn preview
```

## Next steps

- [Get started](getting-started.md) if you haven't installed PythonNative yet.
- [Follow the tutorial](tutorial.md) to build one app from start to finish.
- [Try the playground](playground.md) if you want to write something before you install anything.
