# How the two films were made

Both are 3D films made from code, with Blender's Python module drawing the pictures on ordinary processors, no graphics card. *Stuck by the nose* came first. *The last pickle* reused its people and tools with a new story, new people, a new place and a much faster way of drawing.

The order below is the order to work in. Each step ends with something to look at, and the next one starts only when that looks right.

## 1. Story and script
- One question, asked in the first second and answered in the last: how does she get off that chair, how does he get out of that jar?
- One thing everybody comes back to: the nose at the net, the hand in the jar. The viewer always knows where they are.
- Helpers arrive one by one and each makes it worse. Then somebody quiet has the small right idea. A last line turns it once more.
- Short plain sentences, about 100 words for 33 seconds. Every line has to be something you can see.
- For the first film a popular short of the same kind was taken apart second by second first, to learn its rhythm: how long a moment lasts, when the camera goes in to explain and out to surprise. The words, people, places and pictures are our own.

## 2. Voice, before any picture
- Kokoro, a free voice that runs on the machine. It also gives the time of every word (`words.json`), and everything after this is timed to those words.
- *Stuck by the nose*: one narrator. *The last pickle*: a narrator, and a second voice for the old lady's one question.

## 3. Beats
- A table with one line for each moment: seconds, words, who does what, which hand touches what, where the camera is. *Stuck by the nose* had 21 beats in 6 takes, *The last pickle* 9 shots.
- Then a rough moving version in plain grey at small size. Story and timing are settled here, where a change costs minutes.

## 4. People
- Everybody is made from one body by settings: sliders for the body, a face described in plain words (nose width, eye spacing, jaw, cheekbones), painted skin, eyes, hair strand by strand, clothes cut from the person's own body and draped as cloth.
- Order that works: bare face in clay from two sides, then skin and eyes, then hair, then clothes, then a portrait in soft window light. Fix the clay face first. No skin or light saves a wrong shape.
- Each person is kept in three weights: full for close-ups, fast for whole takes, light for rough versions.
- What gave them away longest: eyelids that didn't quite shut, white showing above the iris, hair like a solid helmet, skin coming through a sleeve, wrists that pinch when they turn.

## 5. Places and props
- Built in code from simple shapes with soft edges and few strong colours. *Stuck by the nose*: office, van, fire station with an engine, tools. *The last pickle*: one deli.
- The chair's net is really solved as elastic threads for every picture, because the whole story hangs on it. The jar is real glass, with oil in it.
- Skin should be the only thing in the picture with skin's colour, so walls are purple or green.

## 6. Acting
- A move is written as intentions: this hand is on that rail from 11.3 to 14.0, the weight is on the left foot, eyes go to the door first. A solver finds the joints. Hands and feet are given places, never angles, because arms differ in length.
- Eyes lead, then head, then hands. Nobody is ever quite still: breath, weight, small looks.
- **Less is better.** The first acting of *Stuck by the nose* was big and cartoon-like and was thrown away. Every beat was redone calm: small tugs, normal walking speed, faces at most half open. The camera makes the energy.
- Joints stay inside real human ranges. That check came after both films, and it shows: see the end.

## 7. Camera
- Never still, never hurried: it goes in to explain and out to surprise, and the next move starts before the last one ends. Mostly long lenses for faces, very close for the ring and the fingers.
- *Stuck by the nose* has long takes joined inside a movement. *The last pickle* has nine shots with simple cuts.

## 8. Light
- One big soft key from the side, a weak fill that doesn't show in the eyes, a warm lamp behind for the hair. One bright spot in each eye.
- In *The last pickle* the light of the deli stands still, so it was worked out once and stored in the set. Only the people are lit fresh.

## 9. Drawing the pictures

| | Stuck by the nose | The last pickle |
|---|---|---|
| Pictures | 981 | 1,008 |
| How | every picture drawn whole, with several copies for motion blur | every fourth picture drawn whole; the ones between looked up from their neighbours along the exact motion, and only the parts where the neighbours disagree drawn again |
| One picture, same machine | about 58 seconds (six measured) | about 11 seconds, everything counted |
| Machines | up to 12 at once | 1 |
| Whole job, idea to film | about 19 hours, up to about 20 helpers | about 8 and a half hours, two versions |

The aim for the second film was ten times faster. It came out about five times faster a picture and about twice as fast for the whole job.

Hair needs one trick: the cleaner that removes grain also smears strands, so the strands' own colours are put back afterwards.

## 10. Captions, sound, final cut
- Captions are two to four words at a time, placed by the voice's own word times.
- Effects and music are made from numbers in code: creaks, squeaks, steps, a jar, a pop. Quiet under the voice, and never a silent hole.
- The final cut adds colour, a little bloom and grain, joins, captions and sound.
- Then every picture is looked at on contact sheets, and jumps between neighbours are measured. Single bad pictures are drawn again.

## Where the two differ
- **First film:** seven people, four places, long takes, elastic net, hair that swings. Everything was new and most of it was made twice.
- **Second film:** four people, one place, nine shots. Reused the people tools, so the time went into speed, cloth (stripes, gingham, cable knit) and curls.

## What went wrong, honestly
- The first full run-through of *Stuck by the nose* scored 0 out of 10. The faces were stand-ins, the acting was too big and it was shown too early. What helped: finish six seconds completely, agree on those, then do the rest the same way.
- Many machines drew at once from the same folder. Pieces built from different versions had to be drawn again.
- The first version of *The last pickle* was fast, but its people looked worse than the first film's. New hair and cloth, and all 1,008 pictures drawn again.
- In *The last pickle* some wrists turn further than a real wrist can, most clearly near second 29 with the jar.
- The faces still read as very good 3D, not as photographs. Eyes and the edge of the mouth give them away first.
- The sound was measured, never judged by ear while it was made.
