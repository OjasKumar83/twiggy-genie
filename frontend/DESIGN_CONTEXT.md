# Design context

Portable design brief: vocabulary from saved Instagram reels, plus design decisions tested while building a site. Drop it into a new project and read it before planning or styling. It holds no project content, client names or personal details.

**How to use it**
1. Start with sections 1 and 2: the rules and the taste.
2. Pick ONE showpiece from section 3 and a few quiet details from section 7. Do not use everything.
3. Name effects by their exact term when prompting. Several of these reels make the same point: AI builds these only when you name them.
4. Run section 10 before publishing.

**Source key**
- Plain text: from a reel's caption, on-screen list or video frames.
- `*`: the reel gave only the name (or part of the idea); the explanation is Claude's.
- Audio was never heard, so spoken details may be missing.

---

## 1. Core rules

1. **Spend motion on one moment and leave the rest still.** From a comment on one of the reels: the tell is not the effect, it is that every section has one. Slop reads as uniform motion, not bad motion.
2. **Must not look AI-generated.** The AI hero to avoid: big headline, one line of text, two buttons, a row of logos.
3. **Build from one person's or product's own symbols,** and repeat them everywhere. Borrow principles from reference sites, never their look.
4. **Hand-made beats polished.** Rough, drawn, imperfect marks are the hardest thing to mistake for AI.
5. **The transition between sections separates a good site from a great one.**
6. **Feel: playing a game AND exploring a place.** Visitors should discover things.
7. **Easter eggs are a must,** hinted faintly and never shouting.
8. **The important thing stays one click away,** however playful the site gets.

## 2. Taste

- **Colours liked:** cloud, light and sky blue, peach, white. Moon and night-to-sunrise moods. Golden light and red-gold as accents.
- **Avoid:** red as a dominant colour.
- **Art direction liked:** Elden Ring (awe, scale, quiet, storytelling), Cyberpunk 2077, anime character arcs, bold album-cover typography, streetwear. Evoke these with original art only.
- **Drawing style:** rough pen doodles: stars, scribbled-in circles, fire, crescent moons.
- **Humour:** relatable, honest, puns so bad they are funny.

### Palette and type that worked
| Token | Value | Use |
|---|---|---|
| night | `#0b1020` | background |
| navy | `#14204a` | second dark |
| cloud | `#f4f7fb` | main text |
| cream | `#fff4d6` | drawn ink, warm light |
| sky | `#9fd3f5` | accent |
| peach | `#ffb89a` | sunrise accent |

- **Display:** Archivo Variable, heavy and wide, like album-cover lettering.
- **Small notes and numbers:** Courier Prime, a typewriter feel.
- **Accents:** real handwriting, as images.

These belong to the portfolio. For a new project, reuse the logic (one dark, one light, two accents; one heavy face, one mono) and change the values unless you want them to look related.

---

## 3. Showpiece effects (pick one)

### Cursor-driven
| Term | What it does |
|---|---|
| **Liquid cursor reveal** | The cursor stirs the image like liquid and shows another image underneath |
| **Spotlight reveal** | The cursor is a flashlight showing a hidden version of the page |
| **Object click momentum** | A pile of 3D objects; the cursor knocks them around |
| **Particle disintegration** | An object made of particles (150,000 in the demo) that breaks up as the cursor passes through |
| **Particle portrait** | A photo becomes thousands of 3D points that follow the cursor |
| **Magnetic type** | Letters push away from the cursor, then spring back |
| **Venom button** | Black goo stretches out of a button to grab the cursor as it moves |
| **Image accordion** | A row of thin image strips; the hovered one stretches open |
| **3D parallax** | One flat photo is split into layers that move with depth |

