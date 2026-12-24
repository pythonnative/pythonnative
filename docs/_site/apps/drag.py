import pythonnative as pn
from pythonnative import gestures

SNAP = pn.Spring(damping=14, stiffness=160)


@pn.component
def Card() -> pn.Node:
    x = pn.use_shared_value(0.0)
    y = pn.use_shared_value(0.0)
    scale = pn.use_shared_value(1.0)
    drops, set_drops = pn.use_state(0)

    @pn.worklet
    def lift(event: gestures.GestureEvent) -> None:
        scale.value = pn.with_spring(1.08)

    @pn.worklet
    def follow(event: gestures.GestureEvent) -> None:
        x.value = event.translation_x
        y.value = event.translation_y

    @pn.worklet
    def release(event: gestures.GestureEvent) -> None:
        x.value = pn.with_spring(0, velocity=event.velocity_x)
        y.value = pn.with_spring(0, velocity=event.velocity_y)
        scale.value = pn.with_spring(1)
        pn.run_on_python(count_drop)

    def count_drop() -> None:
        set_drops(lambda count: count + 1)

    moved = pn.use_animated_style(
        lambda: {
            "transform": [
                {"translate_x": x.value},
                {"translate_y": y.value},
                {"rotate": x.value / 12},
                {"scale": scale.value},
            ]
        }
    )

    card = pn.View(
        pn.Icon("hand", size=36, color="#12202C"),
        pn.Text("Drag me", style=pn.style(font_size=20, bold=True, color="#12202C")),
        style=[
            pn.style(
                width=180,
                height=180,
                border_radius=32,
                background_color="#F6CE53",
                align_items="center",
                justify_content="center",
                gap=12,
            ),
            moved,
        ],
    )
    return pn.Column(
        # The gesture is on a view that stays put, so the card tracks the finger exactly.
        pn.View(card, gestures=[gestures.Pan(on_begin=lift, on_change=follow, on_end=release)]),
        pn.Text(f"Dropped {drops} times", style=pn.style(font_size=16, color="#7C8C99")),
        style=pn.style(flex=1, justify_content="center", align_items="center", gap=48),
    )


Root = pn.StackNavigator(pn.Screen(Card, title="Drag"))


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
