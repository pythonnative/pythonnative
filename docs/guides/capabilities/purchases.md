# In-app purchases

Sell upgrades, consumables, and subscriptions through the App Store and Google Play. The same code handles
both, and off a device a fake store stands in for them, so you can build and test the whole flow before you
have a developer account.

Here's an unlock you can buy. Nothing here is a real store, so press the button:

```python live="purchases-pro" height="340" alt="A card offering Pro for $4.99 with a buy button"
from decimal import Decimal

import pythonnative as pn
from pythonnative.purchases import Product, Purchases, fake_store

fake_store.set_products(
    [Product("pro", "Pro", "Unlimited plants", Decimal("4.99"), "USD", "$4.99", "one_time")]
)


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    price, set_price = pn.use_state("")
    owned, set_owned = pn.use_state(False)

    async def load() -> None:
        products = await Purchases.products(["pro"])
        set_price(products[0].display_price if products else "")

    async def buy() -> None:
        result = await Purchases.purchase("pro")
        if result.status == "purchased" and result.transaction is not None:
            set_owned(True)
            await Purchases.finish(result.transaction)

    pn.use_effect(load, [])
    return pn.Column(
        pn.Icon("sprout", size=44, color=colors.success),
        pn.Text("Pro", style=pn.style(font_size=28, bold=True, color=colors.text)),
        pn.Text("Track unlimited plants", style=pn.style(color=colors.text_secondary)),
        pn.Text("Thank you!", style=pn.style(color=colors.success))
        if owned
        else pn.Button(f"Buy for {price}", on_press=buy, disabled=not price),
        style=pn.style(flex=1, gap=12, align_items="center", justify_content="center"),
    )
```

On a device, the same `buy` opens the store's own sheet, and setting up `fake_store` does nothing.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["purchases"]
```

There's no permission to declare. You create the products in App Store Connect and the Play Console, with the
same ID in both if you can, and refer to them by that ID. Purchases need iOS 15 or later. Your app can still
support older versions, where `Purchases.is_available()` returns `False`.

## Show what's for sale

Ask the store for names and prices, and never write a price in your code: it differs by country and
currency.

```python
products = await Purchases.products(["pro", "tip"])
for product in products:
    print(product.title, product.description, product.display_price)
```

A product the store doesn't know is left out of the list. That's also what happens before the store has
approved it, so handle an empty list, and check
[`is_available`][pythonnative.purchases.Purchases.is_available] to tell the user that this device can't buy
anything at all.

## Deliver, then finish

A [`PurchaseResult`][pythonnative.purchases.PurchaseResult] has one of three statuses, and none is an error:

| `status` | What to do |
| --- | --- |
| `"purchased"` | Unlock it, save that, and then call `finish` with the transaction |
| `"pending"` | Say it's waiting. A parent may have to approve it, or a payment may have to clear. The transaction comes later, through `on_update` |
| `"cancelled"` | Nothing. The user closed the sheet |

[`finish`][pythonnative.purchases.Purchases.finish] tells the store that you delivered. Call it only after
you've saved the purchase, because until then the store keeps offering you the transaction, and that's what
saves you if the app crashes in between.

!!! warning "Google refunds what you don't finish"

    An unfinished purchase is refunded after three days on Google Play.

A handler belongs to the component whose button started it, and is canceled if that component unmounts. If
buying Pro replaces the button's screen, run the purchase as an application task so that `finish` still
happens:

```python
from pythonnative.runtime import run_application_task

pn.Button("Buy", on_press=lambda: run_application_task(buy()))
```

For something that can be bought again, such as a tip or a pack of coins, finish it with
`consume=True`. Google Play needs that, and the App Store ignores it.

## Listen for purchases that arrive later

Some transactions don't come from a `purchase` call: an approval that took a day, a purchase on another
device, a refund, or one that was never finished. Subscribe once, near the root of your app:

```python
import pythonnative as pn
from pythonnative.purchases import Purchases, Transaction


