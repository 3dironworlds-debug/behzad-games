# Behzad Games — 1.27.0

![Behzad Games](assets/github-banner.svg)

[فارسی](README.fa.md) | [Security](SECURITY.md) | [Contributing](CONTRIBUTING.md)

A Persian-first desktop arcade collection with 30 active games, offline practice, LAN multiplayer, career progression and mastery missions. Built with Python and PySide6. English catalogue search is supported; gameplay and menus remain Persian.

## Start on Windows
Extract the source, run `INSTALL.bat`, then `TEST.bat` and `RUN.bat`. Internet is required for dependency installation, not local matches. Use the same version on all computers (protocol 35). Host a room, discover it from another computer on the same trusted LAN, mark ready and start from the host.

Alternatively, with Python 3.12: `python -m pip install -r requirements.txt`, then `python main.py`. Tests: `python -m unittest discover -s tests -v`. Windows build scripts require the build dependencies and Inno Setup; no compiled installer is included.

## Games
- Tank Battle (`tanks`)
- Explosive Maze (`maze`)
- Falling Floor (`falling`)
- Cat and Mouse (`catmouse`)
- Turbo Ping Pong (`pong`)
- Word Garden (`words`)
- Air Battle (`air`)
- Turbo Racing (`race`)
- Archery Battle (`archery`)
- Fire and Ice (`fireice`)
- Beach Volleyball (`volley`)
- Bubble Land (`bubbles`)
- Crazy Kitchen (`kitchen`)
- Treasure Hunters (`treasure`)
- Naval Battle (`naval`)
- Robot Wars (`robots`)
- Galaxy Battle (`galaxy`)
- Monster Attack (`monsters`)
- Turbo Soccer (`soccer`)
- Crazy Basketball (`basket`)
- Motorbike Racing (`moto`)
- Jet Ski Racing (`jetski`)
- Fantasy Golf (`golf`)
- Jewel Empire (`jewels`)
- Block Battle (`blocks`)
- Fishing (`fishing`)
- Diamond Miners (`miners`)
- Dinosaur Island (`dinos`)
- Firefighter Heroes (`rescue`)
- Wizard Battle (`wizards`)

## Architecture
- `behzad/core`: settings, resources, catalogue, progression and QA.
- `behzad/game2d`: simulation, input and match sessions.
- `behzad/network`: TCP/UDP discovery and multiplayer protocol.
- `behzad/ui`: Qt menus, lobby and rendering.
- `assets`, `tools`: game media and generation/build utilities.

## Status and limitations
The source includes 30 games; zombie gameplay is planned, not implemented. LAN traffic is not encrypted or authenticated against hostile peers. Use a trusted private network. Windows binary, physical LAN and human gameplay balance require validation. English localization is partial. See the original Persian guides in `docs/`.

## Credits
Project concept, engineering direction and requirements: Iron Crow (Behzad). Coding and implementation assistance: OpenAI GPT / ChatGPT. Human Engineering × Artificial Intelligence.

MIT publication is conditional on the owner's confirmation of code and asset rights. See the license included at publication.
