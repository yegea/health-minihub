/*
 * ESP32-WROOM-32 + DFRobot SEN0528 AHT20: oda sicakligi ve nem.
 * Bu dosya Arduino/C++ kodudur; ESP32'ye yuklenir.
 * Python kismi bilgisayarda environment_sensor.py dosyasinda calisir.
 *
 * Kutuphane: DFRobot_AHT20 (Arduino Library Manager).
 * Pinler, genel ESP32-WROOM gelistirme karti icin GPIO numaralaridir.
 * AHT20 + -> 3V3, - -> GND, D/SDA -> GPIO21, C/SCL -> GPIO22.
 * Kart uzerindeki etiketleri dogrula; fiziksel pin sirasi olarak sayma.
 *
 * Seri veri: AHT20,22.60,48.30\n
 * Ilk sayi C derece, ikinci sayi yuzde bagil nemdir.
 * '#' ile baslayan satirlar durum/hata metnidir, olcum degildir.
 */

#include <Arduino.h>
#include <Wire.h>
#include <DFRobot_AHT20.h>

constexpr int SDA_PIN = 21;
constexpr int SCL_PIN = 22;
constexpr unsigned long SAMPLE_INTERVAL_MS = 8000;

DFRobot_AHT20 aht20;

void setup() {
  Serial.begin(115200);
  delay(1000);

  // Kutuphanenin begin() fonksiyonu I2C'yi baslatir.
  // Bu nedenle pin secimini ondan once yapiyoruz.
  if (!Wire.setPins(SDA_PIN, SCL_PIN)) {
    Serial.println("# ERROR: I2C pin configuration failed.");
    while (true) {
      delay(1000);
    }
  }

  uint8_t status;
  while ((status = aht20.begin()) != 0) {
    Serial.print("# AHT20 initialization failed. Status: ");
    Serial.println(status);
    Serial.println("# Check 3V3, GND, SDA and SCL. Retrying...");
    delay(2000);
  }
  Serial.println("# AHT20 ready. Format: AHT20,temperature_C,humidity_pct");
}

void loop() {
  // true: CRC ile veri butunlugunu kontrol et.
  if (aht20.startMeasurementReady(true)) {
    // Ham sensor sayilarini C ve %RH'ye kutuphane cevirir.
    const float temperature = aht20.getTemperature_C();
    const float humidity = aht20.getHumidity_RH();

    // Hatali, NaN veya sonsuz degerleri olcum olarak gonderme.
    if (temperature >= -40.0f && temperature <= 85.0f &&
        humidity >= 0.0f && humidity <= 100.0f) {
      Serial.print("AHT20,");
      Serial.print(temperature, 2);
      Serial.print(",");
      Serial.println(humidity, 2);
    } else {
      Serial.println("# ERROR: AHT20 returned an invalid value; no sample sent.");
    }
  } else {
    Serial.println("# ERROR: AHT20 measurement failed; no sample sent.");
  }
  delay(SAMPLE_INTERVAL_MS);
}
