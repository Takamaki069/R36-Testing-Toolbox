# R36 Testing Toolbox

An all-in-one testing and diagnostics application for R36-family handhelds running ArkOS and dArkOS-based systems.

Designed for handheld owners, developers, and anyone diagnosing or repairing these devices, the toolbox provides a collection of hardware tests and system information through a controller-friendly interface.

**Current Version:** v0.15

Everything runs directly on the handheld through a gamepad-controlled menu. No internet connection or additional package installation should be required on the systems tested so far.

---

## Project Status & Compatibility

Please note: this is tested on only a small number of setups. Stress testing, overclocking and undervolting are at your own risk, so back up your SD card first.

| Hardware | Operating System | Status |
|---|---|---|
| R36S | (d)Ark4Clone / dArkOSen / DavOS | ✅ Tested |
| R36H Pro Max | Stock ArkOS / (d)Ark4Clone / dArkOSen / DavOS | ✅ Tested |
| Other RK3326-based handhelds | Compatible ArkOS / dArkOS variants | Untested |

### Testing Notes

- The Run All checklist has been completed successfully on v0.15.
- The application has been used on an R36H Pro Max with a dArkOS-based system.
- The toolbox has also successfully started and run tests on a second ArkOS-based distribution.
- A copy of pygame is bundled for Python 3.7 and Python 3.13. The Python 3.7 version has not yet been tested on a handheld.
- Kernel errors, battery drain, and the full SD card check are not included in Run All and have received little or no hardware testing.
- Other models in the R36 family are expected to be similar, but compatibility has not yet been confirmed.

Reports from users with other handhelds are welcome.

---

## Features

- System information and hardware diagnostics.
- Guided Run All testing checklist with saved reports.
- Controller button, analogue stick, rumble, and button chatter tests.
- Screen colour, gradient, grid, and dead pixel tests.
- Speaker and headphone channel tests.
- CPU stress testing with selectable clock limits and durations.
- OpenGL ES and Vulkan stress and information tests.
- RAM pattern testing with verification.
- SD card sequential, random, and full-capacity testing.
- Wi-Fi and Bluetooth diagnostics.
- Battery and charger monitoring.
- Battery drain testing under CPU load.
- System reports, test logs, and troubleshooting information.

---

## Installation

1. Download the latest release ZIP.
2. Extract the contents into the `tools` folder on your ROMs partition.
3. Make sure `R36 Testing Toolbox.sh` is alongside the `r36_toolbox` folder.
4. Restart EmulationStation.
5. Launch **R36 Testing Toolbox** from the Tools menu.

**Note:** Changing CPU and GPU clock limits requires root access or passwordless `sudo`.

---

## Controls

| Input | Action |
|---|---|
| D-pad or either analogue stick | Navigate menus |
| Hold D-pad or stick direction | Automatically repeat after 1 second |
| A | Select |
| B | Go back or stop a test |
| Select + Start (hold) | Exit the button and button chatter tests |

The default button mapping is configured for the GO gamepad. If your controller uses a different layout, use **Controller → Redo button setup**.

---

## Available Tests

### Run All Checklist

A guided walkthrough of the main hardware tests.

Each test can be run or skipped, and its result can be marked as:

- Pass
- Fail
- Not present
- Skipped

The completed checklist is saved as a report.

The checklist covers:

- Screen colours
- Controller buttons
- Button chatter
- Analogue sticks
- Rumble
- Speakers
- SD card speed (both cards)
- RAM testing (5 minutes)
- CPU stress testing (1 minute, 1296 MHz limit)
- OpenGL ES stress testing (1 minute, 520 MHz limit)
- Wi-Fi
- Bluetooth
- Power monitor

The following tests are **not** included in Run All:

- Full SD card checks
- Battery drain testing
- Vulkan stress testing
- Kernel error checks

### System Information

Displays information about the handheld and its current software environment.

**Hardware and OS information:**
- Device model and operating system
- Kernel version
- CPU and governor
- GPU clock
- Temperature
- RAM
- Battery
- Screen
- Network and Bluetooth
- SD card storage space

**Runtime information:**
- Python version
- SDL version
- C library version
- Installed PortMaster runtimes, including a basic file header check

**Kernel errors:**

Checks for storage, power, temperature, GPU, memory, and crash-related messages since the last boot.

A detected message can indicate a potential problem, but does not automatically prove that hardware is faulty.

### Controller Tests

**Button Test**
- Displays each controller button by name.
- Buttons remain highlighted after being tested.

**Analogue Stick Test**
- Displays raw stick positions.
- Checks resting position and drift.
- Suggests a suitable dead zone.
- Includes a circular movement test to help identify dead spots.

**Rumble Test**
- Sends a one-second vibration command to test the controller's rumble motor.

**Button Chatter Test**
- Detects and counts repeated button triggers, which can help identify worn or dirty buttons.

### Sound & Vision Tests

**Dead Pixel / Colour Test**
- Displays solid colours, gradients, and a grid at the screen's native resolution.
- Helps identify dead pixels, display defects, and colour irregularities.