### Scroll-driven
| Term | What it does |
|---|---|
| **3D page flythrough** | The whole page lies in 3D space and you fly along it (demo used Chrome's HTML-in-canvas API) |
| **Hyperspace tunnel** | Scrolling flies you down a tunnel whose walls stretch to warp speed |
| **Infinite zoom** | You scroll into the page; each section hides the next one inside it |
| **Exploded view** | The product breaks into labelled layers, then snaps back |
| **Genie scroll** | Cards pinch like the macOS genie effect while scrolling, and settle when you stop |
| **Liquid distortion** | Sections ripple and melt into each other, then snap back to sharp |
| **Dither explosion** | An image made of tiny dots bursts into streaks of light |
| **Clip-path reveal** | A small shape or line grows until it fills the screen |
| **Agentic build** | Fake agent cursors build the page in front of you as you scroll |

### Display and type
| Term | What it does |
|---|---|
| **3D product flip** | The product spins and swaps its label mid-turn |
| **Cylinder carousel** | A carousel wrapped around a giant tilted 3D cylinder |
| **Spiral gallery** | Images spiral around the headline instead of sitting in a grid |
| **ASCII animation** | A moving picture drawn in text characters |
| **Gravity headline** | Letters fall, bounce, and can be flicked around |
| **Split-flap headline** | The key word flips like an airport departure board |

**Apple-style scroll recipe (from a caption):** make a start frame and an end frame of the product, generate the video between them, split it into about 240 stills at 30 fps, and play one still per scroll step.

## 4. Hero sections

| Term | What it does | Example named |
|---|---|---|
| **Before/after hero** | Drag a divider to wipe into a completely different hero | |
| **Expanding hero reveal** | Short logo animation, then a small frame grows into the hero | CoMinVi |
| **Shrinking hero** | The whole hero shrinks as you start scrolling | Lassie |
| **Minimal hero reveal** | Quick logo animation, a small swipe, the hero fades in | ICOMAT |
| **Bold typography reveal** | The logo fills up, the loading screen slides up, massive type appears | Better Off Studio |
| **Abstract video hero** | Simple layout with video playing inside an abstract shape | Orchid |
| **Animated logo reveal** | Letters slide into place, then the logo moves up to reveal the site | Telha Clarke |
| **Circular hero reveal** | A quick circular reveal, subtle text animation, a beautiful font | United Carriers |

## 5. Section transitions

| Term | What it does |
|---|---|
| **Animated edges** | The border itself moves: bubbles, pixels, or a diagonal entry |
| **Fullscreen takeover** | An image or video scales up until it fills the screen and leads into the next section |
| **Seamless blend** | No hard cut: clouds cover the screen, or a small fade to white |
| **Typography zoom** | Text grows until one letter becomes the next section's background |
| **Expanding panel** | The next section's background starts tiny and scales in |
| **Push-back** | The old section darkens and shrinks slightly while the next one comes in below |
| **Shared elements** | Cards or images travel into the next section, or a mockup zooms until its screen is the page |

## 6. Footers

| Term | What it does |
|---|---|
| **Reveal footer** | The page slides off and the footer is already underneath |
| **Peeking footer** | A character peeks over the edge |
| **Lift-off footer** | The page lifts like a lid |
| **Spinning record** | A record spins in from the middle |
| **Curtain footer** | The page draws away like a curtain and shows the name* |
| **Slide-over footer** | The footer slides over the page*; in the demo a chrome heart then drops in |

---

## 7. Micro-interactions

### Buttons and controls
- **Magnetic button:** leans toward the cursor; its label leans further
- **Tactile button:** presses down slightly when clicked*
- **Button to progress:** the button becomes the progress bar, then turns back
- **Hold to confirm:** let go early and it drains back; safer deletes
- **Toggle squash:** the knob stretches as it slides, then lands round
- **Tab pill glide:** the front edge moves first, the back catches up
- **Underline sweep:** the nav underline slides between tabs instead of blinking
- **Learn more hover:** the arrow opens up
- **Like button / liquid heart:** fills like a glass, sloshes, settles
- **Checkbox check:** the check draws itself
- **Gooey plus reveal:** a plus button splits into options with a liquid stretch

### Text and numbers
- **Text decode:** letters scramble, then resolve into the headline
- **Text state swap:** one label becomes another through a soft blur
- **Text reveal:** text arrives in pieces instead of all at once*
- **Shimmer text:** a soft-edged sweep of light, good for "Searching…"
- **Number pop-in:** digits pop into place*
- **Number odometer:** each digit rolls into place, never just swaps

### Cards, lists and media
- **3D tilt:** the card tilts, with a glare under the cursor
- **Spotlight border:** light traces the card edge, following the cursor
- **Card stack hover:** the stack fans out with a spring overshoot
- **Avatar fan-out / group hover:** stacked faces spread; neighbours lift too
- **Carousel depth:** side cards shrink and blur, the centre stays sharp
- **Filter reflow:** cards glide to their new spots instead of snapping
- **Drag lift:** the card lifts, its shadow grows, the list parts around it
- **Velocity tilt:** a dragged item swings with how fast you move it
- **Delete collapse:** the row folds away and the list closes the gap
- **Swipe actions:** the row slides and the actions stretch in behind it
- **Accordion glide:** a section expands and everything below slides, no jump
- **Scroll reveal stagger:** items fade up one after another as they enter

### Menus, inputs and navigation
- **Origin-aware menu / popover:** grows from the button you clicked, not from nowhere
- **Dropdown menu morph:** the button itself turns into the menu
- **Bottom sheet spring:** overshoots slightly, then settles as if physical
- **Sticky header shrink:** compacts smoothly on scroll
- **Search expand:** the icon unrolls into the field and slides aside
- **Floating label:** shrinks and floats up as you type
- **Input clear with dissolve:** cleared text dissolves, with a shadow under each word
- **OTP auto-advance:** each digit fills and focus hops to the next box

### Status and feedback
- **Skeleton handoff:** the shimmer itself reveals the content through a blurred cross-fade, no hard swap
- **Organic shimmer:** a soft moving colour wash with a glowing edge
- **Success check / checkmark draw:** the circle closes, the tick draws itself, out of a heavy blur
- **Error state shake:** the last shake is smaller
- **Confetti burst:** some pieces land on the button
- **Toast open/close:** leaves faster than it arrives
- **Toast stack:** notifications compress into a pile, then expand
- **Badge pop:** the count springs in with a little overshoot
- **Icon swap:** the outgoing icon blurs as it fades
- **Dark-mode wipe:** the new theme spreads from the toggle like ink

## 8. Cursor effects (all 36)

- **Trails:** dot trail, line trail, ghost copies, comet tail, follow chain, word trail, sparkles, confetti, ink brush, pixel trail
- **Followers:** lag ring, dot and ring, elastic blob, gooey follow, orbit dots, heading arrow, rubber band
- **Lenses:** crosshair, spotlight, invert circle, magnifier
- **On targets:** hover grow, magnetic, snap to button, view label, tooltip, text ring, tilt card, text select
- **On click or drag:** click ripple, click burst, hold to fill, drag select
- **Reacting backgrounds:** repel dots, grid bulge, compass field

Phones have no cursor: plan a touch or tilt version, or nothing.

---

## 9. Motion principles

**Timing**
- Dropdowns take about 250 ms
- Exits are shorter than entrances
- Popovers start at scale 0.95, not 0
- Strong ease-out for things arriving*; ease-in-out for things moving from A to B
- Stagger list rows

**Character**
- Squash and stretch; anticipation; follow-through; move in arcs
- No bounce on everyday UI; save it for playful moments*
- Rubber-band past the edge
- Pulse to confirm
- Reveal with masks
- Expand the same element instead of opening a new one
- Crossfade icons with blur
- Stage the focus: one thing asks for attention at a time*

**Curves used in the build**
- Smooth and decisive: `cubic-bezier(.65, .05, 0, 1)`, 0.35-0.5 s (from the reference site)
- Playful overshoot: `cubic-bezier(.2, 1.5, .4, 1)` up to `(.2, 1.8, .4, 1)`, 0.35-0.7 s
- Smooth scrolling: Lenis, `lerp: 0.1`

## 10. Polish checklist (before publishing)

**Type**
- [ ] Balanced headlines (`text-wrap: balance`*)
- [ ] Tabular numbers in columns and counters (`font-variant-numeric: tabular-nums`*)
- [ ] Slashed zeros in code
- [ ] Quote marks hang outside the text edge
- [ ] No thin small text

**Colour and depth**
- [ ] All shades share one hue
- [ ] Palettes built in OKLCH, not HSL, so equal lightness looks equal
- [ ] Gradients eased, and mixed `in oklch` so the middle does not go grey
- [ ] Borders use alpha, such as `rgb(0 0 0 / 0.12)`, not solid hex
- [ ] Shadows layered, and tinted when they sit on colour
- [ ] Dark mode shows depth with lighter surfaces, not shadows

**Shape and layout**
- [ ] Concentric radius: inner radius = outer radius minus padding
- [ ] Optical centring, e.g. nudge the play icon
- [ ] Fewer alignment lines
- [ ] Button text stays on one line
- [ ] Icon stroke matches the weight of the text beside it
- [ ] Highlights stick out slightly past the text*
- [ ] Scroll edges fade: `mask: linear-gradient(90deg, transparent, black 15% 85%, transparent)`
- [ ] Overlapping items fade as one group
- [ ] White product backgrounds removed with `mix-blend-mode: multiply`

**Behaviour**
- [ ] 24 fps or more (aim for 60*)
- [ ] Nothing scrolls sideways by accident
- [ ] Full screens use `svh` or `dvh`, never `100vh` (it breaks in Safari)
- [ ] Focus ring kept
- [ ] Meta tags and a preview image
- [ ] Urgency said in words, not only colour*
- [ ] The project's own design system used throughout
- [ ] `prefers-reduced-motion` respected (our addition)

## 11. UX rules

- Main button always in the same spot
- Labels above inputs
- Errors explain the fix
- Preserve scroll position
- Show progress
- Make selected states obvious
- Keep destructive actions separate
- Empty states teach
- Explain why a button is disabled
- **Fitts's law:** big, close targets are faster to hit*
- **Hick's law:** more choices mean slower decisions*
- **Doherty threshold:** respond within about 400 ms*

## 12. Libraries and tools

- **Named in captions:** p5.js, Three.js, GSAP, Magic UI, Motion
- **From the "10 UI libraries to kill AI slop" reel** (blurry frames, so check spellings): Motion UI, HorizonX, Libraries.dev, Bencho, Tremor (charts), beUI, Transitions.dev. Numbers 8-10 were not captured.
- **Demo sites and people credited:** motionsites.ai, getlayers.ai, Basit A. Khan (spiral gallery), Jakub Antalik (transitions), jhey.dev, lusion (@lusionltd), igloo.inc, @offbrand.studio, @synchronized.studio, @manaye
- **What the portfolio used:** Vite, TypeScript, GSAP, Lenis, Matter.js (knockable objects)

---

## 13. Decisions learned while building

**Scroll**
- Plain downward scrolling felt flat. Letting scroll drive a camera (dive in, travel sideways, fall back out) fixed it.
- Never leave dead scroll and then a jump. Move every scene along one curve that slows near each stop but never fully stops.
- Scenes you play with need a rest of about 1.2 screens. 0.5 felt rushed; 1.6 or more felt dead.

**Motion**
- Cloth and loose parts need their own clock. Tying them to scroll or wind made them skip.
- Too fluttery and too stiff both look wrong; slow S-curves worked.
- Walking characters: feet must not skid. Scroll sets the destination; the character walks there at its own pace.
- Get proportions right early: the weapon and the flag were both first drawn too big.

**Interaction**
- Controls must be obvious. A joke label on a "next" button confused even its owner.
- Easter egg hints stay barely visible until hovered.
- Check the first second of loading: a hint flashing up during the intro made the site look unpolished.

**Story**
- Give the page a beginning and an end. The opening character returns at the end, older and changed, facing a harder challenge.
- Turn real problems into play, such as bugs as boss fights.

**Assets**
- Draw brand or real-world objects yourself; do not use product photos, official logo files, or game and anime assets.
- Never publish a real signature. Use a monogram.
- Strip location data from photos.

**Testing**
- Check at 320, 360, 375 and 430 px wide, plus a phone held sideways.
- Test with real mouse clicks, not scripted ones.

## 14. Reference site: landonorris.com

Studied for quality, not for its look. Built by OFF+BRAND; Awwwards Site of the Day, 17 Nov 2025.

- **Stack:** Webflow, Three.js, Rive, Lenis, GSAP (ScrollTrigger, SplitText), Taxi for page transitions
- **Type pairing:** a display serif against a heavy grotesque
- **Text reveal, used everywhere:** solid blocks cover each line, then wipe away
- **Hero:** moving blobs reveal a second image; the portrait then shrinks to a card as the page turns dark
- **Horizontal section:** vertical scroll moves mixed-size photos sideways while the background changes colour
- **Grid hover:** a photo opens through an ellipse clip-path as the object scales to 1.1
- **Page transition:** full-colour screen, the logo draws, then the new page's handwriting draws in
- **Timing:** mostly 0.3-0.6 s, bigger moves 1-2.5 s

---

## 15. Source reels and gaps

22 design reels were used: 13 opened and read from frames, 9 from captions only.

| Reel | Topic | Read from |
|---|---|---|
| [DhSIqSkASb3](https://www.instagram.com/p/DhSIqSkASb3/) | 10 effects that don't feel like AI slop | frames |
| [DgS-GIaSB0z](https://www.instagram.com/p/DgS-GIaSB0z/) | Same 10 effects, other version | frames |
| [DgnST0zRoB8](https://www.instagram.com/p/DgnST0zRoB8/) | 10 effects AI won't add unless you name them | frames |
| [Dgq1SwyiTUR](https://www.instagram.com/p/Dgq1SwyiTUR/) | 10 website effects | caption |
| [DggLclwKmJR](https://www.instagram.com/p/DggLclwKmJR/) | 7 hero sections | caption |
| [DhTjvyRBzd3](https://www.instagram.com/p/DhTjvyRBzd3/) | 7 section transitions | caption |
| [DhTE5GmAC4B](https://www.instagram.com/p/DhTE5GmAC4B/) | 6 footers | frames |
| [DhUj0QZx38l](https://www.instagram.com/p/DhUj0QZx38l/) | 36 cursor effects | frames |
| [Dg0WMxQxsHx](https://www.instagram.com/p/Dg0WMxQxsHx/) | 20 high-craft transitions | frames |
| [Dg_YniKNg2k](https://www.instagram.com/p/Dg_YniKNg2k/) | 10 high-craft transitions | caption |
| [DhB18uut7Kn](https://www.instagram.com/p/DhB18uut7Kn/) | 10 more high-craft transitions | caption |
| [DhG1sPCC21S](https://www.instagram.com/p/DhG1sPCC21S/) | 10 transitions that feel expensive | caption |
| [DhSgR7phgjD](https://www.instagram.com/p/DhSgR7phgjD/) | 56 micro-animations | caption |
| [DhVybXbIImd](https://www.instagram.com/p/DhVybXbIImd/) | 17 polish tips | frames |
| [Dg2mDu4Rx75](https://www.instagram.com/p/Dg2mDu4Rx75/) | Same 17 polish tips | frames |
| [Df3Oi9Atj63](https://www.instagram.com/p/Df3Oi9Atj63/) | 10 niche design hacks | frames |
| [DfxOhZmyLXz](https://www.instagram.com/p/DfxOhZmyLXz/) | CSS design rules for agents | caption |
| [DgJO_e6tVkF](https://www.instagram.com/p/DgJO_e6tVkF/) | 10 UI/UX tips: motion | frames |
| [DgOXXIOtR2O](https://www.instagram.com/p/DgOXXIOtR2O/) | 10 UI/UX tips: motion and UX laws | frames |
| [DgWIRkYtR2T](https://www.instagram.com/p/DgWIRkYtR2T/) | 10 UI/UX tips: usability | frames |
| [DhSHSuHOnbD](https://www.instagram.com/p/DhSHSuHOnbD/) | 5 code-only libraries | caption |
| [DhO3pVchfzf](https://www.instagram.com/p/DhO3pVchfzf/) | 10 UI libraries | frames |

The Apple-style scroll recipe in section 3 comes from one extra caption: [DW7lN7sj2ow](https://www.instagram.com/p/DW7lN7sj2ow/).

**Not captured**
- The 56 names in the micro-animations reel (only its caption was read)
- Libraries 8-10 in the UI libraries reel
- Tip 10 in the usability reel (cut off after "Readable…") and tip 10 in DgOXXIOtR2O (the creator held it back)
- Any design reels among the saved posts that were not recognised from their captions
