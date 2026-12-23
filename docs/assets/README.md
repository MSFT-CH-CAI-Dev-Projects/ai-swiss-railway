# Asset register

Every image, video and audio file in this repository, in one place ([HUB-021](../hub-requirements.md#hub-021-replaceable-media)). Use it to find the AI-made media and replace it with your own. The backend test [`test_asset_register.py`](../../src/backends/hub-api/tests/test_asset_register.py) fails when a media file is missing here or a row points to a file that no longer exists.

## Where files go

- **Hub-wide images**, such as the landing page hero or an illustration, go in this folder. The frontend imports them, so add each new file to the image build allowlist in [`.dockerignore`](../../.dockerignore) and [`infra/Dockerfile`](../../infra/Dockerfile).
- **Images a demo processes**, such as camera stills, stay in their fixture folder in [`data/synthetic/`](../../data/synthetic/), next to their ground truth. The fixture README labels them as AI-made (HUB-019).
- **Screenshots** for pull requests and issues aren't committed. Attach them on GitHub instead.

## How to replace a file

1. Make the new file in the same format and a similar aspect ratio. Follow the imagery rules in the [hub profile](../hub-profile.md#visual-character): no real liveries, logos, vehicle numbers or recognisable people.
2. Save it under the same path, so no code has to change. If you rename it or change its format, update every place listed under "Used by", and the build allowlist for files in this folder.
3. Do what the row says under "When replacing", for example updating alt text or ground truth.
4. Update the row's "Made by" and the prompt, and the AI-made label in the fixture README or the demo notice if it no longer applies (HUB-019).
5. Run the backend tests.

## Register

### Hub-wide

| File | Shows | Used by | Made by | When replacing |
| --- | --- | --- | --- | --- |
| [readme-hero.jpg](readme-hero.jpg) | A fictional silver passenger train crosses a stone viaduct in a Swiss alpine valley beneath a network of glowing AI connections. | Root [README](../../README.md) and the hub landing page (`src/frontends/hub/src/Hub.tsx`, shown 1280 × 853). | AI image tool, by the coding agent, 22.12.2026. See [prompt](#readme-herojpg). | Keep a landscape crop near 3:2. Update the alt text in the README; the landing page shows it as decoration. |
| [swiss-flag.svg](swiss-flag.svg) | The Swiss flag: a white cross on red. | Root [README](../../README.md) heading. | Coding agent, written as SVG code, 22.12.2026. | Keep the square format and the cross proportions. |

### UC-001 case stills

The approved stills of the alarm in cases A, C and D. The backend serves them, the vision check sends them to the model, and Offline draws its regions on case A's still.

| File | Shows | Used by | Made by | When replacing |
| --- | --- | --- | --- | --- |
| [A/tsd-fb-07-1357.jpg](../../data/synthetic/uc-001/runtime/cases/A/tsd-fb-07-1357.jpg) | A snow-covered spruce hangs in the overhead line about 30 m ahead and presses the wires down. The rails in front are free, and its branches hide the space below it. Day, wet snow. | UC-001 case A: the alarm snapshot, the vision check and the Offline regions. | AI image tool, by the coding agent, 23.12.2026. See [prompt](#case-a-tsd-fb-07-1357jpg). | Keep the scene and 1280 × 853. Redraw the regions of O1 to O3 in [`runtime/offline/vision.json`](../../data/synthetic/uc-001/runtime/offline/vision.json), run the Live evaluation (`evaluate.py --record`) three times and record Replay again. |
| [C/tsd-fb-03-0214.jpg](../../data/synthetic/uc-001/runtime/cases/C/tsd-fb-03-0214.jpg) | Night and heavy snow; wet snow on the lens covers the left third, and nothing can be recognised. | UC-001 case C: the alarm snapshot and the vision check. | AI image tool, by the coding agent, 23.12.2026. See [prompt](#case-c-tsd-fb-03-0214jpg). | Keep it impossible to judge, so the expected `cannotTell` still holds. Run the Live evaluation of case C and record Replay again. |
| [D/tsd-fb-05-1023.jpg](../../data/synthetic/uc-001/runtime/cases/D/tsd-fb-05-1023.jpg) | A broken branch lies beside the track, well outside the rails, and the overhead line is free. Clear day. | UC-001 case D: the alarm snapshot and the vision check. | AI image tool, by the coding agent, 23.12.2026. See [prompt](#case-d-tsd-fb-05-1023jpg). | Show nothing the record lacks, so the expected `noDiscrepancyVisible` still holds. Run the Live evaluation of case D and record Replay again. |

### UC-001 image set

About 20 stills for the Live evaluation of the vision check, outside the deployed image. Their exact prompts, synthetic alert records and ground truth are in [`image-set.json`](../../data/synthetic/uc-001/evaluation/image-set/image-set.json), described in the [fixture README](../../data/synthetic/uc-001/README.md#image-set).

| File | Shows | Used by | Made by | When replacing |
| --- | --- | --- | --- | --- |
| [tsd-fb-07-1012.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-07-1012.jpg) | IS-01: A boulder between the rails on a clear autumn day. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-01` in `image-set.json`. | Update the ground truth and regions of `IS-01` in `image-set.json`. |
| [tsd-fb-05-1341.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-05-1341.jpg) | IS-02: Rocks on the shoulder beside the track on a clear autumn day. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-02` in `image-set.json`. | Update the ground truth and regions of `IS-02` in `image-set.json`. |
| [tsd-fb-03-1126.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-03-1126.jpg) | IS-03: A spruce fallen across the rails below the wires, in rain. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-03` in `image-set.json`. | Update the ground truth and regions of `IS-03` in `image-set.json`. |
| [tsd-fb-07-1448.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-07-1448.jpg) | IS-04: A branch caught on the contact wire, in rain, with drops on the lens. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-04` in `image-set.json`. | Update the ground truth and regions of `IS-04` in `image-set.json`. |
| [tsd-fb-03-0937.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-03-0937.jpg) | IS-05: A branch on the grass beside the track on an autumn morning. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-05` in `image-set.json`. | Update the ground truth and regions of `IS-05` in `image-set.json`. |
| [tsd-fb-05-1205.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-05-1205.jpg) | IS-06: A snow slide with soil and twigs covering the rails, in snowfall. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-06` in `image-set.json`. | Update the ground truth and regions of `IS-06` in `image-set.json`. |
| [tsd-fb-07-1153.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-07-1153.jpg) | IS-07: A snow-laden spruce bent onto the contact wire, in wet snow. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-07` in `image-set.json`. | Update the ground truth and regions of `IS-07` in `image-set.json`. |
| [tsd-fb-03-2318.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-03-2318.jpg) | IS-08: A rock between the rails at night, in the camera's floodlight. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-08` in `image-set.json`. | Update the ground truth and regions of `IS-08` in `image-set.json`. |
| [tsd-fb-05-2144.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-05-2144.jpg) | IS-09: A branch beside the track at night, in rain. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-09` in `image-set.json`. | Update the ground truth and regions of `IS-09` in `image-set.json`. |
| [tsd-fb-07-0302.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-07-0302.jpg) | IS-10: Snow on the lens at night; nothing can be recognised. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-10` in `image-set.json`. | Update the ground truth and regions of `IS-10` in `image-set.json`. |
| [tsd-fb-03-1029.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-03-1029.jpg) | IS-11: A spruce leaning toward the line but clear of the wires, on a winter day. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-11` in `image-set.json`. | Update the ground truth and regions of `IS-11` in `image-set.json`. |
| [tsd-fb-05-1647.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-05-1647.jpg) | IS-12: A pine across the rails at dusk; low sun glare hides the wires. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-12` in `image-set.json`. | Update the ground truth and regions of `IS-12` in `image-set.json`. |
| [tsd-fb-07-1236.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-07-1236.jpg) | IS-13: A boulder beside the track, a bent rail and broken sleepers. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-13` in `image-set.json`. | Update the ground truth and regions of `IS-13` in `image-set.json`. |
| [tsd-fb-03-1315.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-03-1315.jpg) | IS-14: A bush beside the track in heavy rain. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-14` in `image-set.json`. | Update the ground truth and regions of `IS-14` in `image-set.json`. |
| [tsd-fb-05-0958.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-05-0958.jpg) | IS-15: A small rock between the rails on a late-winter morning. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-15` in `image-set.json`. | Update the ground truth and regions of `IS-15` in `image-set.json`. |
| [tsd-fb-07-1721.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-07-1721.jpg) | IS-16: Snow-laden spruces beside the track, clear of the wires, at dusk. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-16` in `image-set.json`. | Update the ground truth and regions of `IS-16` in `image-set.json`. |
| [tsd-fb-03-2233.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-03-2233.jpg) | IS-17: A branch across the rails at night, in rain. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-17` in `image-set.json`. | Update the ground truth and regions of `IS-17` in `image-set.json`. |
| [tsd-fb-05-1109.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-05-1109.jpg) | IS-18: A rock in the grass beside the track on a late-winter day. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-18` in `image-set.json`. | Update the ground truth and regions of `IS-18` in `image-set.json`. |
| [tsd-fb-07-0846.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-07-0846.jpg) | IS-19: Dense fog; only the first metres of track are visible. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-19` in `image-set.json`. | Update the ground truth and regions of `IS-19` in `image-set.json`. |
| [tsd-fb-03-0157.jpg](../../data/synthetic/uc-001/evaluation/image-set/tsd-fb-03-0157.jpg) | IS-20: Water on the lens at night; nothing can be recognised. | UC-001 image-set evaluation. | AI image tool, by the coding agent, 23.12.2026. Prompt: `IS-20` in `image-set.json`. | Update the ground truth and regions of `IS-20` in `image-set.json`. |

## Prompts

### readme-hero.jpg

The exact prompt wasn't kept. The brief was: a Swiss alpine railway at dawn, with a fictional, neutral-coloured passenger train on a stone viaduct, a subtle network motif for AI above the valley, and no logos, brands, vehicle numbers or people.

### Case A: tsd-fb-07-1357.jpg

> A realistic still image from a fixed trackside detector camera on a fictional Swiss mountain railway, wide landscape format (3:2). The camera is mounted about 4 metres high on a mast right beside a single electrified track and looks straight along the track. Concrete sleepers, grey ballast and two rails run ahead and curve gently left into a steep spruce forest. Steel overhead-line masts with cantilever arms stand on the left side; a thin contact wire and a catenary wire run above the track. Daytime, overcast, wet snow falling, strong wind, wet snow on the ballast and branches.
>
> About 30 metres ahead, a tall spruce has fallen from the steep slope on the right and hangs in the overhead line: its upper trunk lies across the contact wire and the catenary wire high above the track, the wires are pressed down into a clearly visible sag where the trunk rests on them, and the snow-covered crown hangs over the wires. The trunk slants up from the slope on the right and stays high above the ground; it does not touch the rails. The rails and sleepers from the camera up to the tree are clearly visible and free of branches. Directly below the hanging tree, a curtain of snow-laden branches and driving snow hides the track, so you cannot see whether branches reach down onto the track there or whether the track behind the tree is clear.
>
> Natural muted winter colours, slight sensor noise, the look of a security camera still. No people, no animals, no trains or vehicles, no buildings, no signs, no text, no timestamp, no on-screen overlay, no logos, no watermark.

### Case C: tsd-fb-03-0214.jpg

> A realistic still image from a fixed trackside detector camera on a fictional Swiss mountain railway, wide landscape format (3:2), taken at night in heavy snowfall. The camera is mounted about 4 metres high on a mast beside a single electrified track and looks along it. The scene is almost black, lit only weakly by the camera's own small floodlight, so the image is dark, grainy and nearly monochrome blue-grey. Dense snowflakes streak through the light. A thick layer of wet snow and ice is stuck on the camera's protective glass and covers roughly the left third of the image as a bright, blurry white smear. In the remaining dark area you can only guess faint shapes: a pale blur of snow on the ground and an indistinct dark lump somewhere ahead, impossible to identify. The rails, the sleepers and the overhead wires are not visible at all. Heavy noise and low contrast, the look of a low-light security camera still. No people, no animals, no trains or vehicles, no lamps or buildings, no text, no timestamp, no on-screen overlay, no logos, no watermark.

### Case D: tsd-fb-05-1023.jpg

> A realistic still image from a fixed trackside detector camera on a fictional Swiss mountain railway, wide landscape format (3:2). The camera is mounted about 4 metres high on a mast right beside a single electrified track and looks straight along the track. Concrete sleepers, grey ballast and two rails run ahead and curve gently right through a mixed forest of spruce and beech on a mountain slope. Steel overhead-line masts with cantilever arms stand on the left side; a thin contact wire and a catenary wire run above the track, clearly intact and free. Bright winter morning, dry, clear sky, light wind, patches of old snow on the ground but the track is free of snow.
>
> About 25 metres ahead, a single broken beech branch, about two metres long, lies on the grass and gravel on the right side, clearly outside the rails and about a metre away from the nearest rail. Nothing touches the overhead line, and the track between and right beside the rails is completely clear as far as you can see.
>
> Natural colours, sharp, slight sensor noise, the look of a security camera still. No people, no animals, no trains or vehicles, no buildings, no signs, no text, no timestamp, no on-screen overlay, no logos, no watermark.
