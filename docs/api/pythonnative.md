# API reference

Everything PythonNative exports, with a line on each name. Import the package
once and reach it all from there:

```python
import pythonnative as pn
```

[Capabilities](#capabilities) such as the camera are separate modules that you
turn on in `pythonnative.toml`. The [internals](#internals) are documented for
contributors and tool authors, and can change in any release.

[](){ #pythonnative }

## Components

Browse the [component gallery](components.md) for pictures and examples.

```api
View Column Row ScrollView SafeAreaView KeyboardAvoidingView Spacer
Text TextInput Button Pressable Switch Checkbox Slider SegmentedControl Picker DatePicker
FlatList SectionList RefreshControl Swipeable
Icon Svg Image ImageBackground LinearGradient BlurView WebView
ActivityIndicator ProgressBar Modal BottomSheet Portal StatusBar
Fragment Suspense ErrorBoundary StrictMode
```

### Defining components

```api
component Component memo lazy Element Node set_error_fallback
```

### Props, events, and handles

```api
CommonProps ViewProps AccessibilityProps MotionProps PressState Ripple
AccessibilityAction AccessibilityState AccessibilityValue
LayoutEvent ScrollEvent SelectionEvent KeyPressEvent ContentSizeEvent ImageLoadEvent WebNavigationEvent
ViewHandle TextInputHandle ScrollViewHandle WebViewHandle BottomSheetHandle SwipeableHandle ScrollOffset
```

### List and image data

```api
ListData ListController Section ViewableItem ImageSource IconName Asset asset icons svg
```

## Hooks and state

```api
use_state use_reducer use_persisted_state use_store Store
use_effect use_layout_effect use_subscription use_back_handler
use_ref use_imperative_handle Ref
create_context use_context Context
use_memo use_callback use_transition use_deferred_value start_transition batch_updates
use_window_dimensions use_safe_area_insets use_keyboard_height use_color_scheme
Deps ColorScheme HookOrderError
```

## Async and network

```api
use_resource use_query use_mutation QueryResult MutationState MutationCall
Resource start_resource run_async run_blocking
fetch Response HTTPError WebSocket WebSocketClosed WebSocketError
```

## Navigation

```api
NavigationContainer StackNavigator TabNavigator DrawerNavigator Navigator
Screen Group ScreenOptions TabBarStyle
use_navigation use_route use_screen_options use_focus_effect use_is_focused
Navigation NavigationRef NavigationState Route
```

## Style and theme

```api
style Style StyleProp StyleSheet Color DynamicColor EdgeInsets ShadowOffset ABSOLUTE_FILL
Theme ThemeProvider use_theme use_styles Colors Typography Spacing Radii LIGHT_THEME DARK_THEME appearance
```

## Motion and gestures

```api
worklet use_shared_value use_animated_style use_derived_value use_animated_reaction use_frame_callback
with_timing with_spring with_decay with_delay with_sequence with_repeat
Easing Spring interpolate interpolate_color clamp snap_point run_on_python
SharedValue AnimatedStyle FrameInfo motion
gestures GestureSpec SwipeDirection
```

## Device and system

```api
Alert AppState Battery Clipboard Device Dimensions FileSystem Haptics Images Keyboard Linking
Localization NetInfo Permissions PixelRatio Platform SecureStore AsyncStorage Share AccessibilityInfo
use_app_state use_net_info use_locales use_reduce_motion use_screen_reader_enabled
AccessibilityEvent DeviceInfo DimensionsEvent ImageSize KeyboardEvent Locale WindowDimensions
```

## Errors

```api
set_error_handler
```

## Extending PythonNative

```api
define_component Props sdk
```

## Capabilities

Each is a module you import by name after adding it to `[plugins]` in
`pythonnative.toml`. The [Capabilities](../guides/capabilities/index.md) section
explains how.

| Module | What's in it |
| --- | --- |
| [`pythonnative.audio`](audio.md) | `Sound`, `Recorder` |
| [`pythonnative.background`](background.md) | `task`, `schedule` |
| [`pythonnative.biometrics`](biometrics.md) | `Biometrics` |
| [`pythonnative.camera`](camera.md) | `Camera`, `CameraView` |
| [`pythonnative.location`](location.md) | `Location`, `Position` |
| [`pythonnative.maps`](maps.md) | `MapView`, `Marker`, `Polyline`, `Region` |
| [`pythonnative.notifications`](notifications.md) | `Notifications` |
| [`pythonnative.pickers`](pickers.md) | `pick_images`, `pick_videos`, `pick_documents` |
| [`pythonnative.purchases`](purchases.md) | `Purchases` |
| [`pythonnative.push`](push.md) | `Push` |
| [`pythonnative.sensors`](sensors.md) | `Accelerometer`, `Barometer`, `Gyroscope`, `Magnetometer` |
| [`pythonnative.video`](video.md) | `Video`, `VideoHandle` |

## Tools

| Module or command | What it's for |
| --- | --- |
| [`pn`](cli.md) | Create, run, check, and build apps |
| [`pythonnative.testing`](testing.md) | Render components in tests and act on them |
| [`pythonnative.lint`](lint.md) | The checks behind `pn lint` |
| [`pythonnative.diagnostics`](diagnostics.md) | Development mode, warnings, and error reporting |

## Internals

| Module | What it does |
| --- | --- |
| [`pythonnative.reconciler`](reconciler.md) | Compares element trees, renders components, and schedules updates |
| [`pythonnative.native_views`](native_views.md) | Sends each commit to the renderer core |
| [`pythonnative.mutations`](mutations.md) | The operations in a commit |
| [`pythonnative.events`](events.md) | Routes native events to your callbacks |
| [`pythonnative.bridge`](bridge.md) | Carries messages between Python and native code |
| [`pythonnative.hosts`](hosts.md) | Runs an app inside a native screen |
| [`pythonnative.platform_metrics`](platform_metrics.md) | Publishes window size, insets, and keyboard height |
| [`pythonnative.hot_reload`](hot_reload.md) | Reloads changed modules for Fast Refresh |
| [`pythonnative.devserver`](devserver.md) | The server behind `pn start` |
| [`pythonnative.devtools`](devtools.md) | The app's side of DevTools |
| [`pythonnative.utils`](utils.md) | Platform checks |
