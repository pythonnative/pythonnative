# TextInput

An editable text field: one line or many, with the platform's keyboard options.

```python live="component-text-input" height="210" alt="An email field and a password field with rounded borders"
import pythonnative as pn


@pn.component
def SignIn() -> pn.Node:
    theme = pn.use_theme()
    email, set_email = pn.use_state("")
    password, set_password = pn.use_state("")
    ready = "@" in email and len(password) >= 8
    return pn.Column(
        pn.TextInput(
            value=email,
            placeholder="Email",
            keyboard_type="email_address",
            auto_capitalize="none",
            on_change=set_email,
        ),
        pn.TextInput(
            value=password, placeholder="Password", secure=True, on_change=set_password
        ),
        pn.Text(
            "Ready to sign in" if ready else "Use at least 8 characters",
            style=pn.style(color=theme.colors.text_secondary),
        ),
        style=pn.style(padding=24, gap=14),
    )
```

- Pass `value` and `on_change` together, and store the new text in state. Without the store, the next render puts the old text back.
- `on_submit` receives the text when the user presses the return key.
- To focus a field or clear it from code, attach a `ref` and call the [`TextInputHandle`][pythonnative.TextInputHandle].

## Reference

::: pythonnative.components.TextInput
    options:
      heading_level: 3

::: pythonnative.components.KeyboardAppearance
    options:
      heading_level: 3

## See also

- [Forms](../../examples/forms.md): validation and focus across several fields
- [`KeyboardAvoidingView`](keyboard-avoiding-view.md): keep the field above the keyboard
