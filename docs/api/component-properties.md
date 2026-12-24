# Style properties

Every key a component's `style` accepts. Pass a [`Style`][pythonnative.Style]
built with [`pn.style`][pythonnative.style.style], or a list of them, where later
entries win:

```python
import pythonnative as pn

card = pn.style(padding=16, border_radius=12, background_color="#FFFFFF")
selected = pn.style(border_width=2, border_color="#0287C3")

pn.View(pn.Text("Standard"), style=[card, selected])
```

A *length* is a number of points, or a percentage of the parent such as `"50%"`.
Points are the same physical size on every screen density. Colors are names or
hex strings; with alpha, the order is `#AARRGGBB`. See [`Color`][pythonnative.Color].

For pictures of what these do, read [Layout](../guides/layout.md) and
[Styling](../guides/styling.md).

## Size

| Property | Value | What it does |
| --- | --- | --- |
| `width`, `height` | Length | Sets a fixed size. Without one, the content or the parent decides. |
| `min_width`, `min_height` | Length | The smallest the view can get. |
| `max_width`, `max_height` | Length | The largest the view can get. |
| `aspect_ratio` | Number | Width divided by height. Set one side, and this decides the other. |

## Flexbox: the container

These affect how a view arranges its children.

| Property | Value | What it does |
| --- | --- | --- |
| `flex_direction` | `"column"` (default), `"row"`, `"column_reverse"`, `"row_reverse"` | The main axis: which way children flow. [`Row` and `Column`](components/view.md) set it for you. |
| `justify_content` | `"flex_start"` (default), `"center"`, `"flex_end"`, `"space_between"`, `"space_around"`, `"space_evenly"` | Places children along the main axis. |
| `align_items` | `"stretch"` (default), `"flex_start"`, `"center"`, `"flex_end"`, `"baseline"` | Places children across the main axis. |
| `flex_wrap` | `"nowrap"` (default), `"wrap"`, `"wrap_reverse"` | Lets children continue on another line. |
| `align_content` | `"flex_start"` (default), `"center"`, `"flex_end"`, `"stretch"`, `"space_between"`, `"space_around"`, `"space_evenly"` | Places the lines of a wrapped container. |
| `gap` | Number | Space between children. |
| `row_gap`, `column_gap` | Number | The same, for one direction. |
| `direction` | `"ltr"`, `"rtl"` | Text direction for this view and everything in it. It decides which side `start` and `end` are. |

`justify_content` and `align_items` also accept `"start"` and `"end"`, along with
`"leading"`, `"trailing"`, `"top"`, and `"bottom"`, as other names for
`"flex_start"` and `"flex_end"`.

## Flexbox: the child

These affect how a view behaves inside its parent.

| Property | Value | What it does |
| --- | --- | --- |
| `flex` | Number | A share of the free space. `flex=1` fills what's left, and siblings divide it in proportion. |
| `flex_grow` | Number | How much of the leftover space to take. |
| `flex_shrink` | Number | How much to give up when space runs out. |
| `flex_basis` | Length | The size along the main axis before growing or shrinking. |
| `align_self` | As `align_items`, or `"auto"` | Overrides the parent's `align_items` for this child. |

## Spacing

Padding is inside a view's border, and margin is outside it.

| Property | Value | What it does |
| --- | --- | --- |
| `padding` | Length or [`EdgeInsets`][pythonnative.EdgeInsets] | All four sides at once, or a dict such as `{"horizontal": 16, "top": 8}`. |
| `padding_horizontal`, `padding_vertical` | Length | Two opposite sides. |
| `padding_top`, `padding_right`, `padding_bottom`, `padding_left` | Length | One side. |
| `padding_start`, `padding_end` | Length | The side where text starts or ends, so it flips in right-to-left layouts. |
| `margin` | Length, `"auto"`, or `EdgeInsets` | As `padding`. `"auto"` absorbs the free space, which pushes the view away from that side. |
| `margin_horizontal`, `margin_vertical` | Length or `"auto"` | Two opposite sides. |
| `margin_top`, `margin_right`, `margin_bottom`, `margin_left` | Length or `"auto"` | One side. |
| `margin_start`, `margin_end` | Length or `"auto"` | The side where text starts or ends. |

## Position

| Property | Value | What it does |
| --- | --- | --- |
| `position` | `"relative"` (default), `"absolute"` | `"absolute"` takes the view out of the flow and places it against its parent's edges. |
| `top`, `right`, `bottom`, `left` | Length | The distance from each edge. |
| `start`, `end` | Length | `left` and `right` that flip in right-to-left layouts. |
| `inset` | Length | All four edges at once. |
| `inset_horizontal`, `inset_vertical` | Length | Two opposite edges. |
| `z_index` | Integer | Draws the view above siblings with a lower number. |

