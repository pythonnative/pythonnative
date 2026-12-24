# Field Notes, a complete app

Field Notes is a field journal you could keep. Entries have photos, voice notes, and video. A map shows where
you wrote them, a reminder brings you back to one, and two devices can share a journal live. It works with no
connection, and says so when there isn't one.

It's about 5,000 lines of Python with no native code of its own, and it's in the repository, so you can run it,
break it, and copy from it. This page walks through the parts most worth copying.

## Run it

```bash
git clone https://github.com/pythonnative/pythonnative
cd pythonnative/examples/fieldnotes
pn preview      # In the browser. Use `pn run ios` or `pn run android` for a device.
```

To see two devices share a journal, run `python server.py` in the same directory, and enter its address in the
app under **Settings > Sync server**. The
[README](https://github.com/pythonnative/pythonnative/tree/main/examples/fieldnotes) lists the address to use
from each kind of device, and what a simulator can't show.

## Keep screens and work apart

```text
app/
├── main.py          The navigators, deep links, and App
├── models.py        Frozen dataclasses, including the store's Snapshot
├── database.py      The SQLite file, its migrations, and its thread
├── repository.py    All the SQL
├── journal.py       The store, and every action that changes it
├── protocol.py      What crosses the network, and who wins a conflict
├── syncing.py       The live connection
├── transfers.py     Uploads and downloads
├── services.py      The sync client and the background task
├── pro.py           The Pro unlock
├── reminders.py     Notifications that link to an entry
├── geo.py           Position fixes and map regions
├── errorlog.py      The log of errors on disk
└── ui/              Screens, and the theme and widgets they share
```

Only `ui/` and `main.py` know about screens. That's what lets the system start the app
for a background sync, with no screen at all, and it's why most of the tests don't need one either.

## Put state in one store, and replace it whole

Everything the screens read is one frozen dataclass, `Snapshot`, in a [`pn.Store`][pythonnative.Store]. To
change it, an action writes to the database and then puts a new snapshot in the store. Each screen selects the
part it needs, and renders again only when that part changes.

Here's the pattern without the database:

```python live="fieldnotes-store" height="380" alt="A journal with two entries and a button to add one"
from dataclasses import dataclass, replace

import pythonnative as pn


@dataclass(frozen=True)
class Snapshot:
    entries: tuple[str, ...] = ("Heron at the mill", "First frost")


store = pn.Store(Snapshot())


def add_entry() -> None:
    title = f"Entry {len(store.get().entries) + 1}"
    store.update(lambda state: replace(state, entries=(title, *state.entries)))


@pn.component
def Header() -> pn.Node:
    count = pn.use_store(store, lambda state: len(state.entries))
    return pn.Text(f"{count} entries", style=pn.style(font_size=28, bold=True))


@pn.component
def Entries() -> pn.Node:
    colors = pn.use_theme().colors
    entries = pn.use_store(store, lambda state: state.entries)
    card = pn.style(padding=16, border_radius=12, background_color=colors.surface)
    return pn.Column(
        [pn.View(pn.Text(title), key=title, style=card) for title in entries],
        style=pn.style(gap=8),
    )


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    return pn.ScrollView(
        Header(),
        Entries(),
        pn.Button("Add an entry", on_press=add_entry),
        style=pn.style(flex=1, background_color=colors.background),
        content_container_style=pn.style(padding=20, gap=16),
    )
```

In the real app, `Journal` owns the store, and an action looks like this:

```python title="app/journal.py"
async def create_entry(self, draft: EntryDraft) -> Entry:
    now = time.time()
    entry = await self.repository.create(
        uuid.uuid4().hex, draft, now=now, device=self.snapshot.settings.device_id
    )
    await self.refresh()
    self.announce_change()
    return entry
```

`refresh` reads the entries back from the database into the store. Because the store changes only after the
write succeeds, a screen can't show an entry that wasn't saved.

## Give SQLite a thread of its own

`sqlite3` from the standard library works on both platforms. A connection belongs to the thread that opened it,
though, and a slow disk shouldn't hold up the thread that renders. So one connection lives on one worker thread,
and everyone else sends it functions to call:

```python title="app/database.py"
async def run(self, work: Callable[[sqlite3.Connection], T]) -> T:
    def call() -> T:
        return work(self._connect())

    return await asyncio.get_running_loop().run_in_executor(self._executor, call)
```

The executor has a single worker, so reads and writes take turns and need no locks.

An app that people have installed has old databases in the field. Each item in `MIGRATIONS` is a script that
moves the schema up one version, and SQLite's own `user_version` remembers how far a file has come:

```python title="app/database.py"
def migrate(connection: sqlite3.Connection) -> None:
    version: int = connection.execute("PRAGMA user_version").fetchone()[0]
    for number, script in enumerate(MIGRATIONS[version:], start=version + 1):
        connection.executescript(
            f"BEGIN; {script} PRAGMA user_version = {number}; COMMIT;"
        )
```

Only ever add to the end of that list. The scripts before it have already run on someone's phone.

## Search as someone types

The search runs in [`use_query`][pythonnative.use_query], keyed on the text and on the entries:

```python title="app/ui/journal_screen.py"
deferred = pn.use_deferred_value(search)
results: pn.QueryResult[tuple[Entry, ...]] = pn.use_query(
    lambda: journal.search(deferred), [deferred, entries], initial=()
)
```

A new keystroke cancels the search before it. An entry that arrives from another device runs the current search
again, so the results on screen are never out of date.

## Start on the right screen { #start-on-the-right-screen }

An entry's screen has a path, which makes it a deep link:

```python title="app/main.py"
Root = pn.StackNavigator(
    pn.Screen(Tabs, header_shown=False),
    pn.Screen(EntryScreen, title="Entry", path="entries/{id}"),
    pn.Screen(EditorScreen, title="New entry", path="new"),
    pn.Screen(CaptureScreen, title="Capture"),
    pn.Screen(MediaScreen, title="Attachment"),
    pn.Screen(ProScreen, title="Field Notes Pro", path="pro"),
    pn.Screen(ErrorLogScreen, title="Error log"),
)
```

A reminder carries that link in its `data`. If a tap on one is what launched the app, the first navigation state
is built from the link, so the entry is there from the first frame with the journal beneath it for the back
button. Navigating after the first render would flash the journal first.

```python title="app/main.py"
def launch_state() -> Optional[NavigationState]:
    launch = Notifications.last_response()
    entry_id = entry_id_from(launch) if launch is not None else None
    if entry_id is None:
        return None
    return LinkTable(Root, LINK_PREFIXES).state_from_url(entry_url(entry_id))
```

`entry_id_from` checks the link against a strict pattern first, because on Android any app can start this one with
data of its choosing. And since a link can name an entry that's been deleted, `EntryScreen` has something to say
when there's nothing to show.

## Stay connected

The connection is one coroutine that runs for as long as the app does, in an effect keyed on the server's address.
Change the address, and the old connection is canceled and a new one starts. Inside, reconnecting is a loop:

```python title="app/syncing.py"
while True:
    self._publish(
        SyncStatus(phase="connecting", detail=detail, attempt=self.backoff.failures)
    )
    try:
        async with pn.WebSocket(
            url, heartbeat=self.heartbeat, open_timeout=self.open_timeout
        ) as socket:
            await self._session(socket, url)
        detail = "The server closed the connection."
    except _CONNECTION_ERRORS as error:
        detail = describe_failure(error)
    await self._wait_to_retry(detail)
```

Three choices make it behave:

- **The wait doubles** after each failure, up to a minute, and resets only once the server has answered. A server
  that accepts connections and then fails can't pull every client into a tight loop.
- **Each wait is a little random**, so a room full of phones that lost the same server doesn't come back all at once.
- **A wait can be cut short.** The network coming back, the app coming to the foreground, and the **Retry now** button
  all end it.

## Merge without losing anything

Two people can edit the same entry offline. For the text, the newer version wins, and the device's ID settles an
exact tie, so both devices end up with the same answer:

```python title="app/protocol.py"
def remote_wins(
    *, local_updated: float, local_device: str, remote_updated: float, remote_device: str
) -> bool:
    return (remote_updated, remote_device) > (local_updated, local_device)
```

Attachments merge one by one, by ID, so if both people add a photo, both photos stay.

Knowing what still has to be sent takes more than a flag. If you edit an entry while an earlier version is on its way
to the server, the acknowledgment for the old version mustn't mark the new one as sent. So each entry counts its
unsent changes, a push carries the count, and the server sends it back:

```python title="app/repository.py"
connection.execute(
    "UPDATE entries SET dirty = 0 WHERE id = ? AND dirty = ?", (entry_id, change)
)
```

If the count has moved on, nothing matches, and the entry goes out again.

## Move files in before you rely on them { #move-files-in-before-you-rely-on-them }

Cameras, recorders, and pickers all leave their file in a cache directory, which the system may empty at any time.
So the first thing `Journal.add_attachment` does is move it, off the application thread:

```python title="app/journal.py"
relative = f"attachments/{entry_id}/{attachment_id}{extension}"
target = data_directory() / relative


def store_file() -> int:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(source, target)
    return target.stat().st_size


size = await asyncio.to_thread(store_file)
```

The database stores the relative path. An iOS app's directory moves when the app is updated, so an absolute path would
stop working.

Files go to the server separately from the live connection, with [`pn.fetch`][pythonnative.fetch]. Passing `files` sends
a form, and `on_upload_progress` drives the progress bar:

```python title="app/transfers.py"
response = await pn.fetch(
    f"{base}/attachments",
    method="POST",
    body={"id": attachment.id, "entry_id": attachment.entry_id, "kind": attachment.kind},
    files={"file": (attachment.name, path, attachment.mime_type)},
    on_upload_progress=progress,
    timeout=120.0,
)
response.raise_for_status()
```

## Let some work outlive its button

When you press a button with an `async` handler, the handler belongs to the component, and it's canceled if the component
goes away. Usually that's what you want. Here, buying Pro replaces the button with a thank-you, and canceling at that
moment would leave the purchase unfinished with the store. So the purchase belongs to the app:

```python title="app/ui/pro_screen.py"
offer = PrimaryButton(
    "Purchasing..." if state.busy else f"Unlock Pro for {state.display_price}",
    lambda: run_application_task(pro.buy()),
    disabled=state.busy,
)
```

Deleting an entry works the same way, since its screen closes as it goes.

## Sync in the background

The task reuses the sync client. It makes one exchange, with a time limit that fits what iOS allows, and leaves retrying
to the system:

```python title="app/services.py"
@background.task(TASK_NAME, every=timedelta(minutes=30), requires_network=True)
async def background_sync() -> background.Result:
    await journal.load()
    url = journal.settings.server_url
    if not url:
        return background.Result.SUCCESS
    try:
        await sync_client.sync_once(url)
        await transfers.run(url)
    except (OSError, TimeoutError, pn.WebSocketError):
        return background.Result.RETRY
    return background.Result.SUCCESS
```

It calls `journal.load()` itself, because when the system starts the app for a task, no screen has done it.

## Have an answer for everything that can be missing

No signal, no camera on a simulator, no store account, no fingerprint enrolled, a permission refused: each of these is
ordinary, and each has a line on the screen that says what's going on and what to do. `describe_failure` turns a
connection error into a sentence, and `pro.py` does the same for each code the store can return.

For errors nobody expected, `main.py` installs two hooks when it's imported, so that they also cover the first render:

```python title="app/main.py"
pn.set_error_handler(journal.errors.record)
pn.set_error_fallback(error_fallback)
```

The first writes each error to a log on the device, which **Settings > Error log** shows. The second replaces a release
build's error screen with one that says the journal is safe and offers to try again. To see both, use the buttons that
fail on purpose under **Settings > Diagnostics**.

## Test the real thing

The tests in
[`tests/test_fieldnotes.py`](https://github.com/pythonnative/pythonnative/blob/main/tests/test_fieldnotes.py) render the
real app over a real SQLite file. The sync tests start the real server, stop it halfway, and watch the client come back.
Only the hardware is fake, so this one covers a tap on a reminder that launched the app:

```python title="tests/test_fieldnotes.py"
def test_a_cold_start_tap_opens_the_entry(fieldnotes: Modules) -> None:
    journal = open_journal(fieldnotes)
    entry = pn.run_blocking(
        journal.create_entry(draft(fieldnotes, title="Come back to me", body="The notes"))
    )
    register_python_module(
        "Notifications", _FakeNotifications(_response(f"fieldnotes://entries/{entry.id}"))
    )
    try:
        with render(fieldnotes.main.App()) as result:
            assert wait_for(lambda: result.get_by_text("The notes"))
            assert result.back()
            assert wait_for(lambda: result.get_by_label("Come back to me"))
    finally:
        unregister_python_module("Notifications")
```

## Next steps

- [Capabilities](../guides/capabilities/index.md) covers each device feature the app uses.
- [Testing](../guides/testing.md) explains the tools in that last example.
- [Building for release](../guides/building-for-release.md) gets an app like this one into the stores.
