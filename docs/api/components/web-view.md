# WebView

Shows a web page, or HTML you provide, inside your app.

```python
import pythonnative as pn

PAGE = """
<button onclick="window.pythonnative.postMessage('paid')">Pay</button>
"""


@pn.component
def Checkout() -> pn.Node:
    status, set_status = pn.use_state("Waiting")
    return pn.Column(
        pn.Text(status),
        pn.WebView(html=PAGE, on_message=set_status, style=pn.style(flex=1)),
        style=pn.style(flex=1),
    )
```

- Page JavaScript talks to Python through `window.pythonnative.postMessage(text)`, which calls `on_message`.
- In the other direction, use a `ref` and [`WebViewHandle.eval_js`][pythonnative.WebViewHandle].
- A `WebView` has no size of its own. Give it `flex=1` or a height.

## Reference

::: pythonnative.components.WebView
    options:
      heading_level: 3

## See also

- [`Linking`][pythonnative.Linking]: open a page in the browser instead
