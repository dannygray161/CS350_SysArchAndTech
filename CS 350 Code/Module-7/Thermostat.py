#
# Thermostat - This is the Python code used to demonstrate
# the functionality of the thermostat that we have prototyped throughout
# the course. 
#
# This code works with the test circuit that was built for module 7.
#
# Functionality:
#
# The thermostat has three states: off, heat, cool
#
# The lights will represent the state that the thermostat is in.
#
# If the thermostat is set to off, the lights will both be off.
#
# If the thermostat is set to heat, the Red LED will be fading in 
# and out if the current temperature is blow the set temperature;
# otherwise, the Red LED will be on solid.
#
# If the thermostat is set to cool, the Blue LED will be fading in 
# and out if the current temperature is above the set temperature;
# otherwise, the Blue LED will be on solid.
#
# One button will cycle through the three states of the thermostat.
#
# One button will raise the setpoint by a degree.
#
# One button will lower the setpoint by a degree.
#
# The LCD display will display the date and time on one line and
# alternate the second line between the current temperature and 
# the state of the thermostat along with its set temperature.
#
# The Thermostat will send a status update to the TemperatureServer
# over the serial port every 30 seconds in a comma delimited string
# including the state of the thermostat, the current temperature
# in degrees Fahrenheit, and the setpoint of the thermostat.
#
#------------------------------------------------------------------
# Change History
#------------------------------------------------------------------
# Version   |   Description
#------------------------------------------------------------------
#    1          Initial Development
#------------------------------------------------------------------

##
## Import necessary to provide timing in the main loop
##
from time import sleep
from datetime import datetime

##
## Imports required to allow us to build a fully functional state machine
##
from statemachine import StateMachine, State

##
## Imports necessary to provide connectivity to the 
## thermostat sensor and the I2C bus
##
import board
import adafruit_ahtx0

##
## These are the packages that we need to pull in so that we can work
## with the GPIO interface on the Raspberry Pi board and work with
## the 16x2 LCD display
##
# import board - already imported for I2C connectivity
import digitalio
import adafruit_character_lcd.character_lcd as characterlcd

## This imports the Python serial package to handle communications over the
## Raspberry Pi's serial port. 
import serial

##
## Imports required to handle our Button, and our PWMLED devices
##
from gpiozero import Button, PWMLED

##
## This package is necessary so that we can delegate the blinking
## lights to their own thread so that more work can be done at the
## same time
##
from threading import Thread, Lock

##
## This is needed to get coherent matching of temperatures.
##
from math import floor

##
## Imports for local HTTP server to mirror the 16x2 LCD display
##
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

##
## DEBUG flag - boolean value to indicate whether or not to print 
## status messages on the console of the program
## 
DEBUG = True

##
## Create an I2C instance so that we can communicate with
## devices on the I2C bus.
##
i2c = board.I2C()

##
## Initialize our Temperature and Humidity sensor
##
thSensor = adafruit_ahtx0.AHTx0(i2c)

##
## Initialize our serial connection
##
## Because we imported the entire package instead of just importing Serial and
## some of the other flags from the serial package, we need to reference those
## objects with dot notation.
##
## e.g. ser = serial.Serial
##
ser = serial.Serial(
        port='/dev/ttyS0', # This would be /dev/ttyAM0 prior to Raspberry Pi 3
        baudrate = 115200, # This sets the speed of the serial interface in
                           # bits/second
        parity=serial.PARITY_NONE,      # Disable parity
        stopbits=serial.STOPBITS_ONE,   # Serial protocol will use one stop bit
        bytesize=serial.EIGHTBITS,      # We are using 8-bit bytes 
        timeout=1          # Configure a 1-second timeout
)

##
## Our two LEDs, utilizing GPIO 18, and GPIO 23
##
redLight = PWMLED(18)
blueLight = PWMLED(23)

