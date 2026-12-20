---
name: zoom-deck
description: Builds zooming presentations, where a camera flies around one big illustrated canvas instead of flipping through slides (like Prezi). Produces one offline HTML file with animated cards, images, a map view, speaker notes and dives into tiny nested frames. Use this whenever someone asks for a zoom deck, a Prezi or Prezi-style presentation, a zooming or canvas presentation, an infinite canvas deck, or slides that zoom, pan or fly between points, even if they only describe the effect. Not for .pptx files or ordinary linear slides.
---

# Zoom deck

You write a `deck.json` and draw the canvas. `scripts/build.py` turns them into
one HTML file with the camera, controls and animation already working. Leave the
engine in `assets/template.html` alone unless the user wants behaviour it lacks.

Paths below are relative to this skill's folder. Building needs Python 3.8 or
newer and nothing else.

## Steps

1. **Settle the content.** You need the topic, the audience and roughly how many
   stops. Use what the user gave you. If only the topic is known, pick 5 to 8
   stops and say so. Don't invent figures, quotes or results: ask, or leave them out.
2. **Choose the picture.** Find one scene that contains every point, such as a
   landscape, a building cut in half, a map, a machine or a timeline road. This is
   what makes zooming worth it: where a point sits should mean something. Read
   `references/design.md` before you draw.
3. **Place the frames, then draw.** Work on a canvas around 6400 x 3600. Decide
   where each frame goes first, then draw `world.svg` so each frame has calm space
   behind its text and the art sits around it.
4. **Write `deck.json`.** Every field is in `references/deck-format.md`. Put it in
   the user's folder with its images beside it, not in this skill's folder.
5. **Build.** `python scripts/build.py path/to/deck.json` writes `deck.html` next
   to it. Errors stop the build. Fix the warnings too, or know why one is fine.
6. **Look at it.** Open the result in a browser if you have one. Run
   `zoomDeck.audit()` in the page: it returns a list of elements that overlap or
   leave their frame, and an empty list is a pass. Then look at a screenshot of
   every stop, because the audit can't see text that is hard to read over the art.
   `zoomDeck.next()` moves on and `zoomDeck.state().flying` says when it has landed.
   If you can't open a browser, tell the user it hasn't been looked at.
7. **Hand over** the path of the HTML file and the main keys: arrows to move, O for
   the map, N for notes, F for full screen.

## A small deck

```json
{
  "title": "How a bill becomes law",
  "theme": "paper",
  "world": { "w": 6400, "h": 3600, "background": "world.svg" },
  "frames": [
    {
      "id": "draft", "title": "Someone writes it down",
      "x": 300, "y": 400, "w": 1600,
      "elements": [
        { "type": "card", "x": 90, "y": 320, "w": 560, "title": "Draft", "text": "Anyone can suggest one.", "enter": "drop" },
        { "type": "stat", "x": 800, "y": 320, "w": 600, "value": "3", "label": "readings in each house", "step": 1 }
      ],
      "notes": "Ask who has written to their representative."
    }
  ]
}
```

Two coordinate systems are in play. A frame's `x`, `y` and `w` are canvas units. An
element's are on the frame's own 1600 x 900 board, whatever size the frame is on
the canvas, so text sizes mean the same thing in every frame.

With no `path`, the deck opens on the overview, visits the frames in order and ends
on the overview.

## What makes it good

- **Use the images and the motion.** Draw the scene and spot pictures as SVG, or use
  the user's photos. Entrances, `step` reveals and `motion` are there to direct
  attention, so vary them with the content and not at random.
- **Say one thing per stop.** The title states the point ("Most of the trip home is
  downhill"), not the subject ("Rivers").
- **Dive once or twice.** A frame 10 to 30 times smaller, hidden inside something in
  the picture, is the moment people remember. More than two and it's a trick.
- **Keep the trip comfortable.** Put consecutive stops near each other and keep most
  frames a similar size. Big swings make some people feel ill.

`examples/water-cycle` in the repository is a full deck to copy from, if you have it.
