# Smart Gripper

[![CI](https://github.com/AbdelilahElghalem/smart-gripper/actions/workflows/ci.yml/badge.svg)](https://github.com/AbdelilahElghalem/smart-gripper/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A sensor board that gives a robot gripper a sense of touch, and the gripper built around it, by Abdel-ilah El ghalem. The board measures the force in each finger, sees how far away the object is, and feels slips and knocks. The gripper is designed for a UR5e robot and picks up circuit boards by their edges.

**Live animation:** https://abdelilahelghalem.github.io/smart-gripper/

The public page is one `index.html`. Everything is inside the file, so it also runs offline: download it and open it.

![The sensor board](images/sensor-board.webp)

## What the animation shows

1. **Assembly:** the real board gets its parts, mounts in the gripper, and gets its clear cover, load cells and fingertips
2. **Test run:** the robot takes a board from a tray, places it on a test station and returns it, with a live operator screen

Drag to look around, click the progress bars to jump, and press space to pause.

## The sensor board

![Top view with numbered parts](images/sensor-board-numbered.png)

| | | | |
|---|---|---|---|
| **1** | 24 V and CAN plug | **10** | USB-C |
| **2** | Input protection: fuse, surge clamp, two diodes | **11** | Motor link |
| **3** | Voltage converter, 24 V to 3.3 V | **12** | Load cell 1 plug |
| **4** | Coil of the converter | **13** | Load cell 2 plug |
| **5** | Controller | **14** | I2C plug for extra sensors |
| **6** | Force converter for the load cells | **15** | Status and grip lights |
| **7** | Motion sensor | **16** | BOOT button |
| **8** | Distance sensor | **17** | Debug pads |
| **9** | CAN driver | **18** | 120 ohm jumper for the CAN cable |

![Top view with the printed part names](images/sensor-board-top.png)

### Schematic

[![Schematic of the sensor board](images/schematic-draft.svg)](images/schematic-draft.svg)

Click the drawing to open it full size.

## The design

| Sensor board | |
|---|---|
| Size | 55 × 42 mm, 4 copper layers, 79 parts and four mounting holes |
| Force | ADS1220 24-bit converter, one load cell per finger |
| Distance | VL53L1X, from 40 mm |
| Slip and knocks | ISM330DHCX motion sensor |
| Controller | STM32G474 |
| Connections | 24 V and CAN FD, USB-C, motor link, I2C |

| Gripper | |
|---|---|
| Robot | UR5e, ISO 9409-1-50-4-M6 flange |
| Opening | 45 to 75 mm, both fingers move together |
| Grip force | 10 N per finger (design value) |
| Fingers | TAL220 5 kg load cells |
| Weight | about 1.5 kg |

## Good to know

This is a concept. Nothing has been built and the board has no firmware yet. The readings on the operator screen are scripted, not measured, and "Testing" only means that the board is seated.

The function test of the board is a simulation: 32 of 36 checks passed, 1 is marginal and 3 failed. The failures are too much force when closing fast on a hard object, and two faults that leave the stop signal stuck at "safe to close". Every check is listed in [tests/results.json](tests/results.json).

The motor can push about 175 N per finger when stalled, but the load cells are rated for about 59 N, so the motor controller must limit the current. Have someone qualified check the design before you build it.

## Checks

```sh
npm run build                # bundle src/ into index.html
npm test                     # grip force, path, hand-over points, sensor range, arm reach, parts
npm run test:perturb         # makes the grip three times stronger: the force check must fail
uv run --with numpy --with matplotlib python tests/simulate_board.py   # function test of the board
```

The board layout passes its design rule check with no errors and no missing connections.

## Layout

| Path | Content |
|---|---|
| `index.html` | the generated page. Do not edit it by hand |
| `src/page.html` | page shell and styles |
| `src/js/10-logic.js` | timing, path, readings and arm geometry, also used by the tests |
| `src/js/20-app.js` | 3D view, both sections, operator screen and controls |
| `src/data/geometry.json` | packed 3D parts of the board and the gripper |
| `cad/` | gripper and sensor board as STEP files, for SolidWorks, Fusion and other CAD programs, and the gripper's design source |
| `images/` | pictures on this page and the schematic |
| `specs/` | parts list and connection list |
| `tests/` | the checks above and the results of the function test |
| `tools/build.mjs` | makes `index.html` |

## Development

```sh
npm ci                       # three.js and esbuild, only needed for the build
npm run build
npm test
```

Edit `src/`, run `npm run build`, and commit `index.html` together with the source change. CI fails if they do not match.

Built with the help of an AI assistant (Claude). Product names belong to their owners, and the models of bought parts are simplified.

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CHANGELOG.md](CHANGELOG.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