async def deliver(transaction: Transaction) -> None:
    await pn.AsyncStorage.set_json("pro", not transaction.revoked)
    if not transaction.revoked:
        await Purchases.finish(transaction)


@pn.component
def Shop() -> pn.Node:
    pn.use_effect(lambda: Purchases.on_update(deliver), [])
    return pn.Text("Shop")
```

Transactions that came before you subscribed are kept for you. Send every purchase through one `deliver`
function, whether it came from a button or from here, and you have one place to get right.

## Restore on a new device

```python
async def restore() -> None:
    for transaction in await Purchases.restore():
        await deliver(transaction)
```

Apple expects a visible "Restore purchases" button. Call `restore` from that button and not at launch,
because iOS may ask the user to sign in.

## Verify on your server

For anything worth stealing, send `transaction.token` to your server and check it with the store there. On
iOS the token is a signed JWS, and `transaction.verified` also tells you whether the device's own check
passed. On Android the token goes to the Google Play Developer API, and `verified` is always `False`, because
the device can't check.

## Where it works

| | iOS | Android |
| --- | --- | --- |
| Real purchases | iOS 15 and later | Devices with Google Play, from a build that Play signed |
| `product.kind` | `consumable`, `non_consumable`, or `subscription` | `one_time` or `subscription`. Play doesn't say whether a product can be consumed |
| Refunds | Arrive through `on_update` with `revoked=True` | Go only to your server |
| Subscriptions | The product's plan | The product's first offer, at the price of its last phase |

The browser preview uses `fake_store`, which sells nothing until you give it products. PythonNative Go can't
load yours, because they belong to your app's own ID, so test with your own build.

## Handle errors

`products`, `purchase`, `restore`, and `finish` raise
[`NativeModuleError`][pythonnative.native_modules.NativeModuleError]:

| `code` | What happened |
| --- | --- |
| `unknown_product` | The store has no product with that ID |
| `purchase_failed` | The store refused, or another purchase is in progress |
| `restore_failed` | iOS: the App Store couldn't sync |
| `unavailable` | Android: there's no connection to Google Play, even after retrying |
| `store_error` | Android: a request to Google Play failed |
| `unsupported` | iOS is older than 15 |

## Test it

[`fake_store`][pythonnative.purchases.fake_store] answers at once and never charges anyone. Say what's for
sale and how the next purchase ends:

```python
from decimal import Decimal

from app.main import App

from pythonnative.purchases import Product, fake_store
from pythonnative.testing import render, wait_for

PRO = Product("pro", "Pro", "Unlimited plants", Decimal("4.99"), "USD", "$4.99", "one_time")


def test_buying_pro() -> None:
    fake_store.reset()
    fake_store.set_products([PRO])
    result = render(App())
    result.press(wait_for(lambda: result.get_by_text("Buy for $4.99")))
    assert wait_for(lambda: result.get_by_text("Thank you!"))
    assert len(fake_store.finished) == 1


def test_canceling() -> None:
    fake_store.reset()
    fake_store.set_products([PRO])
    fake_store.set_outcome("cancelled")
    result = render(App())
    result.press(wait_for(lambda: result.get_by_text("Buy for $4.99")))
    assert result.query_by_text("Thank you!") is None
```

`set_outcome` also takes a `NativeModuleError` to raise, `set_available(False)` closes the store, and
`push_update("pro")` completes a purchase from outside the app, as an approval would.

The fake store tells you that your code is right, not that your products are set up. Before you ship, buy
something with a sandbox account on iOS and from a Play test track on Android. In between, Xcode can serve
products from a `.storekit` file, but only when you launch the app from Xcode with **StoreKit Configuration**
set in the scheme. An app that `pn run` started doesn't see it.

## Next steps

- [Field Notes](../../examples/fieldnotes.md) has a complete Pro screen, with a line for every way the store
  can let you down.
- [Release your app](../building-for-release.md), which both stores need before they sell anything.
- [Gate a feature with Face ID](biometrics.md) if what you sell is private.
- [`pythonnative.purchases`](../../api/purchases.md) has every type and method.
