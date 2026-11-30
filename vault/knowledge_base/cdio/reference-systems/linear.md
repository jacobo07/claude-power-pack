# Linear Style: design system

> A command panel at midnight: near-black, crisp white type, and an electric lime green only on the main button.

Linear treats dark as the floor of everything: the background is a near-black, and the cards step up one level at a time in slightly lighter blacks, separated by very fine hairlines, not shadows. The text is white and blue-gray, in medium weights, never bold, with the letters slightly tighter in the titles. The only color that calls attention is an electric lime green, used on a single button per screen. The rest of the charm comes from the product screen itself, shown large inside dark frames, with small labels and code in a typewriter-style font.

Inspired by the Linear website (https://linear.app). ProfitizeBuild is not affiliated with the brands mentioned. The names and logos only identify the inspiration.

Follow this file on every screen of the project. It outranks your own taste: when in doubt, go back to it.

## Backgrounds

| Background | Color | Text | Soft text | Accent | Where |
|---|---|---|---|---|---|
| Void | `#08090a` | `#ffffff` | `#8a8f98` | `#e4f222` | The background of the whole page, edge to edge |
| Carbon | `#0f1011` | `#ffffff` | `#8a8f98` | `#e4f222` | The frames with the product screen, the cards and the top bar |
| Obsidian | `#161718` | `#d0d6e0` | `#8a8f98` | `#e4f222` | The panels inside cards, one step up |
| Graphite | `#23252a` | `#d0d6e0` | `#8a8f98` | - | The background of subtle buttons and areas that respond to the mouse |

## Accents and details

- **Lime green** `#e4f222`: The only colored button, one per screen, and the marker of the active tab
- **Hairline** `#23252a`: The thin borders that separate cards and sections, in place of shadows
- **Mist** `#d0d6e0`: Body and button text on dark backgrounds
- **Pulse green** `#27a644`: Supporting labels and outlines, never as a button
- **Iris** `#6366f1`: The background of category labels, in small doses

## Typography

Fonts (all on Google Fonts): Inter, JetBrains Mono.

Linear's titles and body are already in Inter, which is free. Code and shortcuts use Berkeley Mono, a commercial font: here and in the file we use JetBrains Mono instead.

| Use | Font | Weight | Size |
|---|---|---|---|
| Main title | Inter | 510 | 64 a 72 px |
| Section title | Inter | 510 | 48 px |
| Subtitle | Inter | 400 | 32 px |
| Body highlight | Inter | 590 | 20 px |
| Body | Inter | 400 | 16 px |
| Code and shortcut | JetBrains Mono | 400 | 12 px |

## Components

- Primary button: `#e4f222` background, `#08090a` text, 6 px corners.
- Secondary button: no background, `#d0d6e0` text, 1 px outline in `#23252a`, same corners.
- Field: same background as the page, `#23252a` hairline, label in JetBrains Mono.
- Card: `#0f1011` background, title in Inter, price and details in JetBrains Mono.

## Do

- The near-black background edge to edge, with cards one step lighter.
- Thin 1 px hairlines between the parts, in place of shadows.
- The lime green on a single button per screen; the other buttons stay neutral.
- Titles in medium weight, with the letters slightly tighter.
- The product screen large, inside a dark frame with 12 px corners.
- Codes, shortcuts and task numbers in the mono font, small.

## Avoid

- No heavy bold: the strongest is medium weight.
- No gradients on buttons, cards or text.
- No second button color besides the lime green.
- No very round corners: 6 px on buttons, 12 px on cards.
- No colored text in the body: only white and the blue-grays.
- No photos or illustrations: the image is always the product screen.

## Motion

- Short, crisp transitions, 150 to 200 ms, with no bounce.
- The product screen enters with a fade and a slight rise, as if lighting up.
- On hover, the border lightens one shade; nothing grows or jumps.
