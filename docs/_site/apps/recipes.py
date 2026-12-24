from dataclasses import dataclass

import pythonnative as pn


@dataclass(frozen=True)
class Recipe:
    id: int
    name: str
    minutes: int
    steps: tuple[str, ...]


RECIPES = {
    recipe.id: recipe
    for recipe in (
        Recipe(
            1,
            "Shakshuka",
            30,
            ("Soften onions and peppers.", "Simmer the tomatoes.", "Poach the eggs in the sauce."),
        ),
        Recipe(
            2,
            "Miso soup",
            15,
            ("Warm the dashi.", "Whisk in the miso off the heat.", "Add tofu and scallions."),
        ),
        Recipe(
            3,
            "Focaccia",
            180,
            ("Mix and rest the dough.", "Dimple it with oil.", "Bake until golden."),
        ),
    )
}


@pn.component
def RecipeList() -> pn.Node:
    nav = pn.use_navigation()
    theme = pn.use_theme()
    return pn.FlatList(
        data=list(RECIPES.values()),
        key_extractor=lambda recipe, _: str(recipe.id),
        item_height=72,
        render_item=lambda recipe, _: pn.Pressable(
            pn.Column(
                pn.Text(
                    recipe.name,
                    style=pn.style(font_size=18, font_weight="600", color=theme.colors.text),
                ),
                pn.Text(
                    f"{recipe.minutes} minutes",
                    style=pn.style(font_size=14, color=theme.colors.text_secondary),
                ),
                style=pn.style(flex=1, gap=2),
            ),
            pn.Icon("chevron-right", color=theme.colors.text_secondary),
            on_press=lambda: nav.push(RecipeScreen(id=recipe.id)),
            style=pn.style(
                flex_direction="row", align_items="center", height=72, padding_horizontal=20
            ),
        ),
        style=pn.style(flex=1, background_color=theme.colors.background),
    )


@pn.component
def RecipeScreen(id: int) -> pn.Node:
    recipe = RECIPES[id]
    theme = pn.use_theme()
    pn.use_screen_options(title=recipe.name)
    return pn.ScrollView(
        *[
            pn.Row(
                pn.Text(
                    str(number),
                    style=pn.style(font_size=18, bold=True, color=theme.colors.primary, width=24),
                ),
                pn.Text(step, style=pn.style(font_size=17, color=theme.colors.text, flex=1)),
                key=str(number),
            )
            for number, step in enumerate(recipe.steps, start=1)
        ],
        style=pn.style(flex=1, background_color=theme.colors.background),
        content_container_style=pn.style(padding=20, gap=20),
    )


@pn.component
def SettingsScreen() -> pn.Node:
    theme = pn.use_theme()
    metric, set_metric = pn.use_state(True)
    return pn.Row(
        pn.Text("Metric units", style=pn.style(font_size=17, color=theme.colors.text, flex=1)),
        pn.Switch(value=metric, on_change=set_metric, accessibility_label="Metric units"),
        style=pn.style(padding=20, align_items="center", background_color=theme.colors.background),
    )


Recipes = pn.StackNavigator(
    pn.Screen(RecipeList, title="Recipes", header_large_title=True),
    pn.Screen(RecipeScreen, path="recipes/:id"),
)
Root = pn.TabNavigator(
    pn.Screen(Recipes, name="recipes", title="Recipes", tab_bar_icon="chef-hat"),
    pn.Screen(SettingsScreen, title="Settings", tab_bar_icon="settings"),
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
