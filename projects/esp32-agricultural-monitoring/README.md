# ESP32 Agricultural Monitoring

A Wokwi simulation that reads temperature and humidity from a DHT22 and switches an irrigation relay and indicator LED when the temperature exceeds 30 °C.

## Run the simulation

1. Create an ESP32 project in Wokwi and copy in `sketch.ino`, `diagram.json`, and `libraries.txt`.
2. Start the simulation and open the serial monitor at 115200 baud.
3. Raise the DHT22 temperature above 30 °C and watch for the relay and indicator to turn on. Set it to 30 °C or lower to turn them off.

This source snapshot includes the ESP32 simulation and serial output. The separate OLED and mobile dashboard mentioned in the résumé require their own source files.
