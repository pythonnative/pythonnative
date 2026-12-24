# Networking

[`pn.fetch`][pythonnative.fetch] makes HTTP requests, and [`pn.WebSocket`][pythonnative.WebSocket]
keeps a connection open. Both are included, and requests to the internet need no permission.

## Load some JSON

```python
from typing import Any

import pythonnative as pn


async def load_repo(name: str) -> dict[str, Any]:
    response = await pn.fetch(f"https://api.github.com/repos/{name}")
    response.raise_for_status()
    repo: dict[str, Any] = response.json()
    return repo


@pn.component
def RepoCard(name: str) -> pn.Node:
    repo = pn.use_query(lambda: load_repo(name), [name])
    if repo.error is not None:
        return pn.Button("Couldn't load. Try again", on_press=repo.refetch)
    if repo.data is None:
        return pn.ActivityIndicator()
    return pn.Column(
        pn.Text(name, style=pn.style(font_size=20, bold=True)),
        pn.Text(f"{repo.data['stargazers_count']} stars"),
        style=pn.style(padding=24, gap=8),
    )
```

Keep the request in a plain function, as `load_repo` does here, and let
[`use_query`](async.md#load-data-with-use_query) decide when to call it. The function is then easy to
test and reuse.

The response has a `status`, `ok` (true for 200 to 299), `headers`, and the raw `content`, along with
`text()` and `json()`. Look up a header with the capitalization your server uses.

## Send data

A dictionary as the `body` is sent as JSON. `params` go in the query string, and you can add any
headers you need:

```python
response = await pn.fetch(
    "https://api.example.com/trips",
    method="POST",
    params={"notify": "friends"},
    headers={"Authorization": f"Bearer {token}"},
    body={"name": "Coast walk", "days": 3},
)
```

For JSON that isn't an object, such as a list, encode it yourself and say what it is:

```python
await pn.fetch(
    url,
    method="PUT",
    headers={"Content-Type": "application/json"},
    body=json.dumps([3, 1, 2]),
)
```

Most apps talk to one server, so put the address, the token, and the error handling in one place:

```python
async def call(path: str, method: str = "GET", body: dict[str, Any] | None = None) -> Any:
    response = await pn.fetch(
        f"https://api.example.com{path}",
        method=method,
        headers={"Authorization": f"Bearer {session.get().token}"},
        body=body,
    )
    response.raise_for_status()
    return response.json()
```

Keep the token itself in [`SecureStore`][pythonnative.SecureStore], and load it into your session when
the app starts.

## Handle failures

On a phone, requests fail often: an elevator, a train, a captive portal. Four things can go wrong, and
each deserves a different message. Turn the exception into a sentence in one place:

```python
import http.client
import json


def explain(error: BaseException) -> str:
    match error:
        case pn.HTTPError(status=401):
            return "Sign in again."
        case pn.HTTPError():  # the server answered with an error status
            return "The server had a problem."
        case TimeoutError():  # nothing arrived in time
            return "That took too long."
        case json.JSONDecodeError():  # an answer, but not from your API
            return "Got an unexpected answer."
        case OSError() | http.client.HTTPException():  # no connection, or it dropped
            return "You seem to be offline."
    return "Something went wrong."
```

A query keeps the exception in `error`, so a component can show the sentence beside a way to try again:

```python
@pn.component
def Trips() -> pn.Node:
    trips = pn.use_query(lambda: call("/trips"))
    if trips.error is not None:
        return pn.Column(
            pn.Text(explain(trips.error)),
            pn.Button("Try again", on_press=trips.refetch),
        )
    return pn.Text(f"{len(trips.data or [])} trips")
```

- **An error status isn't an exception** until you call `raise_for_status`. The
  [`HTTPError`][pythonnative.HTTPError] it raises has the `status` and the `body`.
- **Check for `TimeoutError` before `OSError`.** It's a kind of `OSError`, so the other order would never
  reach it.

`timeout=` is 30 seconds unless you change it. It limits each wait for the server, so a response that
keeps trickling in can take longer in total. To limit the whole request, wrap it:

```python
async with asyncio.timeout(10):
    trips = await call("/trips")
```

[`use_net_info`][pythonnative.use_net_info] tells you whether the device has a connection, which is
useful for a banner. Don't use it to decide whether to try: only the request itself can say if the
server is reachable.

```python
@pn.component
def OfflineBanner() -> pn.Node:
    connection = pn.use_net_info()
    return None if connection["is_connected"] else pn.Text("Offline. Showing saved trips.")
```

### Canceling

When a component unmounts or a query's inputs change, your code stops waiting for the response and
never sees it. The request itself has already gone out, and continues in the background until the
server answers or it times out. So canceling a `POST` doesn't mean the server didn't get it.

To let a save finish after its screen closes, see
[Know what gets canceled](async.md#know-what-gets-canceled).

## Upload files { #uploads }

`files=` sends a form with attachments, the way a web page does. A file can be a `Path`, `bytes`, or a
tuple of a file name, the content, and its type. The `body` dictionary becomes the form's other
fields:

```python
import http.client
from pathlib import Path

import pythonnative as pn


@pn.component
def PhotoUpload(photo: Path) -> pn.Node:
    progress, set_progress = pn.use_state(0.0)
    status, set_status = pn.use_state("")

    async def upload() -> None:
        try:
            response = await pn.fetch(
                "https://api.example.com/photos",
                method="POST",
                body={"caption": "Trailhead"},
                files={"photo": photo},
                on_upload_progress=lambda sent, total: set_progress(sent / total),
            )
            response.raise_for_status()
            set_status("Uploaded")
        except (OSError, http.client.HTTPException, pn.HTTPError):
            set_status("The upload didn't finish.")

    return pn.Column(
        pn.ProgressBar(value=progress),
        pn.Button("Upload", on_press=upload),
        pn.Text(status),
        style=pn.style(padding=24, gap=12),
    )
```

The whole form is built in memory before it's sent, so send large videos in pieces if your server
supports it.

## Download a large file

With `stream=True`, `fetch` returns as soon as the headers arrive, and you read the body in pieces
rather than holding it all in memory:

```python
async def download(url: str, name: str) -> Path:
    destination = pn.FileSystem.path(name)
    response = await pn.fetch(url, stream=True)
    response.raise_for_status()
    with destination.open("wb") as file:
        async for chunk in response.chunks():
            file.write(chunk)
    return destination
```

Canceling this one does stop the transfer: the connection closes when the loop ends for any reason.
To show progress, add up the chunks and compare the sum with `response.headers["Content-Length"]`,
if the server sends it. Header names are matched exactly, including their case. `await response.read()` collects the rest in one go, and
`await response.close()` gives up on it.

[`FileSystem.path`][pythonnative.native_modules.file_system.FileSystem.path] gives a place in the
app's own storage.

## Stay connected with a WebSocket

`async with` opens the connection and closes it at the end. Iterating gives you each message as it
arrives:

```python
import pythonnative as pn


@pn.component
def Scores(match_id: int) -> pn.Node:
    lines, set_lines = pn.use_state(tuple[str, ...]())

    async def follow() -> None:
        async with pn.WebSocket("wss://example.com/live") as socket:
            await socket.send_json({"subscribe": match_id})
            async for message in socket:
                line = str(message)
                set_lines(lambda current: (*current[-49:], line))

    pn.use_focus_effect(follow, [match_id])
    return pn.Text("\n".join(lines))
```

[`use_focus_effect`][pythonnative.use_focus_effect] connects while the screen is visible and
disconnects when it's covered. Text messages arrive as `str` and binary ones as `bytes`.

The loop ends quietly when the server closes the connection normally. Otherwise it raises
[`WebSocketClosed`][pythonnative.WebSocketClosed], whose `code` and `reason` say why. A connection
that dropped has the code 1006. The socket pings the server every 30 seconds to notice when that has
happened; change the interval with `heartbeat=`.

### Reconnect

Phones change networks all day, so a connection you want to keep needs a loop around it. Wait longer
after each failure, and start over once one succeeds:

```python
async def follow_forever(url: str, on_message: Callable[[str], None]) -> None:
    wait = 1.0
    while True:
        try:
            async with pn.WebSocket(url) as socket:
                wait = 1.0
                async for message in socket:
                    on_message(str(message))
        except (OSError, EOFError, pn.WebSocketError):
            pass  # connect again below
        await asyncio.sleep(wait)
        wait = min(wait * 2, 60.0)
```

After reconnecting, ask the server for what you missed. Messages sent while you were away don't
arrive on their own.

## Work with a development server

`localhost` on a phone is the phone. To reach a server on your computer, make it listen on all
interfaces and use your computer's address on the network, such as `http://192.168.1.20:8000`. iOS
asks for permission to use the local network the first time. Development builds include the text it
shows; a release build that talks to devices nearby [needs its own](configuration.md).

The Network panel in [DevTools](devtools.md) shows every `pn.fetch` request with its headers, a
preview of the bodies, and how long it took.

For a server with a certificate that devices don't trust, such as one from your company's own
authority, build an SSL context and set it once. `fetch` and `WebSocket` both use it:

```python
import ssl

from pythonnative.net import set_default_ssl_context

set_default_ssl_context(ssl.create_default_context(cadata=COMPANY_CA_PEM))
```

## When you need more

`fetch` opens a new connection for each request and speaks HTTP/1.1. For connection pooling, HTTP/2,
or a client library that depends on them, add `httpx` to your
[packages](pypi-packages.md). It works on the same event loop, but its requests don't appear in
DevTools.

Transfers stop when the system suspends the app. [Background tasks](capabilities/background.md)
covers work that has to happen later.

## Next steps

- [Async and data](async.md): loading states, saving, and sharing results between screens.
- [Handling errors](error-boundaries.md): what happens to an error you don't catch.
- [Field Notes](../examples/fieldnotes.md): a complete app that syncs over a WebSocket and uploads
  attachments.
- [Network API](../api/net.md): every parameter of `fetch`, `Response`, and `WebSocket`.
