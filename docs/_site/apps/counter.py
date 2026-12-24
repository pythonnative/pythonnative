import pythonnative as pn


@pn.component
def App() -> pn.Node:
    count, set_count = pn.use_state(0)
    return pn.Column(
        pn.Text(f"Count: {count}", style=pn.style(font_size=32, bold=True)),
        pn.Row(
            pn.Button("Subtract", on_press=lambda: set_count(count - 1)),
            pn.Button("Add", on_press=lambda: set_count(count + 1)),
            style=pn.style(gap=12),
        ),
        style=pn.style(flex=1, gap=16, justify_content="center", align_items="center"),
    )
