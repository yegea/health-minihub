// Health Hub: ESP32 + AHT20 + DFRobot SEN0518.
// Uses the SEN0518 module's I2C protocol; not intended for bare MAX30102 boards.
// Protocol reference: https://github.com/DFRobot/DFRobot_BloodOxygen_S
#include <Wire.h>
#include <DFRobot_AHT20.h>
#include <math.h>

constexpr uint8_t AHT_ADDRESS = 0x38;
constexpr uint8_t MAX_ADDRESS = 0x57;
constexpr unsigned long POLL_INTERVAL = 4000;
constexpr unsigned long RETRY_INTERVAL = 5000;

DFRobot_AHT20 aht20;
bool wireReady = false;
bool ahtReady = false;
bool maxStarted = false;
unsigned long lastPoll = 0;
unsigned long lastRetry = 0;

uint8_t probeAddress(uint8_t address) {
  Wire.beginTransmission(address);
  return Wire.endTransmission();
}

// Check the requested byte count on every read. Discard incomplete packets.
bool readMaxBytes(uint8_t reg, uint8_t *destination, uint8_t count) {
  Wire.beginTransmission(MAX_ADDRESS);
  Wire.write(reg);
  if (Wire.endTransmission() != 0) return false;

  size_t received = Wire.requestFrom(MAX_ADDRESS, count);
  if (received != count) {
    while (Wire.available()) Wire.read();
    return false;
  }
  for (uint8_t index = 0; index < count; ++index) {
    if (!Wire.available()) return false;
    destination[index] = static_cast<uint8_t>(Wire.read());
  }
  return true;
}

void startAht() {
  uint8_t result = probeAddress(AHT_ADDRESS);
  Serial.print("AHT20 [0x38] I2C result: ");
  Serial.println(result);
  if (result != 0) return;

  Serial.println("Initializing AHT20...");
  Serial.flush();
  uint8_t status = aht20.begin();
  ahtReady = (status == 0);
  Serial.print("AHT20 initialization result: ");
  Serial.println(status);
}

void startMax() {
  uint8_t result = probeAddress(MAX_ADDRESS);
  if (result != 0) {
    Serial.print("MAX [0x57] NO RESPONSE | I2C error code: ");
    Serial.println(result);
    Serial.println("Set the MAX switch to I2C: D/T -> 21, C/R -> 22, VCC -> 3V3, GND -> GND.");
    return;
  }
  Serial.println("MAX [0x57] RESPONSE RECEIVED.");

  // SEN0518: write 0x00, 0x01 to register 0x20 to start collecting measurements.
  Wire.beginTransmission(MAX_ADDRESS);
  Wire.write(static_cast<uint8_t>(0x20));
  Wire.write(static_cast<uint8_t>(0x00));
  Wire.write(static_cast<uint8_t>(0x01));
  result = Wire.endTransmission();
  if (result != 0) {
    Serial.print("MAX start-measurement command failed: ");
    Serial.println(result);
    return;
  }
  maxStarted = true;
  Serial.println("SEN0518 measurement command sent. Place your finger gently and keep it still.");
}

void printAhtReading() {
  if (!ahtReady) {
    Serial.println("AHT20: not ready yet.");
    return;
  }
  if (probeAddress(AHT_ADDRESS) != 0) {
    ahtReady = false;
    Serial.println("AHT20: I2C connection lost.");
    return;
  }
  if (!aht20.startMeasurementReady(true)) {
    Serial.println("AHT20: could not read this measurement.");
    return;
  }
  float temperature = aht20.getTemperature_C();
  float humidity = aht20.getHumidity_RH();
  if (!isfinite(temperature) || !isfinite(humidity) ||
      temperature < -40 || temperature > 85 || humidity < 0 || humidity > 100) {
    Serial.println("AHT20: unexpected measurement data.");
    return;
  }
  Serial.print("AHT20 | Temperature: ");
  Serial.print(temperature, 2);
  Serial.print(" C | Humidity: ");
  Serial.print(humidity, 2);
  Serial.println(" %RH");
}

void printMaxReading() {
  if (!maxStarted) {
    Serial.println("MAX: waiting for connection / initialization.");
    return;
  }
  uint8_t packet[8] = {};
  if (!readMaxBytes(0x0C, packet, sizeof(packet))) {
    maxStarted = false;
    Serial.println("MAX: could not read the data packet; will retry the connection.");
    return;
  }

  // SEN0518 packet: SpO2 is byte 0; heart rate is bytes 2..5 (most significant byte first).
  uint8_t oxygenPercent = packet[0];
  uint32_t heartRateBpm = 0;
  for (uint8_t index = 2; index < 6; ++index) {
    heartRateBpm = (heartRateBpm << 8) | packet[index];
  }
  if (oxygenPercent == 0 || heartRateBpm == 0) {
    Serial.println("MAX: I2C packet received; measurement not ready yet. Keep your finger still.");
    return;
  }
  if (oxygenPercent > 100 || heartRateBpm == 0xFFFFFFFFUL) {
    Serial.println("MAX: unexpected packet; check the SEN0518 model and I2C mode.");
    return;
  }
  Serial.print("MAX MODULE DATA | Heart rate: ");
  Serial.print(heartRateBpm);
  Serial.print(" BPM | SpO2: ");
  Serial.print(oxygenPercent);
  Serial.println(" %");
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\nHEALTH HUB SEN0518 V2");
  Serial.println("SDA=21 | SCL=22 | I2C=100000 | Serial=115200");
  Serial.flush();

  wireReady = Wire.begin(21, 22, 100000);
  Wire.setTimeOut(50);
  if (!wireReady) {
    Serial.println("ESP32: could not initialize I2C.");
    return;
  }
  // Show the MAX module's I2C response first, then initialize both sensors.
  startMax();
  startAht();
  lastPoll = millis();
  lastRetry = lastPoll;
}

void loop() {
  if (!wireReady) {
    Serial.println("I2C not ready. Check the GPIO21/GPIO22 pin configuration.");
    delay(2000);
    return;
  }
  unsigned long now = millis();
  if (now - lastRetry >= RETRY_INTERVAL) {
    lastRetry = now;
    if (!maxStarted) startMax();
    if (!ahtReady) startAht();
  }
  if (now - lastPoll >= POLL_INTERVAL) {
    lastPoll = now;
    printAhtReading();
    printMaxReading();
    Serial.println();
  }
  delay(1);
}