**Speaker / Headphone Test**
- Plays individual left and right channel tones.
- Tests both channels together to help identify audio issues.

### CPU Tests

**CPU Max Stress**
- Runs a NEON workload across all CPU cores.
- Checks every result for errors.
- Allows selection of a maximum CPU clock, defaulting to 1296 MHz.
- Available test durations: 1, 10, or 30 minutes.

**CPU Stress**
- Runs a lighter CPU workload with result verification.
- Available test durations: 1, 10, or 30 minutes.

### GPU Tests

**OpenGL ES Stress / Vulkan Stress**
- Tests GPU stability under load.
- Allows selection of a maximum GPU clock, defaulting to 520 MHz.
- Available test durations: 1, 10, or 30 minutes.
- Results are checked against a reference generated at the lowest clock speed.

**OpenGL ES Information / Vulkan Information**
- Displays supported versions and graphics features.
- Vulkan information requires `vulkaninfo` to be available on the system.

### RAM Tests

**RAM Pattern Test**
- Writes test patterns to most of the available free memory.
- Reads the data back and verifies the results.
- Available durations: 5 minutes (default), 10 minutes, or 30 minutes.

### Storage Tests

**SD Speed Test (SD1 / SD2)**
- Performs a 1 GB sequential write test.
- Reads the written data back and verifies it.
- Includes random 4K read/write testing.

**Full SD Card Check (SD1 / SD2)**
- Fills the available free space on the selected card.
- Reads the written data back to check for errors.
- Can help identify fake, damaged, or failing SD cards.
- May take several hours to complete.

### Wireless Tests

**Wi-Fi**
- Detects the wireless adapter.
- Tests internet connectivity using ping.
- Scans for available networks.

**Bluetooth**
- Detects the Bluetooth adapter.
- Scans for nearby Bluetooth devices.

### Power Tests

**Power Monitor**
- Displays live battery and charger readings reported by the hardware.

**Battery Drain Test**
- Runs the CPU under load while monitoring battery charge and voltage.
- Available durations: 10 or 30 minutes.

### Reports

The Reports section allows you to:

- Save system reports.
- View previously saved reports.
- View test logs.
- Delete saved reports and logs.

Your controller button mapping is preserved.

---

## Stress Testing & Overclocking

The toolbox includes options for testing different CPU and GPU clock limits.

Please keep the following in mind:

- Selecting a clock speed sets only the **maximum** limit. The system may still clock down automatically.
- The toolbox does not change voltages or introduce new clock speeds.
- Available clock speeds are taken from the device's existing DTB configuration.
- CPU Max Stress and GPU stress tests automatically stop at **90 °C**.
- The previous clock limit is restored when these tests finish.
- A passing test does not guarantee complete stability. Longer 10–30 minute tests are recommended, followed by testing demanding games.

**Warning:** Overclocking and undervolting can cause crashes, instability, and data corruption. Back up your SD card and DTB before experimenting. Use these features at your own risk.

### Full SD Card Check Warning

The full SD card check writes heavily to the selected card and removes only the files it creates for testing.

Back up important data before running this test, and keep the handheld connected to its charger throughout the process.

---

## Logs & Troubleshooting

All toolbox files are saved in the `r36_toolbox` directory.

| File | Contents |
|---|---|
| `toolbox_error.log` | Startup and crash messages. Overwritten each time the application launches. |
| `cpu_log.txt` | CPU test progress and diagnostic information. |
| `gpu_log.txt` | GPU test progress and diagnostic information. |
| `ram_log.txt` | RAM test progress and diagnostic information. |
| `battery_log.txt` | Battery test progress and diagnostic information. |
| `report_*.txt` | Saved system reports and Run All checklist results. |

### Reporting Issues

When reporting a problem, please include:

- Your handheld model.
- Your operating system and version.
- `toolbox_error.log`.
- The relevant test log, if the issue occurred during a test.

This information helps identify whether an issue is related to the hardware, operating system, or the toolbox itself.

---

## Building the Stress Test Binaries

The CPU and Vulkan stress tests use small C programs:

- `burn.c`
- `vkburn.c`
- `vk.comp`

Building these binaries requires:

- Zig
- glslang
- Vulkan headers

Example build commands:

```bash
zig cc -target aarch64-linux-musl -O2 -static -s burn.c -o burn

glslangValidator -V --vn spv -o spv.h vk.comp

zig cc -target aarch64-linux-gnu.2.28 -O2 -s -I. -idirafter /usr/include vkburn.c -o vkburn -ldl
```

---

## Credits

- **AnubisWithCoffee** – Creator and developer of R36 Testing Toolbox.
- **Claude** – Assistance with coding
- **pygame** – Used for the graphical interface. Licensed under LGPL.

---

## Disclaimer

This software is provided as-is, without any guarantee that every test will detect every hardware fault or stability issue.

Stress testing, overclocking, undervolting, and full SD card checks carry risks. Always back up important data before running potentially destructive or intensive tests.

Use at your own risk.

