#include <Adafruit_NeoPixel.h>

#define LED_PIN 18
#define LED_COUNT 200

Adafruit_NeoPixel strip(LED_COUNT, LED_PIN, NEO_GRB + NEO_KHZ800);

void setup() {
  Serial.begin(115200);

  strip.begin();
  strip.show();
}

void loop() {
  if (Serial.available()) {
    int r = Serial.parseInt();
    int g = Serial.parseInt();
    int b = Serial.parseInt();
    int brightness = Serial.parseInt();

    strip.setBrightness(brightness);

    for (int i = 0; i < LED_COUNT; i++) {
      strip.setPixelColor(i, strip.Color(r, g, b));
    }

    strip.show();
  }
}