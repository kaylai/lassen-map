Access the map here: https://kaylai.github.io/lassen-map/

Get Google Maps driving directions here: https://maps.app.goo.gl/qcdd3PX5rTDaDzPz9

## Offline use (phone or laptop)

The map is a PWA with a bundled USGS Topo tile pack. While on Wi-Fi, open the map in your phone's browser, tap **⬇ Save offline** (bottom-right of the map), and wait for it to reach "Offline ✓" (~85 MB: basemap tiles, stop photos, and the field guide PDF). Then add the page to your home screen (Share → Add to Home Screen on iOS, or the install prompt on Android) — this keeps the browser from evicting the cached data. The map, popups, photos, and driving routes all work with no signal; basemap coverage is region-wide through z13 with full-detail zoom near the stops and driving routes.

To rebuild the tile pack after changing stops, routes, or photos, run `python3 tools/make_offline_pack.py` from the repo root and commit the result.
