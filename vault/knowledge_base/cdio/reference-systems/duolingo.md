# Duolingo Style: design system

> The storybook: white paper, round green titles and buttons that look like stickers stuck on the page.

Duolingo treats the page like a children's book: white background, chubby rounded titles and a saturated green that reads as "right answer" the moment it appears. The body text stays in a calm gray, so green and blue do all the emotional work: green on titles and progress, blue on links and supporting actions. Buttons and tags have very round corners and a thick 2 px outline, like stickers, with no shadows, no gradients and no glass. The footer is a green band that closes the page.

Inspired by the Duolingo website (https://www.duolingo.com). ProfitizeBuild is not affiliated with the brands mentioned. The names and logos only identify the inspiration.

Follow this file on every screen of the project. It outranks your own taste: when in doubt, go back to it.

## Backgrounds

| Background | Color | Text | Soft text | Accent | Where |
|---|---|---|---|---|---|
| White paper | `#ffffff` | `#4b4b4b` | `#777777` | `#58cc02` | The background of every section, with an illustration beside the text |
| Eager green | `#58cc02` | `#ffffff` | `#d7ffb8` | `#a5ed6e` | The footer band and the main button |
| Story green | `#d7ffb8` | `#4b4b4b` | `#777777` | `#58cc02` | A soft highlight behind a callout or an achievement |
| Night ink | `#000437` | `#ffffff` | `#afafaf` | `#1cb0f6` | A dark band of emphasis, used once on the page |

## Accents and details

- **Eager green** `#58cc02`: The large titles, the main button and the footer band: it means "go" and "progress"
- **Spark blue** `#1cb0f6`: Links and the text of outline buttons, green's curious companion
- **New leaf** `#a5ed6e`: The footer links, on top of the green band
- **Pencil gray** `#777777`: Body text, which steps back so the colors can speak
- **Outline** `#afafaf`: The 2 px outline of buttons and tags

## Typography

Fonts (all on Google Fonts): Nunito.

Duolingo uses Feather for titles and Duolingo Sans for everything else, which are theirs and cannot be distributed. Here and in the file we use Nunito for both: the rounded 800 for titles, 500 and 700 for text.

| Use | Font | Weight | Size |
|---|---|---|---|
| Section title | Nunito | 800 | 48 a 64 px |
| Opening title | Nunito | 700 | 32 px |
| Subtitle | Nunito | 700 | 19 px |
| Body | Nunito | 500 | 17 px |
| Label | Nunito | 700 | 15 px |

## Components

- Primary button: `#58cc02` background, `#ffffff` text, 12 px corners.
- Secondary button: no background, `#1cb0f6` text, 1 px outline in `#afafaf`, same corners.
- Field: same background as the page, `#afafaf` hairline, label in Nunito.
- Card: `#ffffff` background, title in Nunito, price and details in Nunito.

## Do

- Large green titles, round and chubby, with the letters slightly tighter.
- Body text in medium gray, so green and blue stand out.
- Buttons and tags with 12 px corners and a thick 2 px outline, like stickers.
- Blue only on links and outline buttons; green on the main button.
- White sections with a colorful illustration beside the text, with no box around it.
- Spaced-out all caps only on labels and buttons.

## Avoid

- No shadows, gradients or glass effects: everything is flat color.
- No colored text in the middle of paragraphs.
- No square corners, not even on small tags.
- The round title font never at a small size.
- The illustration colors (pink, purple, yellow) never on buttons and menus.

## Motion

- Buttons sink a little on click, like a pressed sticker.
- Achievements enter with a quick, cheerful spring hop.
- Illustrations sway gently, without distracting from the text.
