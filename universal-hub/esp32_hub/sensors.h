#pragma once
// Enable only modules actually connected. All USE_* switches intentionally default to 0. Power off before changing wiring.
// DHT11: change DHT_KIND to DHT11. All pins are ESP32 GPIO (classic ESP32).
#define USE_DHT 0
#define USE_IR 0
#define USE_FLAME 0
#define USE_PIR 0
#define USE_RAIN_DO 0
#define USE_VIBRATION 0
#define USE_ULTRASONIC 0
#define USE_GAS 0
#define USE_SOIL 0
#define USE_RAIN_AO 0
#define USE_LIGHT 0
#define USE_CURRENT 0
#define USE_LED1 0
#define USE_LED2 0
#define USE_RELAY 0
#define USE_SERVO 0
#define USE_GAS_DO 0
#define DHT_KIND DHT22
constexpr int PIN_DHT=4,PIN_IR=27,PIN_FLAME=26,PIN_PIR=39,PIN_RAIN_DO=13,PIN_VIBRATION=14;
constexpr int PIN_TRIG=16,PIN_ECHO=17,PIN_LED1=18,PIN_LED2=19,PIN_RELAY=23;
constexpr int PIN_SERVO=25,PIN_GAS_DO=21;
constexpr int PIN_GAS=34,PIN_SOIL=35,PIN_RAIN_AO=32,PIN_LIGHT=33,PIN_CURRENT=36;
constexpr bool IR_ACTIVE_LOW=false,FLAME_ACTIVE_LOW=false,RELAY_ACTIVE_LOW=true,GAS_ACTIVE_LOW=true;
// GPIO21 reserved for optional gas DO; cannot use that pin for I2C simultaneously. ADC1 pins used with Wi-Fi.
// GPIO34/35/36/39 are input-only; PIR GPIO39 needs an external pull resistor if required. Never connect 5V outputs directly.
