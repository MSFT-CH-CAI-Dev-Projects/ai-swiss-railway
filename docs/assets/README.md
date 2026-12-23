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

| File | Shows | Used by | Made by | When replacing |
| --- | --- | --- | --- | --- |
| [readme-hero.jpg](readme-hero.jpg) | A fictional silver passenger train crosses a stone viaduct in a Swiss alpine valley beneath a network of glowing AI connections. | Root [README](../../README.md) and the hub landing page (`src/frontends/hub/src/Hub.tsx`, shown 1280 × 853). | AI image tool, by the coding agent, 22.12.2026. See [prompt](#readme-herojpg). | Keep a landscape crop near 3:2. Update the alt text in the README; the landing page shows it as decoration. |
| [swiss-flag.svg](swiss-flag.svg) | The Swiss flag: a white cross on red. | Root [README](../../README.md) heading. | Coding agent, written as SVG code, 22.12.2026. | Keep the square format and the cross proportions. |

## Prompts

### readme-hero.jpg

The exact prompt wasn't kept. The brief was: a Swiss alpine railway at dawn, with a fictional, neutral-coloured passenger train on a stone viaduct, a subtle network motif for AI above the valley, and no logos, brands, vehicle numbers or people.
