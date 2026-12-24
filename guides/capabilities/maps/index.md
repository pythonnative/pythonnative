# Maps

Show a native map with markers and lines: MapKit on iOS, and Google Maps on Android.

What's on the map is data. You pass [`Marker`][pythonnative.maps.Marker] and
[`Polyline`][pythonnative.maps.Polyline] values, usually built from your state, and the map keeps up
as they change:

```python
import pythonnative as pn
from pythonnative.maps import Coordinate, MapView, Marker, Polyline, Region

CITIES = {
    "Oslo": Coordinate(59.9139, 10.7522),
    "Bergen": Coordinate(60.3913, 5.3221),
}


@pn.component
def App() -> pn.Node:
    chosen, set_chosen = pn.use_state("Pick a city")
    return pn.Column(
        MapView(
            initial_region=Region(Coordinate(60.2, 8), latitude_delta=4, longitude_delta=8),
            markers=[Marker(name, point, title=name) for name, point in CITIES.items()],
            polylines=[Polyline("train", list(CITIES.values()), color="#DC2626", width=3)],
            on_marker_press=set_chosen,
            style=pn.style(flex=1),
        ),
        pn.Text(chosen, style=pn.style(margin=24, font_size=18)),
        style=pn.style(flex=1),
    )
```

A map has no size of its own, so give it `flex` or a `height`. `on_marker_press` receives the
marker's `id`, the first argument.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["maps"]
```

iOS needs nothing more. On Android, Google Maps needs an API key. Create one in the
[Google Cloud console](https://console.cloud.google.com/google/maps-apis/credentials) with the Maps
SDK for Android enabled, and set it when you build:

```bash
GOOGLE_MAPS_API_KEY=your-key pn run android
```

Or put it in the project, which wins if you do both:

```toml title="pythonnative.toml"
[plugins.maps]
android_api_key = "your-key"
```

Either way, anyone with your app can read the key, so restrict it to your package name and signing
certificate in the console. Without a key the app still builds and runs, and the map's place shows a
message that says what's missing.

## Move the map

Decide who's in charge of where the map looks:

| You want | Use |
| --- | --- |
| A starting place, and then the user roams | `initial_region` |
| Your state to decide, always | `region`. The map jumps when it changes |
| One animated move | `ref.current.animate_to(region)` |

```python
import pythonnative as pn
from pythonnative.maps import Coordinate, MapView, Region

HOME = Region(Coordinate(59.9139, 10.7522), latitude_delta=0.05, longitude_delta=0.05)


@pn.component
def HomeMap() -> pn.Node:
    map_ref = pn.use_ref()
    return pn.Column(
        MapView(ref=map_ref, initial_region=HOME, style=pn.style(flex=1)),
        pn.Button("Home", on_press=lambda: map_ref.current.animate_to(HOME)),
        style=pn.style(flex=1),
    )
```

A [`Region`][pythonnative.maps.Region] is a center and a height and width in degrees. A map fits it to
its own shape, so the region that `on_region_change` reports is close to what you asked for, not equal
to it. You can still keep that value in state and pass it back as `region` without starting a loop,
because a map ignores a region that's within a rounding error of where it already is.

## Respond to presses

```python
MapView(
    on_press=lambda point: add_stop(point),  # A Coordinate.
    on_marker_press=lambda id: open_stop(id),
    on_region_change=lambda region: load_stops_in(region),
)
```

`on_region_change` runs once the map stops moving, whoever moved it, which makes it the right moment to
load what's in view. Pressing a marker also shows its `title` and `description` in a callout.

## Show the user's location { #showing-the-users-location }

`shows_user_location=True` draws the familiar dot, but it doesn't ask for permission. That permission
belongs to the [`location`](location.md) capability, so add it:

```toml title="pythonnative.toml"
[plugins]
use = ["maps", "location"]

[permissions]
location_when_in_use = "Show where you are on the map."
```

Then ask before turning the dot on:

```python
import pythonnative as pn
from pythonnative.maps import MapView


@pn.component
def Nearby() -> pn.Node:
    allowed, set_allowed = pn.use_state(False)

    async def ask() -> None:
        status = await pn.Permissions.request("location_when_in_use")
        set_allowed(status == "granted")

    pn.use_effect(ask, [])
    return MapView(shows_user_location=allowed, style=pn.style(flex=1))
```

This example asks as soon as it appears, to stay short. In your app, ask when the user
[does something that needs it](../permissions.md).

## Where it works

| | |
| --- | --- |
| iOS | Everything, on devices and simulators |
| Android | Everything, given a valid key and Google Play services. A pin takes only the hue of `Marker.color`, so dark and pale versions of a color look the same |
| Browser preview | A labeled plate with your markers and lines in their relative places, and no tiles. Presses, `region`, and `animate_to` work. Panning and zooming don't |
| PythonNative Go | iOS only. Go has no Google Maps key, so on Android use your own build |

Two smaller differences matter if you track selection. Pressing a marker that's already selected calls
`on_marker_press` again on Android, but not on iOS. And `on_ready` means the first draw is done on iOS,
but on Android only that the map can be controlled, before any tiles load.

## Handle errors

`on_error` receives a message when the map can't work: on Android for a missing key, no Google Play
services, or `shows_user_location` without the permission, and on iOS when map data fails to load.
Android tries the location again the next time the app comes to the foreground.

!!! warning "A wrong Android key looks like an empty map"

    Google's SDK draws a blank map with its logo, and tells the app nothing, so `on_error` doesn't
    run. If your map is blank, look for `Authorization failure` in Logcat.

## Test it

A `MapView` renders in tests like any other view, so read its props and call its events:

```python
from app.main import App

from pythonnative.testing import render


def test_choosing_a_city() -> None:
    screen = render(App())
    city_map = screen.get_by_type("MapView")
    screen.fire(city_map, "on_marker_press", "Bergen")
    assert screen.get_by_text("Bergen")
```

## Next steps

- [Find out where the device is](location.md) in code, not only on the map.
- [Field Notes](../../examples/fieldnotes.md) frames a map around a journal's entries and opens one from
  its marker.
- [Configure a project](../configuration.md), including keys that come from the environment.
- [`pythonnative.maps`](../../api/maps.md) lists every prop.
