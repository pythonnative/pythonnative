from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import partial

import pythonnative as pn


@dataclass(frozen=True)
class Habit:
    name: str
    detail: str
    icon: pn.IconName
    tint: str
    done: bool = False


HABITS = [
    Habit("Morning walk", "20 minutes, before coffee", "footprints", "#E8743B", done=True),
    Habit("Drink water", "8 glasses", "droplet", "#0287C3", done=True),
    Habit("Read", "10 pages", "book-open", "#7A45C2"),
    Habit("Water the ferns", "Every other day", "leaf", "#2F9E58"),
    Habit("Lights out", "By 11 pm", "moon", "#5667D8"),
]
CANVAS = pn.DynamicColor(light="#F4F7F9", dark="#0B1218")
CARD = pn.DynamicColor(light="#FFFFFF", dark="#17222C")
TEXT = pn.DynamicColor(light="#12202C", dark="#F1F6FA")
MUTED = pn.DynamicColor(light="#5B6E7D", dark="#93A7B6")


@pn.component
def Progress(done: int, total: int) -> pn.Node:
    fill = pn.use_shared_value(0.0)
    pn.use_effect(
        lambda: setattr(fill, "value", pn.with_spring(done / total, damping=16)),
        [done, total],
    )
    bar = pn.use_animated_style(lambda: {"flex_grow": fill.value})
    return pn.LinearGradient(
        pn.Text(
            f"{done} of {total} done", style=pn.style(font_size=22, bold=True, color="#FFFFFF")
        ),
        pn.Text("Day 12 of your streak", style=pn.style(font_size=15, color="#E3F3FC")),
        pn.View(
            pn.View(style=[pn.style(height=8, border_radius=4, background_color="#F6CE53"), bar]),
            style=pn.style(
                flex_direction="row",
                height=8,
                border_radius=4,
                background_color="#44FFFFFF",
                margin_top=12,
            ),
        ),
        colors=["#0287C3", "#04587F"],
        style=pn.style(padding=20, border_radius=20, gap=4),
    )


@pn.component
def HabitRow(habit: Habit, on_toggle: Callable[[], None]) -> pn.Node:
    return pn.Pressable(
        pn.View(
            pn.Icon(habit.icon, color=habit.tint, size=22),
            style=pn.style(padding=10, border_radius=12, background_color=f"#22{habit.tint[1:]}"),
        ),
        pn.Column(
            pn.Text(habit.name, style=pn.style(font_size=17, font_weight="600", color=TEXT)),
            pn.Text(habit.detail, style=pn.style(font_size=14, color=MUTED)),
            style=pn.style(flex=1, gap=2),
        ),
        pn.Icon(
            "circle-check" if habit.done else "circle",
            color="#2F9E58" if habit.done else MUTED,
            size=26,
        ),
        on_press=on_toggle,
        style=pn.style(
            flex_direction="row",
            align_items="center",
            gap=14,
            padding=14,
            border_radius=16,
            background_color=CARD,
        ),
    )


@pn.component
def Today() -> pn.Node:
    habits, set_habits = pn.use_state(HABITS)

    def toggle(index: int) -> None:
        set_habits(
            lambda current: [
                replace(habit, done=not habit.done) if position == index else habit
                for position, habit in enumerate(current)
            ]
        )

    return pn.ScrollView(
        Progress(done=sum(habit.done for habit in habits), total=len(habits)),
        *[
            HabitRow(habit, on_toggle=partial(toggle, index)).with_key(habit.name)
            for index, habit in enumerate(habits)
        ],
        style=pn.style(flex=1, background_color=CANVAS),
        content_container_style=pn.style(padding=20, gap=12),
    )


Root = pn.StackNavigator(pn.Screen(Today, title="Today", header_large_title=True))


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