[`ABSOLUTE_FILL`][pythonnative.style.ABSOLUTE_FILL] is a ready-made style that
covers the parent.

## Visibility and touch

| Property | Value | What it does |
| --- | --- | --- |
| `display` | `"flex"` (default), `"none"` | `"none"` hides the view and gives its space back, but keeps its state. |
| `opacity` | 0 to 1 | Fades the view and its children together. |
| `overflow` | `"visible"`, `"hidden"`, `"scroll"` | `"hidden"` clips children to the view's bounds. On Android, a child that sticks out is also cut off unless its container [asks for it](../guides/layout.md#place-things-on-top-of-each-other). To scroll, use a [`ScrollView`](components/scroll-view.md). |
| `pointer_events` | `"auto"` (default), `"none"`, `"box_none"`, `"box_only"` | Who receives touches: everyone, no one, only the children, or only the view. |

## Color and borders

| Property | Value | What it does |
| --- | --- | --- |
| `background_color` | Color | Fills the view. |
| `border_width`, `border_color` | Number, color | Draws a border inside the view's bounds. |
| `border_top_width`, `border_right_width`, `border_bottom_width`, `border_left_width` | Number | Sets one side. |
| `border_top_color`, `border_right_color`, `border_bottom_color`, `border_left_color` | Color | Colors one side. |
| `border_style` | `"solid"` (default), `"dashed"`, `"dotted"` | The line's pattern. |
| `border_radius` | Number | Rounds every corner. |
| `border_top_left_radius`, `border_top_right_radius`, `border_bottom_left_radius`, `border_bottom_right_radius` | Number | Rounds one corner. |
| `tint_color` | Color | Recolors a template picture in an [`Image`](components/image.md). |
| `placeholder_color` | Color | The hint in a [`TextInput`](components/text-input.md), or the fill behind an image that's loading. |

## Shadow

iOS draws the `shadow_*` keys. Android draws `elevation`, and tints it with
`shadow_color` and `shadow_opacity`; if you leave `elevation` out, it uses
`shadow_radius` instead. Set both for full control of each platform.

| Property | Value | What it does |
| --- | --- | --- |
| `shadow_color` | Color | The shadow's color. |
| `shadow_opacity` | 0 to 1 | The shadow's strength. On iOS there's no shadow until you set it. |
| `shadow_radius` | Number | How far the shadow spreads. |
| `shadow_offset` | `(x, y)` or [`ShadowOffset`][pythonnative.ShadowOffset] | Moves the shadow. iOS only. |
| `elevation` | Number | How high the view floats, which sets the size of its shadow. Android only. |

## Transform

| Property | Value | What it does |
| --- | --- | --- |
| `transform` | A list of single-key dicts | Moves, turns, or scales the drawn view. Its place in the layout doesn't change. |

Operations run in order. They are `translate_x`, `translate_y`, `scale`,
`scale_x`, `scale_y`, `rotate`, `rotate_x`, `rotate_y`, `rotate_z`, `skew_x`,
`skew_y`, and `perspective`. Angles are in degrees:

```python
import pythonnative as pn

tilted = pn.style(transform=[{"translate_y": -8}, {"rotate": 12}, {"scale": 1.1}])
```

## Text

[`Text`](components/text.md) reads all of these. A nested span reads the ones that
make sense inside a line. [`Button`](components/button.md) and
[`TextInput`](components/text-input.md) read the color, the font, and its size,
weight, and slant; `TextInput` reads `text_align` too.

| Property | Value | What it does |
| --- | --- | --- |
| `color` | Color | The text's color. |
| `font_size` | Number | The size in points, before the reader's text-size setting. |
| `font_family` | String | A bundled font's family name. See [images, fonts, and icons](../guides/assets.md). |
| `font_weight` | `"100"` to `"900"`, `"normal"`, `"bold"` | The weight. |
| `bold`, `italic` | Boolean | Shorthands for the common cases. |
| `text_align` | `"left"`, `"center"`, `"right"`, `"justify"`, `"start"`, `"end"` | Which side lines line up on. |
| `line_height` | Number | The distance between lines, in points. |
| `letter_spacing` | Number | Extra space between letters. |
| `max_lines` | Integer | Cuts the text off after this many lines. |
| `text_decoration` | `"none"`, `"underline"`, `"line_through"` | Draws a line under or through the text. |
| `text_transform` | `"none"`, `"uppercase"`, `"lowercase"`, `"capitalize"` | Changes the case that's shown. |
| `text_shadow_color`, `text_shadow_offset`, `text_shadow_radius` | Color, `(x, y)`, number | Draws a shadow behind the letters. |

## See also

- [Style types](style.md): the exact types, and helpers such as
  [`StyleSheet`][pythonnative.StyleSheet]
- [Theme](theme.md): colors and sizes that follow light and dark mode
- [Animatable properties](../guides/motion.md): which of these a worklet can change
