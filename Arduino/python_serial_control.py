"""
Python Serial Controller for Arduino (LED & Buzzer)
Requirements: pip install pyserial
"""

import time
import serial
import serial.tools.list_ports

def find_arduino_port():
    """Automatically detect connected Arduino COM port."""
    ports = list(serial.tools.list_ports.comports())
    for port in ports:
        if "Arduino" in port.description or "CH340" in port.description or "FT232" in port.description:
            return port.device
    if ports:
        return ports[0].device  # Return first available port if exact Arduino name isn't found
    return None

def main():
    print("==========================================")
    print("   Arduino LED & Buzzer Serial Controller ")
    print("==========================================")
    
    port_name = find_arduino_port()
    if not port_name:
        port_name = input("Arduino Port မတွေ့ပါ။ COM Port အမည် ရိုက်ထည့်ပါ (ဥပမာ- COM3): ").strip()
    else:
        print(f"Arduino ကို Port: {port_name} မှာ တွေ့ရှိပါသည်။")
        user_input = input(f"Port {port_name} ကို သုံးမည်လား? (Y/n, သို့မဟုတ် COM Port ပြောင်းရန်): ").strip()
        if user_input.lower() == 'n' or user_input.startswith("COM"):
            if user_input.startswith("COM"):
                port_name = user_input
            else:
                port_name = input("COM Port အမည် ရိုက်ထည့်ပါ (ဥပမာ- COM3): ").strip()

    baud_rate = 9600
    
    try:
        # Serial connection စတင်ခြင်း
        ser = serial.Serial(port_name, baud_rate, timeout=1)
        print(f"\n{port_name} သို့ ချိတ်ဆက်နေသည်... (Arduino Reset ဖြစ်ရန် 2 စက္ကန့် စောင့်ပါ)")
        time.sleep(2)  # Wait for Arduino to reset after serial connection
        
        # Arduino မှ စတင်ပေးပို့သော Message ကို ဖတ်ခြင်း
        if ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"[Arduino]: {response}")

        print("\n--- ထိန်းချုပ်ရန် ခလုတ်များ ---")
        print("1 : LED ON (မီးလင်းရန်)")
        print("0 : LED OFF (မီးငြိမ်းရန်)")
        print("2 : Buzzer ON (အသံမြည်ရန်)")
        print("3 : Buzzer OFF (အသံပိတ်ရန်)")
        print("4 : Buzzer Beep (တစ်ချက် မြည်ရန်)")
        print("5 : LED & Buzzer နှစ်ခုလုံး ON")
        print("6 : LED & Buzzer နှစ်ခုလုံး OFF")
        print("q : ထွက်ရန် (Quit)")
        print("-------------------------------")

        while True:
            cmd = input("\nCommand ရိုက်ထည့်ပါ (0-6 သို့မဟုတ် q): ").strip()
            
            if cmd.lower() == 'q':
                print("Exit ပြုလုပ်နေသည်...")
                break
                
            if cmd in ['0', '1', '2', '3', '4', '5', '6']:
                # Serial မှတစ်ဆင့် Arduino သို့ စာပို့ခြင်း
                ser.write(cmd.encode('utf-8'))
                time.sleep(0.1)
                
                # Arduino မ် ပြန်လည်ပေးပို့သော အကြောင်းပြန်စာကို ဖတ်ခြင်း
                if ser.in_waiting > 0:
                    reply = ser.readline().decode('utf-8', errors='ignore').strip()
                    print(f"[Arduino Response]: {reply}")
            else:
                print("မှားယွင်းသော command ဖြစ်ပါသည်။ (0, 1, 2, 3, 4, 5, 6 သို့မဟုတ် q ရိုက်ပါ)")

        ser.close()
        print("Serial Connection ကို ပိတ်လိုက်ပါပြီ။")

    except serial.SerialException as e:
        print(f"\n[Error] Serial Port ကို ဖွင့်၍မရပါ။ ({e})")
        print("ကျေးဇူးပြု၍ Arduino ဘုတ် ချိတ်ဆက်ထားခြင်း ရှိ/မရှိ နှင့် COM Port မှန်/မမှန် စစ်ဆေးပါ။")

if __name__ == "__main__":
    main()
