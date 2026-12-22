---
name: art-direction
description: Decide how something should look before anyone makes it, and judge whether the result is good enough. Use before drawing or designing any deck, slide, page, poster, game screen or 3D scene, and whenever someone says a result looks generic, flat, cheap or AI-made.
---

# Art direction

A generic result comes from skipping the decision, not from missing effects. Decide, make one thing, look hard, fix.

## 1. Find the object
Write one sentence: **"It looks like ___, because ___."** The blank is a real thing from the subject's own world that
could be photographed: a cabinet of rooms, layered cut paper, a route on a station wall. "Modern and clean" is not an
answer. Then name the **one idea people will remember** and run it through everything (one marble rolling through every room).

Try three different answers before choosing. Throw away any that would suit a different subject just as well.

## 2. Choose what it's made of
| Material | Good for | How |
|---|---|---|
| **Built miniature** | how things work, places, organisations | Blender: `zoom-deck/scripts/diorama.py` |
| **Cut paper** | nature, stories, teaching | the same kit's `sheet()`, example `examples/deep-sea/scene.py` |
| **Photographs** | people, food, travel, anything real | the user's own, or licensed with credit; one crop style, one grade |
| **Type alone** | arguments, quotes, launches | one large face; the words are the picture |
| **Drawn diagram** | data, systems | SVG from real data, two colours and one accent |
| **Flat SVG scene** | last choice | only with a strong style; geometric people and furniture on a pastel wall is the look to avoid |

If Blender isn't installed, say so and use another row. Never fake photographs, and don't imitate a living artist.

## 3. Set the rules, in the project's design notes
- **Colour**: one colour owns most of the area. One accent, used only for the idea. Take the rest from the material.
- **Light**: one direction for the key light. Real shadows do more than any effect.
- **Type**: at most two families, chosen for this subject. Large jumps in size: headline at least 2.5 times the text.
- **Space**: leave one quiet area in every view, and put the words there. Don't put words in boxes to rescue a busy background.
- **Words**: use plain words and be specific. Headlines make a point.

## 4. Look at it properly
Render it and open the pictures. Judge at full size and as a small thumbnail, in this order:
1. Cover the words. Can you tell what it's about?
2. What do you see first? Is it the idea?
3. Is every word readable without effort, at 4.5:1 or better where it really sits?
4. Would someone guess a machine made it? Name the exact reason and fix that.
5. Compare with one excellent piece of the same kind. What does it do that this doesn't? Do that.

Passing an overlap check is not the same as looking good. Do at least two rounds. Fix the weakest view first, then remove
one thing. If the user dislikes it, change the direction, not the details.

## Tells to remove
Rows of three equal cards. Pills and rounded boxes around everything. Purple-to-blue gradients, glows, glass. Cream page
with a serif and a terracotta accent. Small capitals above headings. One coloured word in a headline. Emoji as icons.
01 / 02 / 03 on things that have no order. Stock-style flat people. Robots, brains, light bulbs and rockets as symbols.

## Credit
Some of this was learned from [Taste Skill](https://github.com/Leonxlnx/taste-skill) (MIT), which also has a writing guide.
For full websites, its complete version adds layouts and a browser check:
`npx skills add https://github.com/Leonxlnx/taste-skill --skill design-taste-frontend`. Ask the user first. It installs
a hook that runs its checker whenever a session stops.
