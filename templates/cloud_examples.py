#!/usr/bin/env python3
"""Small cloud examples using environment variables; publishes only when executed explicitly."""
import argparse,os,ssl,urllib.parse,urllib.request
def required(name):
    value=os.environ.get(name)
    if not value: raise SystemExit('Set '+name+' in environment first.')
    return value
p=argparse.ArgumentParser(description=__doc__)
sub=p.add_subparsers(dest='mode',required=True)
t=sub.add_parser('thingspeak');t.add_argument('temperature',type=float);t.add_argument('humidity',type=float)
a=sub.add_parser('adafruit-publish');a.add_argument('feed');a.add_argument('value')
s=sub.add_parser('adafruit-subscribe');s.add_argument('feed')
args=p.parse_args()
if args.mode=='thingspeak':
    data=urllib.parse.urlencode({'api_key':required('THINGSPEAK_WRITE_KEY'),'field1':args.temperature,'field2':args.humidity}).encode()
    with urllib.request.urlopen('https://api.thingspeak.com/update',data,timeout=15) as res:
        result=res.read().decode().strip()
    print('Entry ID:',result);raise SystemExit(0 if result.isdigit() and int(result)>0 else 1)
import paho.mqtt.client as mqtt
username=required('AIO_USERNAME');key=required('AIO_KEY');topic=f'{username}/feeds/{args.feed}'
client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2);client.username_pw_set(username,key)
client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
if args.mode=='adafruit-publish':
    client.connect('io.adafruit.com',8883,60);client.loop_start()
    try:
        info=client.publish(topic,args.value,qos=1);info.wait_for_publish(timeout=10)
        if not info.is_published(): raise SystemExit('MQTT delivery not acknowledged')
        print('Published to',topic)
    finally: client.disconnect();client.loop_stop()
else:
    def connected(c,u,f,rc,props):
        if rc==0: c.subscribe(topic,qos=1)
        else: print('MQTT connection failed:',rc)
    def received(c,u,msg): print(msg.topic,msg.payload.decode(errors='replace'),flush=True)
    client.on_connect=connected;client.on_message=received
    client.connect('io.adafruit.com',8883,60);client.loop_forever()
