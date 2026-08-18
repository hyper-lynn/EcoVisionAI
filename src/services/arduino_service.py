import serial
import serial.tools.list_ports
import time

class ArduinoService:
    def __init__(self):
        self.ser = None
        self.port = ""
        self.connected = False

    def get_available_ports(self):
        ports = list(serial.tools.list_ports.comports())
        return [port.device for port in ports]

    def connect(self, port: str):
        try:
            if self.ser and self.ser.is_open:
                self.ser.close()
            self.ser = serial.Serial(port, 9600, timeout=1)
            self.port = port
            time.sleep(2) # Wait for auto-reset
            self.connected = True
            return True
        except Exception as e:
            print(f"Failed to connect to Arduino on {port}: {e}")
            self.connected = False
            return False

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.connected = False
        self.port = ""

    def send_command(self, cmd: str):
        if self.connected and self.ser and self.ser.is_open:
            try:
                self.ser.write(cmd.encode('utf-8'))
                return True
            except Exception as e:
                print(f"Failed to send command to Arduino: {e}")
                self.connected = False
        return False
        
    def trigger_litter_alert(self):
        # According to README, 4 is Buzzer Beep, 5 is Both ON. 
        # Beep is good for an alert. Let's send '4' (Buzzer Beep) and '1' (LED ON)? 
        # Actually 4 is just 300ms beep. Let's send '5' (Both ON) wait 1s and '6' (Both OFF),
        # Or just '4' which is beep, and then maybe '1' for LED.
        # But `send_command` is non-blocking here, so maybe just send '4' (Beep) or '5' then sleep.
        # To avoid blocking the UI, we can run it in a thread or asyncio task if needed,
        # but 4 is already a single beep handled by Arduino.
        # Wait, if we send '5', we must send '6' to turn it off. '4' auto turns off.
        self.send_command('4') # Buzzer beep
        # Let's also turn on LED for 1 second by sending 1 then 0. 
        # To not block, let's just use '4' which is a single Beep, or we can add a method.
        # "အမှိုက်ပစ်ရင် ဘယ် serial ပို့မလဲထားမယ်" means send serial command when littering.
