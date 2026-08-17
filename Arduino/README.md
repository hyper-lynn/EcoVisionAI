# 🤖 Arduino Serial Control Documentation (LED & Buzzer)

Python အပလီကေးရှင်းမှတစ်ဆင့် Serial (UART) Communication ကို အသုံးပြု၍ Arduino ဘုတ်တွင် ချိတ်ဆက်ထားသော **LED** နှင့် **Buzzer** တို့အား ထိန်းချုပ်သည့် စနစ်အတွက် အသေးစိတ် လမ်းညွှန်ချက် ဖြစ်ပါသည်။

---

## 📋 မာတိကာ (Table of Contents)
1. [စနစ် ဗိသုကာ (System Architecture)](#1-စနစ်-ဗိသုကာ-system-architecture)
2. [လိုအပ်သော ပစ္စည်းများ (Hardware Requirements)](#2-လိုအပ်သော-ပစ္စည်းများ-hardware-requirements)
3. [Circuit Wiring ချိတ်ဆက်ပုံ](#3-circuit-wiring-ချိတ်ဆက်ပုံ)
4. [Serial Communication Protocol Specification](#4-serial-communication-protocol-specification)
5. [ဖိုင်များဖွဲ့စည်းပုံ (Files Directory)](#5-ဖိုင်များဖွဲ့စည်းပုံ-files-directory)
6. [စတင်အသုံးပြုနည်း (Step-by-Step Setup Guide)](#6-စတင်အသုံးပြုနည်း-step-by-step-setup-guide)
7. [ပြဿနာများ ဖြေရှင်းခြင်း (Troubleshooting Guide)](#7-ပြဿနာများ-ဖြေရှင်းခြင်း-troubleshooting-guide)

---

## 1. 🏗️ စနစ် ဗိသုကာ (System Architecture)

```mermaid
graph LR
    A[Python Controller<br/>python_serial_control.py] -- "Serial Data (USB / COM Port)<br/>9600 Baud Rate" --> B[Arduino Board<br/>Arduino.ino]
    B -- "Pin 13 (Digital Output)" --> C[LED Indicator]
    B -- "Pin 8 (Digital Output)" --> D[Active Buzzer]
    B -- "ACK Response" --> A
```

- **PC / Laptop**: Python Script မှတစ်ဆင့် Serial Command (Character) များကို USB COM Port သို့ ပေးပို့သည်။
- **Arduino**: Received Bytes များကို ဖတ်ရှုပြီး တိုက်ရိုက် သက်ဆိုင်ရာ GPIO Pin (Pin 13 & Pin 8) များကို High / Low ပြောင်းလဲပေးသည်။

---

## 2. 🧰 လိုအပ်သော ပစ္စည်းများ (Hardware Requirements)

| စဉ် | ပစ္စည်းအမည် | အရေအတွက် | မှတ်ချက် |
| :---: | :--- | :---: | :--- |
| ၁ | Arduino Board (Uno / Nano / Mega) | ၁ ခု | Standard USB Cable ပါဝင်ရမည် |
| ၂ | LED (Red / Green / Yellow) | ၁ ခု | 5V or 3.3V Standard LED |
| ၃ | 220Ω - 330Ω Resistor | ၁ ခု | LED မီးကျွမ်းခြင်းမှ ကာကွယ်ရန် |
| ၄ | Active Buzzer | ၁ ခု | 5V Active Buzzer Module |
| ၅ | Breadboard & Jumper Wires | ၁ တွဲ | Male-to-Male Wires |

---

## 3. 🔌 Circuit Wiring ချိတ်ဆက်ပုံ

### 📍 Pin Assignment Table

| Component | Component Pin | Arduino Pin | Connection Description |
| :--- | :--- | :--- | :--- |
| **LED** | Anode (+) Long Leg | **Digital Pin 13** | 220Ω Resistor ဖြင့် Pin 13 သို့ ချိတ်ပါ |
| | Cathode (-) Short Leg | **GND** | Arduino Ground Pin သို့ ချိတ်ပါ |
| **Active Buzzer** | Positive (+) Pin | **Digital Pin 8** | Arduino Pin 8 သို့ ချိတ်ပါ |
| | Negative (-) / GND Pin | **GND** | Arduino Ground Pin သို့ ချိတ်ပါ |

### 🎨 ASCII Circuit Schematic Diagram

```text
       +------------------------------------+
       |            ARDUINO UNO             |
       |                                    |
       |  [Pin 13] --------[220Ω]----( + )  |
       |                              LED   |
       |  [ GND  ] ------------------( - )  |
       |                                    |
       |  [Pin  8] ------------------( + )  |
       |                            BUZZER  |
       |  [ GND  ] ------------------( - )  |
       +------------------------------------+
```

---

## 4. 📡 Serial Communication Protocol Specification

- **Baud Rate**: `9600 bps`
- **Data Bits**: `8`
- **Parity**: `None`
- **Stop Bits**: `1`

### 📥 Command Set & Responses

| Command (Char) | ပြုလုပ်မည့် လုပ်ဆောင်ချက် | Arduino Response (ACK) |
| :---: | :--- | :--- |
| `1` | LED ကို မီးလင်းစေမည် (HIGH) | `ACK: LED ON` |
| `0` | LED ကို မီးငြိမ်းစေမည် (LOW) | `ACK: LED OFF` |
| `2` | Buzzer ကို အသံမြည်စေမည် (HIGH) | `ACK: BUZZER ON` |
| `3` | Buzzer ကို အသံပိတ်မည် (LOW) | `ACK: BUZZER OFF` |
| `4` | Buzzer ကို 300ms တစ်ချက် Beep မြည်စေမည် | `ACK: BUZZER BEEP` |
| `5` | LED နှင့် Buzzer နှစ်ခုလုံး ဖွင့်မည် | `ACK: BOTH ON` |
| `6` | LED နှင့် Buzzer နှစ်ခုလုံး ပိတ်မည် | `ACK: BOTH OFF` |

---

## 5. 📁 ဖိုင်များဖွဲ့စည်းပုံ (Files Directory)

- [`Arduino.ino`](file:///e:/EcoVisionPro/Arduino/Arduino.ino) - Arduino Sketch C++ Code
- [`python_serial_control.py`](file:///e:/EcoVisionPro/Arduino/python_serial_control.py) - Python Command-line Interface (CLI) Controller
- [`README.md`](file:///e:/EcoVisionPro/Arduino/README.md) - ပရောဂျက် လမ်းညွှန် Documentation

---

## 6. 🚀 စတင်အသုံးပြုနည်း (Step-by-Step Setup Guide)

### အဆင့် (၁) - Arduino ဘုတ်သို့ Code တင်ခြင်း
1. [Arduino.ino](file:///e:/EcoVisionPro/Arduino/Arduino.ino) ဖိုင်ကို Arduino IDE ဖြင့် ဖွင့်ပါ။
2. USB ကြိုးဖြင့် Arduino ကို ကွန်ပျူတာနှင့် ချိတ်ဆက်ပါ။
3. **Tools** -> **Board** -> **Arduino Uno** (သို့မဟုတ် မိမိသုံးသော ဘုတ်) ကို ရွေးပါ။
4. **Tools** -> **Port** -> မိမိ Arduino ၏ **COM Port** (ဥပမာ- `COM3`, `COM4`) ကို ရွေးပါ။
5. **Upload** (➡️ ခလုတ်) ကို နှိပ်ပါ။

> ⚠️ **သတိပြုရန်**: Upload လုပ်ပြီးပါက Arduino IDE ၏ **Serial Monitor ကို ပိတ်ထားပေးပါ** (Python မှ Serial Port ကို သုံးနိုင်ရန်ဖြစ်ပါသည်)။

### အဆင့် (၂) - Python အပါတ်ဝန်းကျင် ပြင်ဆင်ခြင်း
1. Terminal / Command Prompt ကို ဖွင့်ပါ။
2. `pyserial` library ကို Install ပြုလုပ်ပါ:
   ```bash
   pip install pyserial
   ```

### အဆင့် (၃) - Python Control Program စတင် Run ခြင်း
```bash
python Arduino/python_serial_control.py
```

---

## 7. 🛠️ ပြဿနာများ ဖြေရှင်းခြင်း (Troubleshooting Guide)

### ❓ ပြဿနာ (၁): `PermissionError: Could not open port 'COMx'`
- **အကြောင်းရင်း**: အခြား Software တစ်ခုခု (ဥပမာ- Arduino IDE Serial Monitor) မှ ထို COM Port ကို အသုံးပြုနေသောကြောင့် ဖြစ်ပါသည်။
- **ဖြေရှင်းနည်း**: Arduino IDE ၏ Serial Monitor ကို ပိတ်ပါ။ သို့မဟုတ် အခြား Serial software များ ပိတ်လိုက်ပါ။

### ❓ ပြဿနာ (၂): `Buzzer တောက်လျှောက် မြည်နေခြင်း`
- **အကြောင်းရင်း**: Active Buzzer ၏ Signal Pin သည် LOW မဖြစ်ဘဲ HIGH ဖြစ်နေခြင်း သို့မဟုတ် Passive Buzzer ဖြစ်နေခြင်း။
- **ဖြေရှင်းနည်း**: Python terminal မှ `3` သို့မဟုတ် `6` ရိုက်ထည့်၍ Off ပြုလုပ်ပါ။

### ❓ ပြဿနာ (၃): `Serial Response ပြန်မလာခြင်း / အလုပ်မလုပ်ခြင်း`
- **အကြောင်းရင်း**: Baud Rate မကိုက်ညီခြင်း သို့မဟုတ် Arduino Reset စောင့်ချိန် မလုံလောက်ခြင်း။
- **ဖြေရှင်းနည်း**: Python code ထဲတွင် `Baud Rate = 9600` မှန်/မမှန် စစ်ဆေးပါ။ Arduino Serial ချိတ်ပြီးပါက 2 စက္ကန့်ခန့် Auto-reset စောင့်ပေးရန် လိုအပ်ပါသည်။
