#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <DHT.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>
#include <esp_system.h>

constexpr int RelayPin = 26;
constexpr int LedPin = 27;
constexpr float Threshold = 30.0;
constexpr unsigned long SampleMs = 2000;
constexpr unsigned long OverrideMs = 60000;

DHT sensor(4, DHT22);
Adafruit_SSD1306 display(128, 64, &Wire, -1);
WebServer server(80);
String commandToken;
float temperature = NAN;
float humidity = NAN;
bool displayReady = false;
bool relayOn = false;
unsigned long sampledAt = 0;
unsigned long overrideAt = 0;
enum Mode { Auto, Off, On };
Mode mode = Auto;

void updateRelay() {
  if (mode != Auto && millis() - overrideAt >= OverrideMs) mode = Auto;
  relayOn = isfinite(temperature) && (mode == On || (mode == Auto && temperature > Threshold));
  digitalWrite(RelayPin, relayOn ? HIGH : LOW);
  digitalWrite(LedPin, relayOn ? HIGH : LOW);
}

void showReading() {
  String value = isfinite(temperature) ? String(temperature, 1) + " C" : "Sensor error";
  if (displayReady) {
    display.clearDisplay();
    display.setCursor(0, 0);
    display.println("AquaFarm Wokwi");
    display.println(value);
    if (isfinite(humidity)) {
      display.print(humidity, 1);
      display.println(" % RH");
    }
    display.print("Relay: ");
    display.println(relayOn ? "ON" : "OFF");
    display.display();
  }
  Serial.printf("%s | humidity %.1f%% | relay %s\n",
                value.c_str(), humidity, relayOn ? "ON" : "OFF");
}

void dashboard() {
  String page = F("<!doctype html><html lang=en><meta name=viewport content='width=device-width,initial-scale=1'>"
                  "<title>Agricultural monitoring</title><body style='font:1rem system-ui;max-width:34rem;margin:2rem auto;padding:0 1rem'>"
                  "<h1>Agricultural monitoring</h1><p>Temperature: ");
  page += isfinite(temperature) ? String(temperature, 1) + " &deg;C" : "Unavailable";
  page += F("</p><p>Humidity: ");
  page += isfinite(humidity) ? String(humidity, 1) + "%" : "Unavailable";
  page += F("</p><p>Relay: ");
  page += relayOn ? "ON" : "OFF";
  page += F("</p><p>Mode: ");
  page += mode == Auto ? "Automatic" : mode == On ? "Manual on" : "Manual off";
  page += F("</p><form action='/mode' method='post'><input type='hidden' name='token' value='");
  page += commandToken;
  page += F("'><button name='mode' value='auto'>Auto</button> "
            "<button name='mode' value='off'>Off</button> "
            "<button name='mode' value='on'>On</button></form>"
            "<p>Manual modes expire after 60 seconds.</p><p><a href='/'>Refresh readings</a></p></body></html>");
  server.sendHeader("Cache-Control", "no-store");
  server.sendHeader("X-Frame-Options", "DENY");
  server.send(200, "text/html; charset=utf-8", page);
}

void setMode() {
  if (server.arg("token") != commandToken) {
    server.send(403, "text/plain", "Refresh the dashboard before sending a command.");
    return;
  }
  String input = server.arg("mode");
  if (input == "auto") mode = Auto;
  else if (input == "off") mode = Off;
  else if (input == "on") mode = On;
  else {
    server.send(400, "text/plain", "Invalid mode.");
    return;
  }
  overrideAt = millis();
  updateRelay();
  showReading();
  server.sendHeader("Location", "/", true);
  server.send(303, "text/plain", "See dashboard.");
}

void setup() {
  Serial.begin(115200);
  pinMode(RelayPin, OUTPUT);
  pinMode(LedPin, OUTPUT);
  updateRelay();
  sensor.begin();

  Wire.begin(21, 22);
  displayReady = display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  if (displayReady) {
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
  }
  commandToken = String(esp_random(), HEX) + String(esp_random(), HEX);
  WiFi.mode(WIFI_STA);
  WiFi.begin("Wokwi-GUEST", "", 6);
  server.on("/", HTTP_GET, dashboard);
  server.on("/mode", HTTP_POST, setMode);
  server.begin();
}

void loop() {
  server.handleClient();
  unsigned long now = millis();
  if (now - sampledAt >= SampleMs) {
    sampledAt = now;
    temperature = sensor.readTemperature();
    humidity = sensor.readHumidity();
    updateRelay();
    showReading();
  }
  delay(5);
}
