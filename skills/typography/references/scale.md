# Starting scales

From Waive, with Geist. Keep the shape; tune values when the font's x-height differs. Font size / line height / tracking.

## Web

| Step | Size | Line | Tracking | Use |
| --- | --- | --- | --- | --- |
| 1 | 14 px | 1.45 | 0 | captions, legal |
| 2 | 16 px | 1.5 | 0 | body, buttons, fields |
| 3 | 18 px | 1.55 | 0 | lead text |
| 4 | 20–22 px | 1.35 | -0.015em | small headings |
| 5 | 26–32 px | 1.15 | -0.03em | section headings |
| 6 | 38–64 px | 1.04 | -0.04em | page titles, prices |
| 7 | 40–112 px | 1 | -0.045em | hero |
| 8 | 88–168 px | 0.82 | -0.07em | one display moment |

Ranges are `clamp()` between a phone and a desktop. Most sites need steps 1 to 6 only. Fields stay at 16 px or more, or iPhone Safari zooms in on focus.

## App

| Role | Size | Weight | Line | Tracking |
| --- | --- | --- | --- | --- |
| display | 44 | bold | 1.04 | -0.04em |
| title | 32 | bold | 1.08 | -0.035em |
| headline | 22 | bold | 1.18 | -0.021em |
| body, control, button | 17 | regular, medium, semibold | 1.35, 1.3, 1.2 | 0 |
| note, label | 15 | regular, medium | 1.35, 1.3 | 0 |
| caption | 13 | regular | 1.35 | +0.01em |

Add a big mono role only for a number that is the point of the screen (Waive: 104 and 178).
