# Forms

A form people don't hate has to decide when to complain, what to do while it's sending, and how to say no. This page
builds a sign-up form that gets those right, in three steps you can lift one at a time.

## Show an error after someone leaves the field

If you complain too early, the email field turns red at the first letter. If you wait for the button, people find out at
the end. The moment in between is when they move on, which `on_blur` tells you:

```python live="forms-validation" height="330" alt="A form with an email and a password field and a Create account button"
from collections.abc import Callable

import pythonnative as pn


def check_email(value: str) -> str:
    name, _, domain = value.partition("@")
    return "" if name and "." in domain else "Enter an email like ada@example.com"


def check_password(value: str) -> str:
    missing = 8 - len(value)
    return f"Add {missing} more characters" if missing > 0 else ""


@pn.component
def Field(
    label: str,
    value: str,
    on_change: Callable[[str], None],
    error: str,
    secure: bool = False,
) -> pn.Node:
    colors = pn.use_theme().colors
    left, set_left = pn.use_state(False)
    problem = error if left else ""
    border = pn.style(height=46, border_width=1, border_radius=10)
    tint = pn.style(border_color=colors.error if problem else colors.border)
    return pn.Column(
        pn.Text(label, style=pn.style(font_size=14, font_weight="600", color=colors.text)),
        pn.TextInput(
            value=value,
            on_change=on_change,
            on_blur=lambda: set_left(True),
            secure=secure,
            auto_capitalize="none",
            accessibility_label=label,
            style=[border, tint],
        ),
        pn.Text(problem, style=pn.style(font_size=13, height=18, color=colors.error)),
        style=pn.style(gap=6),
    )


@pn.component
def App() -> pn.Node:
    email, set_email = pn.use_state("")
    password, set_password = pn.use_state("")
    problems = [check_email(email), check_password(password)]
    return pn.Column(
        Field("Email", email, set_email, problems[0]),
        Field("Password", password, set_password, problems[1], secure=True),
        pn.Button("Create account", disabled=any(problems)),
        style=pn.style(flex=1, gap=8, padding=24),
    )
```

Type half an email, and move to the password. Then go back and fix it: the message goes away the moment the address is
right, because errors aren't stored anywhere. Each render checks the current text, and `left` only decides whether to
show the answer.

Two smaller things keep the form calm. The message has a fixed height even when it's empty, so the fields below don't
jump. And it says what to do next, not that the input is invalid.

## Send it, and handle a no

Sending can fail for reasons no check on the device could know, such as a name that's taken. A screen that sends something
is always in one of a few states, so store that state, and not a pile of flags that can contradict each other:

```python live="forms-submit" height="250" alt="A field for a username with a Claim it button"
import asyncio

import pythonnative as pn

TAKEN = {"ada", "grace"}


async def claim(username: str) -> None:
    await asyncio.sleep(1)  # Your request goes here.
    if username in TAKEN:
        raise ValueError(f"{username} is taken. Try {username}2.")


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    username, set_username = pn.use_state("ada")
    phase, set_phase = pn.use_state("editing")
    problem, set_problem = pn.use_state("")

    async def submit() -> None:
        set_phase("sending")
        set_problem("")
        try:
            await claim(username)
        except ValueError as error:
            set_problem(str(error))
            set_phase("editing")
        else:
            set_phase("done")

    if phase == "done":
        return pn.Column(
            pn.Icon("circle-check", size=44, color=colors.success),
            pn.Text(f"Welcome, {username}", style=pn.style(font_size=22, bold=True)),
            style=pn.style(flex=1, gap=12, align_items="center", justify_content="center"),
        )

    sending = phase == "sending"
    return pn.Column(
        pn.Text("Choose a username", style=pn.style(font_size=22, bold=True)),
        pn.TextInput(
            value=username,
            on_change=set_username,
            editable=not sending,
            auto_capitalize="none",
            style=pn.style(height=46),
        ),
        pn.Text(problem, style=pn.style(font_size=14, height=20, color=colors.error)),
        pn.Button(
            "Claiming..." if sending else "Claim it",
            on_press=submit,
            disabled=sending or not username,
        ),
        style=pn.style(flex=1, gap=10, padding=24, justify_content="center"),
    )
```

Press the button to see it refused, and then change the name. While it's sending, the button is disabled, so a second tap
can't claim twice, and the field is locked, so what's on screen is what was sent. When the server says no, everything the
user typed is still there.

`submit` is an `async` handler, and it belongs to the component. If the user leaves the screen while it's waiting, it's
canceled, and nothing tries to update a form that's gone.

## Move through it from the keyboard

On a phone, the return key should go to the next field, and the last one should send. Give each field a `ref`, and focus the
next one from `on_submit`:

```python live="forms-keyboard" height="230" alt="Two address fields, one above the other"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    street, set_street = pn.use_state("")
    city, set_city = pn.use_state("")
    saved, set_saved = pn.use_state("")
    city_field = pn.use_ref()
    box = pn.style(height=46)

    return pn.KeyboardAvoidingView(
        pn.Column(
            pn.TextInput(
                value=street,
                on_change=set_street,
                placeholder="Street",
                return_key_type="next",
                blur_on_submit=False,
                on_submit=lambda _: city_field.current.focus(),
                style=box,
            ),
            pn.TextInput(
                ref=city_field,
                value=city,
                on_change=set_city,
                placeholder="City",
                return_key_type="done",
                on_submit=lambda _: set_saved(f"Shipping to {street}, {city}"),
                style=box,
            ),
            pn.Text(saved),
            style=pn.style(gap=14, padding=24),
        ),
        style=pn.style(flex=1, justify_content="center"),
    )
```

`return_key_type` changes the word on the key, and `blur_on_submit=False` keeps the keyboard up between fields.
[`KeyboardAvoidingView`][pythonnative.KeyboardAvoidingView] makes room for the keyboard, so the field you're typing in stays in
view. Put a [`ScrollView`][pythonnative.ScrollView] inside it when a form is taller than what's left.

It's also worth asking for the right keyboard. `keyboard_type="email_address"` puts the @ within reach, and
`text_content_type` lets iOS offer a saved password or the code from a text message.

## Test the rules and the form apart

The checks are ordinary functions, so most of the cases need no screen at all. Save one test for the timing:

```python
from app.main import App, check_email

from pythonnative.testing import render


def test_email_rules() -> None:
    assert check_email("ada@example.com") == ""
    assert check_email("ada@example")
    assert check_email("@example.com")


def test_complains_only_after_leaving_the_field() -> None:
    result = render(App())
    email = result.get_by_label("Email")
    result.change_text(email, "ada")
    assert result.query_by_text("Enter an email like ada@example.com") is None
    result.fire(email, "on_blur")
    assert result.get_by_text("Enter an email like ada@example.com")
```

## Use a validation library

A library such as [Pydantic](https://docs.pydantic.dev/) fits the same way. Validate while rendering, or in `submit`, and turn its
errors into one message per field. If it isn't pure Python, check that it has
[wheels for iOS and Android](../guides/pypi-packages.md) first.

## Next steps

- [See every `TextInput` option](../api/components/text-input.md), from limits on length to formatting as you type.
- [Keep a draft](../guides/state.md#keep-it-after-a-restart) if the app closes halfway through.
- [Send it for real](../guides/async.md) with a request that can time out.
- [Warn about unsaved changes](../guides/navigation.md#ask-before-discarding-changes) before the screen closes.
