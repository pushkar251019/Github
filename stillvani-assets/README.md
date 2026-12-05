# Stillvani – new artwork (Dec 2026)

## 1. Daily Reflections tiles
Upload the files in `reflections/` to the site root, then in `index.html` replace each tile's
`<div class="bg" style="background:linear-gradient(...)">` with:

```html
<div class="bg" style="background:linear-gradient(180deg,transparent 50%,rgba(0,0,0,.7)),url(/reflection-1-breathe-600.webp) center/cover"></div>
```

| Tile caption | File |
|---|---|
| Breathe in stillness, breathe out the day. | reflection-1-breathe-600.webp |
| The depth you seek is already within you. | reflection-2-depth-600.webp |
| Sound first. Words later. | reflection-3-sound-600.webp |
| One quiet minute changes the hour. | reflection-4-quiet-minute-600.webp |

Full-size (1200x1680) `.webp` and `.jpg` files are included for Instagram/Stories use.

## 2. Featured listening thumbnail
Replace `featured-om-namah-shivaya.webp` with `featured/featured-om-namah-shivaya-clean.webp`
(1600x900; an 800px version is included). The text sits on the right, so the play button
no longer covers it.

## Notes
- The reflection art is rendered by `art.py` (Python + NumPy, free, no AI service).
- The thumbnail reuses the existing Shiva artwork from the site, recomposed by `thumb.py`
  with Cormorant Garamond and Tiro Devanagari Sanskrit (both open-license fonts).
- `previews/` shows how both look on the live page.

## 3. Pinterest / link-preview pins (1000x1500, 2:3)
`pins/` – replaces the plain brown cards:
- pin-30-day-calm-reset → /30-day-calm-reset-journal.pdf
- pin-7-days-calm-breathing → /7-days-of-calm.pdf
- pin-om-chanting-sleep → /om-chanting-for-sleep/
- pin-gayatri-mantra → /gayatri-mantra-meaning-benefits/
Made by `pins.py` (background art from `art_pin.py`).
