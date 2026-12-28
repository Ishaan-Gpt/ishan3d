# The eleven people of the two films

Nobody here is a real person. Everybody is made from settings alone, so each picture below comes with the settings and the command that makes that person.

First, once per machine: "Once per machine" in [../references/realistic-people.md](../references/realistic-people.md). `make.py` below is `blender/make.py` in this folder's parent.

All together: [../show/portraits.jpg](../show/portraits.jpg), drawn by the commands below, and [../show/faces.jpg](../show/faces.jpg), frames of the films.

```bash
python make.py new YOURNAME --from dev --set seed=77 height=1.80
```

## Woman with the nose ring (`maya`)

<img src="maya_film.jpg" width="300"> <img src="maya.jpg" width="300">

Stuck by the nose: long dark hair, hoops, knitted jumper. All settings: [maya.json](maya.json).

```bash
python make.py portrait maya --size 800x1000 --samples 20
```

## Coworker with the chair (`argyle`)

<img src="argyle_film.jpg" width="300"> <img src="argyle.jpg" width="300">

Stuck by the nose: tall and thin, black curls, glasses, patterned jumper. All settings: [argyle.json](argyle.json).

```bash
python make.py portrait argyle --size 800x1000 --samples 20
```

## Coworker in the tie (`bald`)

<img src="bald_film.jpg" width="300"> <img src="bald.jpg" width="300">

Stuck by the nose: stout, mid fifties, bald, short grey-brown beard. All settings: [bald.json](bald.json).

```bash
python make.py portrait bald --size 800x1000 --samples 20
```

## Woman with the butter (`pink`)

<img src="pink_film.jpg" width="300"> <img src="pink.jpg" width="300">

Stuck by the nose: mid forties, round natural hair, pink blazer. All settings: [pink.json](pink.json).

```bash
python make.py portrait pink --size 800x1000 --samples 20
```

## Firefighter with the cutters (`cutters`)

<img src="cutters_film.jpg" width="300"> <img src="cutters.jpg" width="300">

Stuck by the nose: broad and strong, crew cut. All settings: [cutters.json](cutters.json).

```bash
python make.py portrait cutters --size 800x1000 --samples 20
```

## Firefighter with the ladder (`ladder`)

<img src="ladder_film.jpg" width="300"> <img src="ladder.jpg" width="300">

Stuck by the nose: freckles, copper hair tied back. All settings: [ladder.json](ladder.json).

```bash
python make.py portrait ladder --size 800x1000 --samples 20
```

## Fire chief (`chief`)

<img src="chief_film.jpg" width="300"> <img src="chief.jpg" width="300">

Stuck by the nose: early sixties, white hair and moustache. All settings: [chief.json](chief.json).

```bash
python make.py portrait chief --size 800x1000 --samples 20
```

## Man with the pickle jar (`dev`)

<img src="dev_film.jpg" width="300"> <img src="dev.jpg" width="300">

The last pickle: slim, black hair, full moustache, striped T-shirt. All settings: [dev.json](dev.json).

```bash
python make.py portrait dev --size 800x1000 --samples 20
```

## Shop owner (`rosa`)

<img src="rosa_film.jpg" width="300"> <img src="rosa.jpg" width="300">

The last pickle: mid fifties, grey-brown hair, checked shirt, apron. All settings: [rosa.json](rosa.json).

```bash
python make.py portrait rosa --size 800x1000 --samples 20
```

## Paramedic (`zuri`)

<img src="zuri_film.jpg" width="300"> <img src="zuri.jpg" width="300">

The last pickle: tall and lean, cropped hair, green coat. All settings: [zuri.json](zuri.json).

```bash
python make.py portrait zuri --size 800x1000 --samples 20
```

## Old lady in the corner (`bell`)

<img src="bell_film.jpg" width="300"> <img src="bell.jpg" width="300">

The last pickle: white curls, glasses, cable jumper. All settings: [bell.json](bell.json).

```bash
python make.py portrait bell --size 800x1000 --samples 20
```

## What each command does

| Command | Result |
|---|---|
| `python make.py face NAME` | the bare face in clay, front and three quarter |
| `python make.py portrait NAME --quick` | skin, hair, clothes and light, small |
| `python make.py portrait NAME --view full` | the whole body |
| `python make.py build NAME` | the finished person as a Blender file, ready to film |

The first picture of each person is a frame of the film. The second is what the command above draws.

The settings the program really reads are in `../blender/src/people.py` and `crew.py`, and the body sliders in `../blender/data/bodies.json`; the `.json` files here are the same settings written out to read and compare. The code that turns them into a person: the table at
the end of [realistic-people.md](../references/realistic-people.md).
