/*
  Arduino Serial Control for LED and Buzzer
  Receives serial input from Python program to control LED and Buzzer.
*/

// Pin Definitions
const int LED_PIN = 13;      // Built-in LED or external LED connected to Pin 13
const int BUZZER_PIN = 8;    // Active Buzzer connected to Pin 8

void setup() {
  // Initialize serial communication at 9600 baud rate
  Serial.begin(9600);
  
  // Set pin modes
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  
  // Initially turn off LED and Buzzer
  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);
  
  Serial.println("Arduino Ready. Waiting for commands from Python...");
}

void loop() {
  // Check if serial data is available
  if (Serial.available() > 0) {
    char command = Serial.read(); // Read single character command
    
    switch (command) {
      case '1': // Turn LED ON
        digitalWrite(LED_PIN, HIGH);
        Serial.println("ACK: LED ON");
        break;
        
      case '0': // Turn LED OFF
        digitalWrite(LED_PIN, LOW);
        Serial.println("ACK: LED OFF");
        break;
        
      case '2': // Turn BUZZER ON
        digitalWrite(BUZZER_PIN, HIGH);
        Serial.println("ACK: BUZZER ON");
        break;
        
      case '3': // Turn BUZZER OFF
        digitalWrite(BUZZER_PIN, LOW);
        Serial.println("ACK: BUZZER OFF");
        break;
        
      case '4': // Beep Buzzer once (short beep)
        digitalWrite(BUZZER_PIN, HIGH);
        delay(300);
        digitalWrite(BUZZER_PIN, LOW);
        Serial.println("ACK: BUZZER BEEP");
        break;
        
      case '5': // Turn BOTH LED and BUZZER ON
        digitalWrite(LED_PIN, HIGH);
        digitalWrite(BUZZER_PIN, HIGH);
        Serial.println("ACK: BOTH ON");
        break;
        
      case '6': // Turn BOTH OFF
        digitalWrite(LED_PIN, LOW);
        digitalWrite(BUZZER_PIN, LOW);
        Serial.println("ACK: BOTH OFF");
        break;
        
      default:
        // Ignore newline or carriage return characters
        if (command != '\r' && command != '\n') {
          Serial.print("ACK: Unknown Command '");
          Serial.print(command);
          Serial.println("'");
        }
        break;
    }
  }
}
