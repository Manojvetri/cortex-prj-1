#include <DHT.h>

#define DHTPIN 4
#define DHTTYPE DHT22

#define RELAY_PIN 26
#define LED_PIN 27

DHT dht(DHTPIN, DHTTYPE);

void setup() {

  Serial.begin(115200);

  dht.begin();

  pinMode(RELAY_PIN, OUTPUT);
  pinMode(LED_PIN, OUTPUT);

  digitalWrite(RELAY_PIN, LOW);
  digitalWrite(LED_PIN, LOW);

  Serial.println("AgriSense AI Simulation Started");
}

void loop() {

  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  Serial.println("------------");

  Serial.print("Temperature: ");
  Serial.print(temperature);
  Serial.println(" °C");

  Serial.print("Humidity: ");
  Serial.print(humidity);
  Serial.println(" %");

  // Irrigation / Cooling Logic

  if (temperature > 30) {

    digitalWrite(RELAY_PIN, HIGH);
    digitalWrite(LED_PIN, HIGH);

    Serial.println("Relay ON");
    Serial.println("LED ON");

  } else {

    digitalWrite(RELAY_PIN, LOW);
    digitalWrite(LED_PIN, LOW);

    Serial.println("Relay OFF");
    Serial.println("LED OFF");
  }

  delay(2000);
}