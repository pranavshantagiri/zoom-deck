# Designing the canvas

## Pick the picture from the subject

Ask what the subject looks like if you stand far enough back to see all of it.

| The content is | A picture that holds it |
|---|---|
| A process or cycle | A landscape, a factory floor, a kitchen |
| Parts of a whole | A cutaway: a house, a body, a ship, a phone |
| A history | A road, a river, layers of rock, tree rings |
| A problem and an answer | Two banks and a bridge |
| Scales of size | One object, and dives into it |

Scattered rectangles joined by lines are the weak version. If swapping two frames
would change nothing, the picture isn't doing any work.

## Lay out the canvas

1. Put frames down first, as rectangles. Widths of 1400 to 1800 on a 6400 canvas are
   comfortable. Leave at least a quarter of a frame's width between neighbours.
2. Route the path so each stop is next to the last and lines don't cross. Left to
   right, or a loop, is easy to remember.
3. Draw the scene in large flat shapes. Put detail between frames and at their edges.
4. The overview is a slide too. It opens and closes the talk, so check that it reads
   as one picture and that the titles on it are in sensible places.

## Draw for zooming

- Use SVG. A photo stretched over the canvas goes soft when the camera is close.
- Shapes that look fine from far away are huge up close: a 10-unit line is thin on the
  overview and bold in a frame. Check both views.
- Let shapes that meet overlap slightly. Hairline gaps show up at some zooms.
- Skip SVG filters and large blurs. They make the flight stutter.
- Put moving or repeated things in `decor` as separate small files.

## Text over art

Keep the board behind text to one flat tone or a slow gradient. If an edge has to pass
behind words, use a `card`, `backed: true` or a `panel` frame. On dark areas set the
frame's `ink` to white. Aim for at least 4.5:1 contrast.

Keep the bottom 60 units of the board and the top right corner light: the minimap
covers the corner on wide screens.

## Motion

- Landing already moves the whole screen, so let the entrances be calm. Pick one kind
  for cards and one for numbers and keep to them through the deck.
- Use `step` when the speaker will say something between two items. Otherwise let them
  arrive together.
- One looping `motion` per view. It should be something that moves in life: a sun, a
  boat, a cog.
- Go and come back through the same frame when you dive, so nobody gets lost.

## Dives

Hide the small frame inside an object the larger frame already talks about, and match
the colours so the surface becomes the background as the camera arrives. Keep
that object still: if it has `motion`, the frame and the
object will drift apart.
