# Generated food photo library

AI images (ElevenLabs, gpt-image-2.5-sunburst, ~190 credits each, 1280x720). One file per food,
named by what is on the plate, reused by any post: a `gen_photo` slide's `photo: <name>` looks in
content/gen/<post id>/ first, then here. Generate a new one only when no file shows the food.

Prompt pattern: "Editorial food photograph ... warm light wood table, soft window light, shallow depth
of field, realistic home kitchen. Only these foods: ... No packaging, no logos, no text, no people,
no hands." Slides label every one "AI image". Never show store or farm branding.

`ingredients/` (Dec 14, 2026): one white ramekin per ingredient, top-down on cream linen, 400x400,
cropped from 4x2 grid generations. Used by bowls/inside slides with `photos: true` (see
docs/format-rotation.md). Prompt: "Overhead food photograph, perfectly top-down ... identical small
round white ceramic ramekins ... plain warm cream linen background, soft even daylight ... No labels,
no text, no spoons, no packaging, no people, no hands."

`grid/` (Dec 14, 2026): transparent PNG cutouts for `food_grid` slides, one food per file, three-quarter studio
view, glass bowls or white plates. Cut from 4x3 transparent "contact sheets" with `scripts/cut_grid.py`; prompt
and settings in docs/format-rotation.md "Food grid carousels".
