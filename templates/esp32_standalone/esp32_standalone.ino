#include <Arduino.h>
#include <DHT.h>
constexpr int DHT_PIN=4, IR_PIN=27, FLAME_PIN=26, RED=18, BLUE=19;
constexpr bool IR_ACTIVE_HIGH=true, FLAME_ACTIVE_HIGH=true;
DHT dht(DHT_PIN,DHT22);
void setup(){
  Serial.begin(115200); dht.begin();
  pinMode(IR_PIN,INPUT); pinMode(FLAME_PIN,INPUT);
  pinMode(RED,OUTPUT); pinMode(BLUE,OUTPUT);
}
void loop(){
  bool ir=digitalRead(IR_PIN)==IR_ACTIVE_HIGH;
  bool flame=digitalRead(FLAME_PIN)==FLAME_ACTIVE_HIGH;
  digitalWrite(RED,flame); digitalWrite(BLUE,ir);
  float t=dht.readTemperature(),h=dht.readHumidity();
  if(isnan(t)||isnan(h)) Serial.println("DHT read failed");
  else Serial.printf("Temperature %.1f C | humidity %.1f %% | IR %d | flame %d\n",t,h,ir,flame);
  delay(3000);
}
