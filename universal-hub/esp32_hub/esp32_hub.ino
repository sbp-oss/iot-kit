#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
#include <ESP32Servo.h>
#include <ArduinoJson.h>
#include "secrets.h"
#include "sensors.h"
DHT dht(PIN_DHT,DHT_KIND);
String body;
Servo armServo;
int servoAngle=-1;
void field(const char* name,float value){if(body.length()>11)body+=",";body+="\"";body+=name;body+="\":";body+=isnan(value)?"null":String(value,2);}
void digitalField(const char* name,int pin,bool activeLow){field(name,digitalRead(pin)==(activeLow?LOW:HIGH));}
void setup(){
 Serial.begin(115200);
 if(USE_DHT)dht.begin();
 if(USE_IR)pinMode(PIN_IR,IR_ACTIVE_LOW?INPUT_PULLUP:INPUT_PULLDOWN);
 if(USE_FLAME)pinMode(PIN_FLAME,FLAME_ACTIVE_LOW?INPUT_PULLUP:INPUT_PULLDOWN);
 if(USE_PIR)pinMode(PIN_PIR,INPUT);
 if(USE_GAS_DO)pinMode(PIN_GAS_DO,GAS_ACTIVE_LOW?INPUT_PULLUP:INPUT_PULLDOWN);
 if(USE_RAIN_DO)pinMode(PIN_RAIN_DO,INPUT_PULLUP);
 if(USE_VIBRATION)pinMode(PIN_VIBRATION,INPUT_PULLDOWN);
 if(USE_ULTRASONIC){pinMode(PIN_TRIG,OUTPUT);digitalWrite(PIN_TRIG,LOW);pinMode(PIN_ECHO,INPUT);}
 if(USE_LED1){pinMode(PIN_LED1,OUTPUT);digitalWrite(PIN_LED1,LOW);}
 if(USE_LED2){pinMode(PIN_LED2,OUTPUT);digitalWrite(PIN_LED2,LOW);}
 if(USE_RELAY){digitalWrite(PIN_RELAY,RELAY_ACTIVE_LOW?HIGH:LOW);pinMode(PIN_RELAY,OUTPUT);}
 analogReadResolution(12);
 WiFi.mode(WIFI_STA);WiFi.begin(WIFI_SSID,WIFI_PASSWORD);
}
void loop(){
 body="{\"values\":{";
 if(USE_DHT){field("temperature",dht.readTemperature());field("humidity",dht.readHumidity());}
 if(USE_IR)digitalField("ir",PIN_IR,IR_ACTIVE_LOW);
 if(USE_FLAME)digitalField("flame",PIN_FLAME,FLAME_ACTIVE_LOW);
 if(USE_PIR)digitalField("pir",PIN_PIR,false);
 if(USE_RAIN_DO)digitalField("rain_digital",PIN_RAIN_DO,true);
 if(USE_VIBRATION)digitalField("vibration",PIN_VIBRATION,false);
 if(USE_ULTRASONIC){digitalWrite(PIN_TRIG,LOW);delayMicroseconds(2);digitalWrite(PIN_TRIG,HIGH);delayMicroseconds(10);digitalWrite(PIN_TRIG,LOW);unsigned long u=pulseIn(PIN_ECHO,HIGH,30000);field("distance_cm",u?u*0.0343f/2:NAN);}
 if(USE_GAS)field("gas_raw",analogRead(PIN_GAS));
 if(USE_GAS_DO)digitalField("gas_digital",PIN_GAS_DO,GAS_ACTIVE_LOW);
 if(USE_SERVO)field("servo_deg",servoAngle<0?NAN:float(servoAngle));
 if(USE_SOIL)field("soil_raw",analogRead(PIN_SOIL));
 if(USE_RAIN_AO)field("rain_raw",analogRead(PIN_RAIN_AO));
 if(USE_LIGHT)field("light_raw",analogRead(PIN_LIGHT));
 if(USE_CURRENT)field("current_raw",analogRead(PIN_CURRENT));
 if(USE_LED1){digitalWrite(PIN_LED1,USE_FLAME&&(digitalRead(PIN_FLAME)==(FLAME_ACTIVE_LOW?LOW:HIGH)));field("led1",digitalRead(PIN_LED1));}
 if(USE_LED2){digitalWrite(PIN_LED2,USE_IR&&(digitalRead(PIN_IR)==(IR_ACTIVE_LOW?LOW:HIGH)));field("led2",digitalRead(PIN_LED2));}
 if(USE_RELAY)field("relay",digitalRead(PIN_RELAY)==(RELAY_ACTIVE_LOW?LOW:HIGH));
 body+="}}";Serial.println(body);
 if(WiFi.status()==WL_CONNECTED){
  HTTPClient http;http.setTimeout(4000);
  if(http.begin(RECEIVER_URL)){http.addHeader("Content-Type","application/json");http.addHeader("X-Ingest-Key",INGEST_KEY);int n=http.POST(body);Serial.printf("HTTP %d\n",n);
   if(n==200 && USE_SERVO){
    JsonDocument response;
    if(!deserializeJson(response,http.getString()) && response["servo_angle"].is<float>()){
     int angle=response["servo_angle"].as<int>();
     if(angle>=0 && angle<=180){
      if(!armServo.attached()){armServo.setPeriodHertz(50);armServo.attach(PIN_SERVO,1000,2000);}
      if(armServo.attached()){armServo.write(angle);servoAngle=angle;}
     }
    }
   }
   http.end();}
 }else{Serial.println("WiFi not connected");WiFi.reconnect();}
 delay(5000);
}
