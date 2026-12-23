# zoom-deck

Ask Claude for a presentation and get one big picture that a camera flies around, like Prezi. You get a web page that works
offline, and a PowerPoint file you can edit. It also makes ordinary slides, and can make a PowerPoint you already have fly.

![A camera sinks from a paper boat, past a whale and an anglerfish, to a submarine at the bottom of the sea](docs/deep-sea.webp)

Try it: download this repository, open [`examples/deep-sea/deck.html`](examples/deep-sea/deck.html) in a browser and press the
right arrow. The same deck for PowerPoint is [`deck.pptx`](examples/deep-sea/deck.pptx).

The sea is a real 3D scene made of card, lit by one lamp. A [short Python file](examples/deep-sea/scene.py) builds it in
[Blender](https://www.blender.org), and Claude can write a new one for your topic. Without Blender, use photos or drawn art,
like the [water cycle](examples/water-cycle/deck.html).

## Install

**Claude Code:**

```
/plugin marketplace add pranavshantagiri/zoom-deck
/plugin install zoom-deck@zoom-deck
```

**Claude Code, without a plugin.** Copy the `skills/zoom-deck` folder into
`~/.claude/skills/`, or into `.claude/skills/` in one project. Delete it to uninstall.

**Other agents.** The skill is a plain `SKILL.md` folder in the open
[Agent Skills](https://agentskills.io) format. Put `skills/zoom-deck` wherever your agent
looks for skills. It needs to be able to run Python.

Then ask for what you want:

> Make me a zooming presentation about how coffee gets from the farm to the cup, about
> seven stops, for a school class.

## Use it by hand

You need Python 3.8 or newer. The web page needs no packages.

```
python skills/zoom-deck/scripts/build.py examples/water-cycle/deck.json
```

That writes `deck.html` beside `deck.json`. Add `--check` to look for problems without
writing anything. The format is described in
[`deck-format.md`](skills/zoom-deck/references/deck-format.md).

### Make a PowerPoint file

```
python -m pip install python-pptx pillow
python skills/zoom-deck/scripts/to_pptx.py examples/deep-sea --heading "Arial Black"
```

![The same deck playing in PowerPoint](docs/powerpoint.webp)

A canvas can also be four times larger. This one has 11 stops, from a factory to a shop, and close-up pictures that stay sharp
when the camera dives in. Open [`examples/the-box/deck.html`](examples/the-box/deck.html) or [`deck.pptx`](examples/the-box/deck.pptx):

![The camera flying over a tabletop world: factory, lorry, port, ship, train, town and shop](docs/the-box.webp)

Text, pictures, links, steps and speaker notes are real PowerPoint objects. The scene is one picture, cropped for each slide,
and the Morph transition flies between the crops. PowerPoint 2019, 2021 and Microsoft 365 play it; older versions fade instead.

### Make ordinary slides

![Nine slides about shipping containers: a red box on a crane, the number 194,582, a cargo ship, two charts, road, rail and sea, four steps and a table](docs/slides.webp)

```
python skills/zoom-deck/scripts/make_pptx.py examples/the-box/slides.json
```

Charts, tables, words and notes can all be edited in PowerPoint. There are 13 kinds of slide and four styles, or it can copy the
colours and fonts of a deck you have. The format is in [`slides-format.md`](skills/zoom-deck/references/slides-format.md).

### Make any PowerPoint fly

![The same slides on one board, with the camera moving from slide to slide in PowerPoint](docs/flying.webp)

```
python skills/zoom-deck/scripts/fly_pptx.py talk.pptx
```

You get a copy, `talk-flying.pptx`, where a camera moves between your slides. Everything on them stays editable and lands exactly
where it was. It takes pictures of the slides with PowerPoint on Windows; anywhere else, export them yourself and add
`--pictures FOLDER`. Add `--html FOLDER` for a browser version too.

### Make a scene

```
blender -b --factory-startup -P examples/deep-sea/scene.py -- world.png --width 1200 --samples 12
```

That is a quick draft. Use `--width 5760 --samples 28` for the final picture. The kit is
[`diorama.py`](skills/zoom-deck/scripts/diorama.py).

## What a deck can do

- Fly between frames on a smooth path that pulls back on long trips
- Dive into a frame hidden inside another one
- Bring in cards, pictures, numbers and lists as the camera lands, or one press at a time
- Show a map, a minimap, speaker notes and full screen
- Be explored freely with the mouse or by pinching
- Link straight to any frame, with `deck.html#frame-id`
- Cut between stops for people who have reduced motion turned on

## Limits

- In PowerPoint files, the scene or board is one picture, and fonts come from the computer the file opens on. After changing a
  slide in a flying copy, edit the original and run it again.
- In a flying copy, the old slide fades for a moment as the camera leaves it.
- Speaker notes show on the same screen as the deck. There is no second-screen view.
- It has been tested in Chrome on Windows. Safari and Firefox haven't been tested.

## Tests

```
python -m unittest discover tests
```

## Help wanted

- **Try a deck in Safari, Firefox, Keynote or Google Slides** and say what breaks. No code needed.
- **Make a new art kit** in Blender: clay, blueprint, printed poster, model landscape.
- **Build a presenter view** on a second screen, with notes and a timer.
- **Draw charts from data** in the browser version. PowerPoint already has them.
- **Add a style or a kind of slide** to `make_pptx.py`.
- **Add a deck you're proud of** to `examples/`.

Open an issue to say what you're taking. The engine is `skills/zoom-deck/assets/template.html` and the builder is
`skills/zoom-deck/scripts/build.py`. Please keep both free of dependencies, rebuild the examples after a change to either,
and run the tests.

This is part of [Agent Studio](https://github.com/pranavshantagiri/agent-studio), where a team of agents can build one deck together.

## Credits

The camera path follows Jarke van Wijk and Wim Nuij, "Smooth and efficient zooming and
panning" (2003). Licensed under [MIT](LICENSE).

The deep-sea example uses facts from [NOAA](https://oceanservice.noaa.gov/facts/light_travel.html),
[NOAA Fisheries](https://www.fisheries.noaa.gov/species/sperm-whale),
[MBARI](https://www.mbari.org/animal/deep-sea-anglerfish/) and the
[US Navy](https://history.navy.mil/about-us/leadership/director/directors-corner/h-grams/h-gram-041/h-041-6.html). It embeds Anybody
and Familjen Grotesk under the SIL Open Font License.

The shipping container example uses figures from Marc Levinson's *The Box*, Wikipedia and
[Maritime Executive](https://maritime-executive.com/article/msc-receives-second-ultra-large-and-this-one-is-the-world-s-largest).
