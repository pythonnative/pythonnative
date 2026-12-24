# Async runtime

Your Python code runs on one standard `asyncio` event loop, on its own thread, the application
thread.
Any asyncio library works there. What PythonNative adds is ownership: a task
started from a component belongs to it, and is canceled when it unmounts.

| To | Use |
| --- | --- |
| Start async work from ordinary code | [`run_async`][pythonnative.run_async] |
| Keep a task going after its component is gone | [`run_application_task`][pythonnative.runtime.run_application_task] |
| Own a group of tasks yourself | [`TaskScope`][pythonnative.runtime.TaskScope] |
| Call back in from another thread | [`call_threadsafe`][pythonnative.runtime.call_threadsafe] |
| Wait for a result in a script or a test | [`run_blocking`][pythonnative.run_blocking] |

A slow synchronous call holds up everything else on the loop, so move blocking
work to a thread with `asyncio.to_thread`.

::: pythonnative.runtime
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Async and data](../guides/async.md): how this fits into an app
- [Lifecycle](../concepts/lifecycle.md): when a component's tasks end