##
## HTML template for the port 8080 16x2 LCD web mirror
##
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SysTec Thermostat 16x2 LCD Mirror</title>
  <style>
    body {
      background-color: #111317;
      color: #e5e7eb;
      font-family: 'Courier New', Courier, monospace;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      margin: 0;
    }
    .bezel {
      background: #1f2937;
      border: 4px solid #374151;
      border-radius: 12px;
      padding: 28px 36px;
      box-shadow: 0 20px 45px rgba(0, 0, 0, 0.65);
    }
    .label {
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 0.85rem;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #9ca3af;
      margin-bottom: 12px;
      text-align: center;
    }
    .lcd-screen {
      background-color: #1b5e20;
      color: #b9f6ca;
      border: 3px solid #0d3311;
      border-radius: 6px;
      padding: 18px 24px;
      font-size: 2.4rem;
      font-weight: bold;
      line-height: 1.45;
      letter-spacing: 0.12em;
      text-shadow: 0 0 8px rgba(185, 246, 202, 0.45);
      min-width: 18ch;
      white-space: pre;
    }
    .controls {
      margin-top: 18px;
      display: flex;
      gap: 10px;
      justify-content: center;
    }
    button {
      font-family: system-ui, -apple-system, sans-serif;
      font-weight: 600;
      font-size: 0.85rem;
      padding: 8px 14px;
      border-radius: 6px;
      border: 1px solid #4b5563;
      background: #374151;
      color: #f9fafb;
      cursor: pointer;
    }
    button:hover { background: #4b5563; }
  </style>
</head>
<body>
  <div class="bezel">
    <div class="label">SysTec Smart Thermostat &mdash; 16&times;2 LCD Mirror</div>
    <div class="lcd-screen" id="lcd">Initializing...</div>
    <div class="controls">
      <button onclick="sendCmd('cycle')">Cycle Mode</button>
      <button onclick="sendCmd('inc')">Temp +1&deg;</button>
      <button onclick="sendCmd('dec')">Temp -1&deg;</button>
    </div>
  </div>
  <script>
    async function sendCmd(action) {
      await fetch('/action/' + action, { method: 'POST' });
      pollDisplay();
    }
    async function pollDisplay() {
      try {
        const res = await fetch('/state', { cache: 'no-store' });
        const data = await res.json();
        document.getElementById('lcd').textContent = data.line1 + '\\n' + data.line2;
      } catch (err) {
        document.getElementById('lcd').textContent = 'Connection lost\\nRetrying...';
      }
    }
    setInterval(pollDisplay, 500);
    pollDisplay();
  </script>
</body>
</html>
"""


##
## ManagedDisplay - Class intended to manage the 16x2 
## Display
##
## This code is largely taken from the work done in module 4, and
## converted into a class so that we can more easily consume the 
## operational capabilities.
##
class ManagedDisplay():
    ##
    ## Class Initialization method to setup the display
    ##
    def __init__(self, host="0.0.0.0", port=8080):
        ##
        ## Setup the virtual 16x2 display mirrored over HTTP on port 8080
        ## to replace the broken hardware LCD without using GPIO lines.
        ##
        self.lcd_columns = 16
        self.lcd_rows = 2 
        self._lock = Lock()
        self._lines = [" " * 16, " " * 16]
        self.machine_ref = None

        display_ref = self

        class LCDRequestHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/state":
                    with display_ref._lock:
                        payload = json.dumps({
                            "line1": display_ref._lines[0],
                            "line2": display_ref._lines[1],
                        }).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                elif self.path in ("/", "/index.html"):
                    body = HTML_TEMPLATE.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()

            def do_POST(self):
                if display_ref.machine_ref is not None:
                    if self.path == "/action/cycle":
                        display_ref.machine_ref.processTempStateButton()
                    elif self.path == "/action/inc":
                        display_ref.machine_ref.processTempIncButton()
                    elif self.path == "/action/dec":
                        display_ref.machine_ref.processTempDecButton()
                    else:
                        self.send_response(404)
                        self.end_headers()
                        return
                self.send_response(204)
                self.end_headers()

            def log_message(self, format, *args):
                return

        self.server = ThreadingHTTPServer((host, port), LCDRequestHandler)
        self.server_thread = Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()

        if(DEBUG):
            print(f"* Web LCD mirror active on port {port}")

    ##
    ## cleanupDisplay - Method used to cleanup the web display server
    ##
    def cleanupDisplay(self):
        # Clear the LCD first - otherwise we won't be able to update it.
        self.clear()
        self.server.shutdown()
        self.server.server_close()
        
    ##
    ## clear - Convenience method used to clear the display
    ##
    def clear(self):
        with self._lock:
            self._lines = [" " * 16, " " * 16]

    ##
    ## updateScreen - Convenience method used to update the message.
    ##
    def updateScreen(self, message):
        parts = message.split("\n", 1)
        line1 = parts[0][:16].ljust(16)
        line2 = (parts[1] if len(parts) > 1 else "")[:16].ljust(16)
        with self._lock:
            self._lines = [line1, line2]

    ## End class ManagedDisplay definition  

##
## Initialize our display
##
screen = ManagedDisplay()

##
## TemperatureMachine - This is our StateMachine implementation class.
## The purpose of this state machine is to manage the three states
## handled by our thermostat:
##
##  off
##  heat
##  cool
##
##
class TemperatureMachine(StateMachine):
    "A state machine designed to manage our thermostat"

    ##
    ## Define the three states for our machine.
    ##
    ##  off - nothing lit up
    ##  red - only red LED fading in and out
    ##  blue - only blue LED fading in and out
    ##
    off = State(initial = True)
    heat = State()
    cool = State()

    ##
    ## Default temperature setPoint is 72 degrees Fahrenheit
    ##
    setPoint = 72

    ##
    ## cycle - event that provides the state machine behavior
    ## of transitioning between the three states of our 
    ## thermostat
    ##
    cycle = (
        off.to(heat) |
        heat.to(cool) |
        cool.to(off)
    )

    ##
    ## on_enter_heat - Action performed when the state machine transitions
    ## into the 'heat' state
    ##
    def on_enter_heat(self):
        self.updateLights()

        if(DEBUG):
            print("* Changing state to heat")

    ##
    ## on_exit_heat - Action performed when the statemachine transitions
    ## out of the 'heat' state.
    ##
    def on_exit_heat(self):
        redLight.off()

    ##
    ## on_enter_cool - Action performed when the state machine transitions
    ## into the 'cool' state
    ##
    def on_enter_cool(self):
        self.updateLights()

        if(DEBUG):
            print("* Changing state to cool")
    
    ##
    ## on_exit_cool - Action performed when the statemachine transitions
    ## out of the 'cool' state.
    ##
    def on_exit_cool(self):
        blueLight.off()

    ##
    ## on_enter_off - Action performed when the state machine transitions
    ## into the 'off' state
    ##
    def on_enter_off(self):
        redLight.off()
        blueLight.off()

        if(DEBUG):
            print("* Changing state to off")
    
    ##
    ## processTempStateButton - Utility method used to send events to the 
    ## state machine. This is triggered by the button_pressed event
    ## handler for our first button
    ##
    def processTempStateButton(self):
        if(DEBUG):
            print("Cycling Temperature State")

        self.cycle()

    ##
    ## processTempIncButton - Utility method used to update the 
    ## setPoint for the temperature. This will increase the setPoint
    ## by a single degree. This is triggered by the button_pressed event
    ## handler for our second button
    ##
    def processTempIncButton(self):
        if(DEBUG):
            print("Increasing Set Point")

        self.setPoint += 1
        self.updateLights()

    ##
    ## processTempDecButton - Utility method used to update the 
    ## setPoint for the temperature. This will decrease the setPoint
    ## by a single degree. This is triggered by the button_pressed event
    ## handler for our third button
    ##
    def processTempDecButton(self):
        if(DEBUG):
            print("Decreasing Set Point")

        self.setPoint -= 1
        self.updateLights()

    ##
    ## updateLights - Utility method to update the LED indicators on the 
    ## Thermostat
    ##
    def updateLights(self):
        ## Make sure we are comparing temperatires in the correct scale
        temp = floor(self.getFahrenheit())
        redLight.off()
        blueLight.off()
    
        ## Verify values for debug purposes
        if(DEBUG):
            print(f"State: {self.current_state.id}")
            print(f"SetPoint: {self.setPoint}")
            print(f"Temp: {temp}")

        # Determine visual identifiers
        if self.current_state == self.heat:
            if temp < self.setPoint:
                redLight.pulse()
            else:
                redLight.on()
        elif self.current_state == self.cool:
            if temp > self.setPoint:
                blueLight.pulse()
            else:
                blueLight.on()

    ##
    ## run - kickoff the display management functionality of the thermostat
    ##
    def run(self):
        myThread = Thread(target=self.manageMyDisplay)
        myThread.start()

    ##
    ## Get the temperature in Fahrenheit
    ##
    def getFahrenheit(self):
        t = thSensor.temperature
        return (((9/5) * t) + 32)
    
    ##
    ##  Configure output string for the Thermostat Server
    ##
    def setupSerialOutput(self):
        temp = floor(self.getFahrenheit())
        output = f"{self.current_state.id},{temp},{self.setPoint}\n"
        
        return output
    
    ## Continue display output
    endDisplay = False

    ##
    ##  This function is designed to manage the LCD Display
    ##
    def manageMyDisplay(self):
        counter = 1
        altCounter = 1
        while not self.endDisplay:
            ## Only display if the DEBUG flag is set
            if(DEBUG):
                print("Processing Display Info...")
    
            ## Grab the current time        
            current_time = datetime.now()
    
            ## Setup display line 1
            lcd_line_1 = current_time.strftime("%m/%d/%y %H:%M\n")
    
            ## Setup Display Line 2
            if(altCounter < 6):
                temp = floor(self.getFahrenheit())
                lcd_line_2 = f"Temp: {temp}F"
    
                altCounter = altCounter + 1
            else:
                lcd_line_2 = f"{self.current_state.id.upper()} Set:{self.setPoint}F"
    
                altCounter = altCounter + 1
                if(altCounter >= 11):
                    # Run the routine to update the lights every 10 seconds
                    # to keep operations smooth
                    self.updateLights()
                    altCounter = 1
    
            ## Update Display
            screen.updateScreen(lcd_line_1 + lcd_line_2)
    
            ## Update server every 30 seconds
            if(DEBUG):
               print(f"Counter: {counter}")
            if((counter % 30) == 0):
                ser.write(self.setupSerialOutput().encode("utf-8"))

                counter = 1
            else:
                counter = counter + 1
            sleep(1)

        ## Cleanup display
        screen.cleanupDisplay()

    ## End class TemperatureMachine definition


##
## Setup our State Machine
##
tsm = TemperatureMachine()
screen.machine_ref = tsm
tsm.run()


##
## Configure our button on GPIO 24 to execute
## the method to cycle the thermostat when pressed.
##
stateButton = Button(24, bounce_time=0.1)
stateButton.when_pressed = tsm.processTempStateButton

##
## Configure our button on GPIO 25 to increase the setpoint
## by a degree on short press, and decrease the setpoint by
## a degree when held (>= 0.6s).
##
tempButton = Button(25, bounce_time=0.1, hold_time=0.6, hold_repeat=True)
tempButtonState = {"was_held": False}

def on_temp_held():
    tempButtonState["was_held"] = True
    tsm.processTempDecButton()

def on_temp_released():
    if not tempButtonState["was_held"]:
        tsm.processTempIncButton()
    tempButtonState["was_held"] = False

tempButton.when_held = on_temp_held
tempButton.when_released = on_temp_released

##
## Setup loop variable
##
repeat = True

##
## Repeat until the user creates a keyboard interrupt (CTRL-C)
##
while repeat:
    try:
        ## wait
        sleep(30)

    except KeyboardInterrupt:
        ## Catch the keyboard interrupt (CTRL-C) and exit cleanly
        ## we do not need to manually clean up the GPIO pins, the 
        ## gpiozero library handles that process.
        print("Cleaning up. Exiting...")

        ## Stop the loop
        repeat = False
        
        ## Close down the display
        tsm.endDisplay = True
        sleep(1)