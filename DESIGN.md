# Geo-Zone design

Internal geographic editing tool for staff. Direction: a calm, precise field
workbench. A large map is the primary surface; a narrow sidebar contains the
registry and coordinates, while a small detail panel keeps naming and saving
near the map. Use dark blue-green ink, a light neutral surface, and a restrained
orange accent. Use clear labels, visible focus, and functional states; do not
use decorative graphics or animation. The browser map is the primary visual.

Typography: locally available humanist sans with monospace coordinates. Color
tokens in CSS use OKLCH. Base spacing 4px; primary radius 6px. On narrow
screens the sidebar flows above the map. The map drawing interactions require a
pointer; coordinates and all form controls remain keyboard-accessible.

## Initial audit

2026-11-26: checked the desktop rendering and map interaction on the LAN
prototype. The visible editor and save/reload work. Full keyboard-accessible
polygon editing, responsive review and measured contrast remain open work.

## Coordinate controls

2026-11-26: the coordinate field accepts a pasted latitude/longitude pair,
with a single warm orange map pin to make the selected point unambiguous.
The current-location action uses the same field and marker. Inline status and
errors remain close to the controls and do not replace polygon editing status.
The input and buttons have visible labels and focus states. Browser location
requires a secure context and user permission. The existing map-first layout,
palette and typography remain unchanged; map pin visibility and the compact
sidebar layout should be checked at desktop and narrow sizes.
