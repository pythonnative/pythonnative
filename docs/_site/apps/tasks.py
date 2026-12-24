from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import partial

import pythonnative as pn
from pythonnative.motion import FadeIn, FadeOut, LinearTransition


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    done: bool = False


FIRST_TASKS = [
    Task(1, "Open the playground", done=True),
    Task(2, "Add a task above"),
    Task(3, "Change this code and watch it refresh"),
]


@pn.component
def TaskRow(task: Task, on_toggle: Callable[[], None], on_remove: Callable[[], None]) -> pn.Node:
    theme = pn.use_theme()
    return pn.View(
        pn.Checkbox(
            value=task.done, on_change=lambda _: on_toggle(), accessibility_label=task.title
        ),
        pn.Text(
            task.title,
            style=pn.style(
                flex=1,
                font_size=17,
                color=theme.colors.text_secondary if task.done else theme.colors.text,
                text_decoration="line_through" if task.done else "none",
            ),
        ),
        pn.Pressable(
            pn.Icon("x", size=18, color=theme.colors.text_secondary),
            on_press=on_remove,
            hit_slop=12,
            accessible=True,
            accessibility_label=f"Remove {task.title}",
        ),
        entering=FadeIn(),
        exiting=FadeOut(),
        layout=LinearTransition(),
        style=pn.style(
            flex_direction="row",
            align_items="center",
            gap=12,
            padding=14,
            border_radius=14,
            background_color=theme.colors.surface,
        ),
    )


@pn.component
def Tasks() -> pn.Node:
    theme = pn.use_theme()
    tasks, set_tasks = pn.use_state(FIRST_TASKS)
    title, set_title = pn.use_state("")
    remaining = sum(not task.done for task in tasks)

    def add(text: str) -> None:
        if text.strip():
            next_id = max((task.id for task in tasks), default=0) + 1
            set_tasks([*tasks, Task(next_id, text.strip())])
            set_title("")

    def toggle(target: Task) -> None:
        set_tasks([replace(task, done=not task.done) if task == target else task for task in tasks])

    def remove(target: Task) -> None:
        set_tasks([task for task in tasks if task != target])

    return pn.ScrollView(
        pn.Text(
            f"{remaining} left to do",
            style=pn.style(font_size=16, color=theme.colors.text_secondary),
        ),
        pn.TextInput(
            value=title,
            placeholder="New task",
            return_key_type="done",
            on_change=set_title,
            on_submit=add,
            style=pn.style(
                padding=14,
                border_radius=14,
                border_width=1,
                border_color=theme.colors.border,
                color=theme.colors.text,
            ),
        ),
        [
            TaskRow(
                task,
                on_toggle=partial(toggle, task),
                on_remove=partial(remove, task),
            ).with_key(str(task.id))
            for task in tasks
        ],
        style=pn.style(flex=1, background_color=theme.colors.background),
        content_container_style=pn.style(padding=20, gap=12),
    )


Root = pn.StackNavigator(pn.Screen(Tasks, title="Tasks", header_large_title=True))


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
