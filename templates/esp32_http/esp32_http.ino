#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
#include "secrets.h"
constexpr int DHT_PIN=4, IR_PIN=27, FLAME_PIN=26, RED=18, BLUE=19;
constexpr bool IR_ACTIVE_HIGH=true, FLAME_ACTIVE_HIGH=true;
DHT dht(DHT_PIN,DHT22);
void setup(){
  Serial.begin(115200); dht.begin();
  pinMode(IR_PIN,INPUT); pinMode(FLAME_PIN,INPUT);
  pinMode(RED,OUTPUT); pinMode(BLUE,OUTPUT);
  WiFi.mode(WIFI_STA); WiFi.begin(WIFI_SSID,WIFI_PASSWORD);
}
void loop(){
  bool ir=digitalRead(IR_PIN)==IR_ACTIVE_HIGH, flame=digitalRead(FLAME_PIN)==FLAME_ACTIVE_HIGH;
  digitalWrite(RED,flame); digitalWrite(BLUE,ir);
  float t=dht.readTemperature(),h=dht.readHumidity();
  if(WiFi.status()!=WL_CONNECTED){Serial.println("WiFi disconnected");WiFi.reconnect();}
  else if(isnan(t)||isnan(h)) Serial.println("DHT read failed");
  else {
    char body[180];
    snprintf(body,sizeof(body),"{\"temperature\":%.1f,\"humidity\":%.1f,\"ir\":%d,\"flame\":%d,\"led1\":%d,\"led2\":%d}",t,h,ir,flame,flame,ir);
    HTTPClient http; http.setTimeout(5000);
    if(http.begin(RECEIVER_URL)){
      http.addHeader("Content-Type","application/json");
      http.addHeader("X-Ingest-Key",INGEST_KEY);
      int status=http.POST((uint8_t*)body,strlen(body));
      Serial.printf("IP %s | HTTP %d | %s\n",WiFi.localIP().toString().c_str(),status,body);
      http.end();
    }
  }
  delay(5000);
}
