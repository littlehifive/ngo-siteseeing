# Reading a design profile

NGO Siteseeing measured each profile from a desktop browser 1440px wide. The browser reported the styles; the coded labels (what the hero shows, what each section holds) come from two AI models that read the page, and were cross-checked.

## Theme and Colours

- **Theme**: light or dark, judged from the colour that covers most of the page.
- **background**: the main page colour.
- **surface**: the most common tinted band colour. Use it for alternating sections, cards and form fields.
- **text**: body text colour.
- **headings**: section heading colour. If it equals the text colour, the site relies on size and weight, not colour, for hierarchy.
- **accent**: the fill of the main button, or the strongest link colour if buttons are not filled. Use it sparingly: buttons, links, one highlight per section.
- **accent with ... text**: the label colour on accent buttons.

A missing role means the page had none worth recording. Do not invent one: build hierarchy from the roles that exist.

## Type

- Font names are what the page asked the browser for. Many are commercial fonts. Pick a free font of the same style when a name is not on Google Fonts:

| Style in profile | Look for | Free choices |
|---|---|---|
| sans serif, geometric (Futura, Avenir, Gotham, Proxima Nova, Montserrat, Poppins) | round letters, even strokes | Montserrat, Poppins, Figtree, Jost |
| sans serif, humanist (Frutiger, Myriad, Lato, Open Sans, Source Sans) | open, slightly calligraphic | Lato, Source Sans 3, Open Sans, Nunito Sans |
| sans serif, grotesque (Helvetica, Arial, Roboto, Neue Haas, Inter) | tight, neutral | Roboto, Inter, Hanken Grotesk, Public Sans |
| serif (Georgia, Times, Garamond, Tiempos, Freight, Caslon) | bracketed serifs | Source Serif 4, Lora, Libre Baskerville, EB Garamond |
| display face (Bebas, Oswald, Druk, DIN Condensed, Anton) | condensed, tall | Oswald, Bebas Neue, Anton, Barlow Condensed |
| monospace | fixed width | IBM Plex Mono, JetBrains Mono |

- **Sizes** are desktop CSS pixels: hero headline, the middle section-heading size, and the most common body size.
- **Headings weight**, case (uppercase or as written) and letter spacing (tight, normal, wide) describe the hero headline.

## Buttons

Filled or outlined; square corners, rounded corners with a radius in px, or pill shaped; uppercase labels if noted; font weight. Use the same shape for every button and form field on the page.

## Header

The number of menu links, and whether the header stays at the top while scrolling. Keep the menu to that many links or fewer. Use the user's own page names: About, Our work, Get involved, News, Contact are safe defaults.

## Hero

- **Layout**: "text over full-width image", "text over full-width video", "split, image right", "split, image left", "text on colour band" or "text only".
- **Text alignment**: left-aligned, centred or right-aligned.
- **Height**: about how tall the hero band is at desktop width.
- **The visual shows**: who or what the main image shows (people served, workers, supporters, a place, objects, a graphic). Label the image placeholder with this.
- **Leads with**: what the first screen talks about first: the problem, the solution, an ask, the organisation's identity or news. Write the user's headline in that frame.
- **Main call to action**: the type of action on the first screen (donate, learn more, take action, join, subscribe, partner, get help, buy). Use the user's own main action if it differs.
- **Headline of about N words**: aim for a headline of similar length.

## Sections

Each numbered line is a full-width band, top to bottom:

- **Role**: header, hero or footer, when the band is one of those.
- **Kind**: plain background, tinted band (surface colour), dark band, colour band, full-width image or gradient band, with its colour in brackets.
- **About N px**: the band's height at desktop width. Use the ratios between bands, not the exact numbers.
- **After the colon**: what the coders found in that band, such as "people reached figure, partner logos". Build each with `sections.md`.

## Length

About how many screens tall the page was and how many words it carried per screen. A short, sparse page (3 screens, 60 words per screen) wants big type and few elements. A long, dense page (10 screens, 200 words per screen) wants more sections and smaller type.
