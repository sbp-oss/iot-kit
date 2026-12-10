import hub,os,json,tempfile,subprocess,socket,time,urllib.request,urllib.error,sys
from pathlib import Path
from unittest.mock import patch
def check():
 cfg=hub.read_json(Path(__file__).with_name("pi-sensors.example.json"))
 for v in cfg.values():v["enabled"]=True
 hub.check_config(cfg)
 try:
  cfg["ir"]["pin"]=24;hub.check_config(cfg)
 except ValueError:pass
 else:raise AssertionError("collision not caught")
 assert hub.valid({"temperature":25.5,"humidity":50,"ir":0,"gas_raw":4095,"servo_deg":90,"gas_digital":1})["servo_deg"]==90
 try:hub.valid({"servo_deg":181})
 except ValueError:pass
 else:raise AssertionError("invalid servo angle accepted")
 try:hub.valid({"humidity":101})
 except ValueError:pass
 else:raise AssertionError("invalid humidity accepted")
 c=hub.read_json(Path(__file__).with_name("cloud.example.json"))
 for n in ("adafruit","thingspeak","blynk"):c[n]["enabled"]=True
 c["interval_seconds"]=60
 with patch.dict(os.environ,{"AIO_USERNAME":"fake","AIO_KEY":"fake","THINGSPEAK_WRITE_KEY":"fake","BLYNK_TOKEN":"fake"}),patch.object(hub,"request",return_value=b"123") as request:
  out=hub.cloud_send(c,{"temperature":25,"humidity":50,"ir":1,"gas_raw":None})
  assert out["thingspeak"]=="sent" and out["blynk"]=="sent" and out["adafruit"]=="sent 3"
  assert request.call_count==5
 print("Pin collision validation, metric validation, all three mocked cloud adapters PASS")
 with tempfile.TemporaryDirectory() as td:
  with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
  env=dict(os.environ,IOT_INGEST_KEY="test-only")
  proc=subprocess.Popen([sys.executable,str(Path(__file__).with_name("hub.py")),"--mode","esp","--port",str(port),"--db",td+"/test.sqlite3"],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   base="http://127.0.0.1:"+str(port)
   for _ in range(40):
    try:urllib.request.urlopen(base+"/api/state",timeout=1).close();break
    except OSError:time.sleep(.1)
   else:raise RuntimeError("server did not start")
   sample={"values":{"temperature":24.7,"humidity":61,"ir":1,"gas_raw":1234,"distance_cm":20,"soil_raw":None,"servo_deg":None,"gas_digital":1}}
   def send(key):
    return urllib.request.urlopen(urllib.request.Request(base+"/api/telemetry",data=json.dumps(sample).encode(),headers={"Content-Type":"application/json","X-Ingest-Key":key}),timeout=3)
   try:send("wrong")
   except urllib.error.HTTPError as e:assert e.code==403
   else:raise AssertionError("unauthenticated write")
   with send("test-only") as response:assert json.load(response)["ok"]
   with urllib.request.urlopen(base+"/api/state") as response:assert json.load(response)["sources"]["esp"]["values"]["gas_raw"]==1234
   with urllib.request.urlopen(base+"/api/history") as response:assert json.load(response)[0]["values"]["soil_raw"] is None
   def command(angle):
    return urllib.request.urlopen(urllib.request.Request(base+"/api/output",data=json.dumps({"name":"servo","source":"esp","angle":angle}).encode(),headers={"Content-Type":"application/json"}),timeout=3)
   try:command(181)
   except urllib.error.HTTPError as e:assert e.code==400
   else:raise AssertionError("invalid servo command accepted")
   with command(90) as response:assert json.load(response)["ok"]
   with send("test-only") as response:assert json.load(response)["servo_angle"]==90
   sample["values"]["servo_deg"]=90
   with send("test-only") as response:assert json.load(response)["servo_angle"] is None
   print("ESP HTTP ingestion, key rejection, sensor state, SQLite history, servo command/ack PASS (isolated synthetic test)")
  finally:proc.terminate();proc.wait(timeout=5)
if __name__=="__main__":check()
