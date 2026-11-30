# Cursor Style: design system

> An atelier on cream paper: light titles, near-black ink, 4 px corners and an orange ember only on links.

Cursor feels like an editorial notebook, not a software dashboard. The background is a warm cream, the text is a near-black ink, and the titles speak softly: regular weight, never bold, with the letters tightening as they grow. A classic serif appears in the subtitles and long text, and a code font marks file names, commands and tags. Surfaces are flat like paper, separated by thin hairlines and soft, warm shadows; the corners are nearly square, 4 px, everywhere. An ember orange lights up only the links and highlighted words.

Inspired by the Cursor website (https://cursor.com). ProfitizeBuild is not affiliated with the brands mentioned. The names and logos only identify the inspiration.

Follow this file on every screen of the project. It outranks your own taste: when in doubt, go back to it.

## Backgrounds

| Background | Color | Text | Soft text | Accent | Where |
|---|---|---|---|---|---|
| Parchment | `#f7f7f4` | `#26251e` | `#7a7974` | `#f54e00` | The background of the whole page |
| Bone | `#f2f1ed` | `#26251e` | `#7a7974` | `#f54e00` | The cards and the product windows |
| Linen | `#e6e5e0` | `#26251e` | `#7a7974` | `#c08532` | The secondary button and the customer badges |

## Accents and details

- **Ember** `#f54e00`: Only on links and highlighted words; never as a background
- **Ink** `#26251e`: The text and the background of the main button, in place of pure black
- **Amber** `#c08532`: The action buttons inside the product screens
- **Forest** `#34785c`: The confirm buttons inside the product screens
- **Stone** `#cdcdc9`: The 1 px hairlines and dividers

## Typography

Fonts (all on Google Fonts): Inter, EB Garamond, JetBrains Mono.

Cursor uses CursorGothic and Berkeley Mono, which are commercial fonts. Here and in the file we use Inter at weight 400 for titles and text and JetBrains Mono for code; EB Garamond is the same one their site uses.

| Use | Font | Weight | Size |
|---|---|---|---|
| Title | Inter | 400 | 72 px |
| Section title | Inter | 400 | 36 px |
| Editorial subtitle | EB Garamond | 400 | 26 px |
| Body | Inter | 400 | 16 px |
| Code and tags | JetBrains Mono | 400 | 12 px |

## Components

- Primary button: `#26251e` background, `#f7f7f4` text, 4 px corners.
- Secondary button: no background, `#26251e` text, 1 px outline in `#cdcdc9`, same corners.
- Field: same background as the page, `#cdcdc9` hairline, label in JetBrains Mono.
- Card: `#f2f1ed` background, title in Inter, price and details in JetBrains Mono.

## Do

- 4 px corners on all buttons, cards and fields.
- Titles always in regular weight, with the letters tighter the larger the size.
- Cream background and cards one shade darker, separated by thin hairlines.
- The serif only in subtitles and long text, never in buttons.
- The code font for commands, file names and tags.
- The dark button next to a light button in the same group.

## Avoid

- No pure white or pure black: everything is cream and warm ink.
- No bold in titles.
- No pills: the corners stay at 4 px.
- No gradients, glow or bluish shadows.
- Never orange as a button or section background.

## Motion

- Short 150 ms color changes, with no flashy movement.
- The underline appears on a link only on hover.
