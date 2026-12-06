# ESP32 Agricultural Monitoring

This Wokwi project builds on the original ESP32 sketch and wiring diagram. It reads temperature and humidity from a DHT22, drives the SSD1306 OLED, and turns on the simulated relay and LED above 30 °C. The responsive web dashboard displays the readings and offers automatic, on and off modes. Manual overrides expire after 60 seconds and a failed temperature reading leaves the relay off. This is a simulator project with no pump connected.

1. Copy `sketch.ino`, `diagram.json`, and `libraries.txt` into an ESP32 project on Wokwi.
2. Start the simulation. Change the DHT22 temperature and verify the OLED, serial output and relay indicator. Readings update every two seconds.
3. To use the dashboard, configure the [Wokwi private gateway](https://docs.wokwi.com/guides/esp32-wifi#the-private-gateway), enable it for the project, and open `http://localhost:9080/`. Test manual mode by choosing Off while the temperature is above 30 °C, then choose Auto or wait for the override to expire. Keep the demonstration dashboard local to the simulator.
