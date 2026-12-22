// ESP32 + AHT20 (0x38) + DFRobot SEN0518 (0x57)
// This sketch checks I2C acknowledgements without requesting measurements.
#include <Wire.h>

void checkAddress(uint8_t address, const char *name) {
  Wire.beginTransmission(address);
  uint8_t result = Wire.endTransmission();

  Serial.print(name);
  Serial.print(" [0x");
  Serial.print(address, HEX);
  Serial.print("] : ");

  if (result == 0) {
    Serial.println("RESPONSE RECEIVED");
  } else {
    Serial.print("NO RESPONSE | I2C error code: ");
    Serial.println(result);
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\nI2C CONNECTION TEST | SDA=21, SCL=22");
  Serial.flush();

  if (!Wire.begin(21, 22)) {
    while (true) {
      Serial.println("ESP32 I2C initialization failed.");
      delay(2000);
    }
  }
  Wire.setClock(100000);
  Wire.setTimeOut(50);
}

void loop() {
  checkAddress(0x38, "AHT20");
  checkAddress(0x57, "SEN0518 / MAX30102");
  Serial.println();
  delay(2000);
}
