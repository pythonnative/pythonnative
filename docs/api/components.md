# Components

Every built-in component, each with an example you can run and edit. Import
them all from the package: `import pythonnative as pn`, then `pn.Text(...)`.

Children are positional and everything else is a keyword argument. Visual and
layout properties go in `style`, which takes a [`Style`][pythonnative.Style] or
a list of them. Most components also accept the
[shared props](shared-props.md) for accessibility, testing, and motion.

## Layout

```gallery
view scroll-view safe-area-view keyboard-avoiding-view spacer
```

## Text and input

```gallery
text text-input button pressable switch checkbox slider segmented-control picker date-picker
```

## Lists

```gallery
flat-list section-list refresh-control swipeable
```

## Pictures and drawing

```gallery
icon svg image image-background linear-gradient blur-view web-view
```

## Feedback and overlays

```gallery
activity-indicator progress-bar modal bottom-sheet portal status-bar
```

## Structure

```gallery
fragment suspense error-boundary strict-mode
```

## From capability packages

These come from an opt-in [capability](../guides/capabilities/index.md), so you
import them from their own module:
[`CameraView`][pythonnative.camera.CameraView],
[`MapView`][pythonnative.maps.MapView], and
[`Video`][pythonnative.video.Video].

## Next steps

- [Components](../concepts/components.md): write your own and combine them
- [Layout](../guides/layout.md) and [Styling](../guides/styling.md): arrange
  them and make them look right
- [Custom native components](../guides/custom-native-components.md): wrap a
  native view PythonNative doesn't have
