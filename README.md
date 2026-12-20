# CS 350 Smart Thermostat Prototype

## Project Summary and Problem Solved
This project is a Raspberry Pi 4B smart thermostat prototype built on a breadboard for CS 350. The goal was to design an embedded system that reads real-time temperature data from an AHT20 sensor, manages heating and cooling states through a Python state machine, and gives the user clear feedback and manual control.

Instead of just printing numbers in a terminal, the system had to act like a real device. It uses red and blue GPIO LEDs to show active heating and cooling states, sends status data over UART, accepts physical button input to adjust the target temperature, and displays current readings and status. When the physical 16x2 LCD ran into hardware display failures with stuck bars and solid character blocks, I built a local web UI mirrored on port 8080 so the display logic still functioned and stayed testable without blocking the rest of the build.

## What I Did Particularly Well
* **Hardware troubleshooting and workarounds:** Rather than getting stuck on a failing 16x2 LCD, I diagnosed the issue down to the character cells and pivoted to a browser-mirrored local server on port 8080. That kept the project moving and still proved out the display formatting and state updates.
* **Pin management and conflict resolution:** I resolved a GPIO conflict by moving LCD D7 from GPIO 24 to GPIO 26 while keeping the rest of the LCD wiring clean (RS on 17, RW to GND, E on 27, D4 through D6 on 5, 6, and 13). I also adapted the control scheme to work reliably with two physical buttons on pins 24 and 25 using press-to-raise and hold-to-lower logic.
* **Iterative debugging:** When running into `/dev/mem` permission issues, GPIO busy states, and a `Button.was_held` error in `Thermostat.py`, I isolated each problem with focused GPIOZero tests instead of guessing, fixed the code locally, and pushed clean updates over `scp` to `cs350lab.local`.

## Where I Could Improve
* **Slowing down during initial wiring:** Working without a strict guide and flipping the breadboard orientation early on led to extra time double-checking 3V3 and GND pin placement. Spending a few extra minutes verifying the layout against a pinout diagram up front would save debugging time later.
* **Verifying hardware assumptions sooner:** Testing the LCD and button behavior in smaller standalone scripts before integrating everything into the full thermostat loop would have caught the failing display and GPIO library quirks earlier in the module, as I had assumed everything worked from the week prior; where it did work.

## Tools and Resources Added to My Support Network
* **Official documentation:** Raspberry Pi GPIO pinout references, AHT20 specs, and GPIOZero documentation for checking exact pin behaviors and button methods.
* **Developer communities:** Stack Overflow for tracking down specific Linux permission errors, SSH flags like `IPQoS=off`, and Python library edge cases.
* **Local testing setup:** Using `scp` and SSH to manage files cleanly between my local machine and `~/cs350/CS 350 Code/Module-X/` on the Pi, plus the port 8080 web mirror on a secondary monitor for fast visual debugging.
* **Disclosed AI assistance:** Used as a sounding board for isolating bugs, validating pinouts, and sanity-checking logic before testing on the hardware.

## Transferable Skills
* **Systems-level debugging:** Tracing problems across hardware wiring, Linux permissions, networking, and Python code translates directly to both upper-level coursework and real-world IT operations and software engineering.
* **State machine design:** Structuring device behavior around clear states and transitions is something I can reuse in robotics, game logic, backend services, and future embedded projects.
* **Pragmatic pivoting:** Building a software workaround when physical hardware misbehaves is a useful habit for keeping deadlines intact on any capstone or production project.
* **Remote deployment workflows:** Working comfortably over SSH and `scp` with a headless Linux board carries straight over to Raspberry Pi home-lab builds and server work.

## Maintainability, Readability, and Adaptability
* **Clear separation of concerns:** The sensor reading, state machine logic, GPIO control, and display output are separated cleanly enough that swapping the broken physical LCD for the port 8080 web server did not require rewriting the core thermostat logic.
* **Readable configuration:** Pin assignments and threshold behaviors are kept straightforward in `Thermostat.py` and `TemperatureSensorIntegration.py`, making it easy to adjust wiring (like moving D7 or remapping buttons) without hunting through unrelated logic.
* **Built for adaptation:** Because the display layer can output to a local web UI and UART in addition to physical hardware, the prototype can be adapted for different screens, additional sensors, or remote monitoring with minimal friction.
