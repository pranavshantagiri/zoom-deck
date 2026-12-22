# zoom-deck

Ask Claude for a presentation and get one big picture that a camera flies around, like Prezi. You get a web page that works
offline, and a PowerPoint file you can edit.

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

Text, pictures, links, steps and speaker notes are real PowerPoint objects. The scene is one picture, cropped for each slide,
and the Morph transition flies between the crops. PowerPoint 2019, 2021 and Microsoft 365 play it; older versions fade instead.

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

- It can't import PowerPoint. In the exported file, the scene itself is a picture, and fonts come from the computer it
  opens on.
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
- **Draw charts from data**, as native charts in PowerPoint.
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
