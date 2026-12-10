#!/usr/bin/env python3
"""Configurable sensor hub: Python 3.9+, SQLite, optional GPIO/MariaDB/cloud."""
import argparse, json, os, time, math, sqlite3, threading, random, signal, hmac, ipaddress, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
BASE=Path(__file__).resolve().parent
METRICS=set("temperature humidity ir flame pir vibration rain_digital distance_cm gas_raw soil_raw rain_raw light_raw current_raw led1 led2 relay gas_digital servo_deg".split())
DIGITAL=set("ir flame pir vibration rain_digital led1 led2 relay gas_digital".split())
def read_json(path): return json.loads(Path(path).read_text())
def valid(values):
    if not isinstance(values,dict): raise ValueError("values must be object")
    out={}
    for k,v in values.items():
        if k not in METRICS: raise ValueError("unknown metric")
        if v is None: out[k]=None;continue
        if type(v) not in (int,float,bool) or not math.isfinite(v): raise ValueError("invalid numeric value")
        if k in DIGITAL and v not in (0,1): raise ValueError("invalid digital value")
        if k=="humidity" and not 0<=v<=100: raise ValueError("humidity out of range")
        if k=="temperature" and not -40<=v<=80: raise ValueError("temperature out of range")
        if k=="distance_cm" and not 0<=v<=500: raise ValueError("distance out of range")
        if k=="servo_deg" and not 0<=v<=180: raise ValueError("servo angle out of range")
        if k.endswith("_raw") and not 0<=v<=4095: raise ValueError("ADC out of range")
        out[k]=int(v) if k in DIGITAL else v
    return out
def check_config(cfg):
    used={}
    def pin(k,n):
        if type(n) is not int or not 0<=n<=27 or n in (0,1):raise ValueError(f"invalid BCM pin: {k}={n}")
        if n in used:raise ValueError(f"pin collision: {k} and {used[n]} on BCM {n}")
        used[n]=k
    for k,v in cfg.items():
        if not v.get("enabled"):continue
        if k=="adc":
            for n in [8,9,10,11]:pin("SPI",n)
            ch=list(v["channels"].values())
            if len(set(ch))!=len(ch) or not all(type(n) is int and 0<=n<=7 for n in ch):raise ValueError("bad ADC channel allocation")
        elif k=="ultrasonic":pin("trigger",v["trigger"]);pin("echo",v["echo"])
        else:pin(k,v["pin"])
class PiSensors:
    def __init__(self,cfg):
        check_config(cfg)
        import gpiozero as g
        self.devices={};self.cfg=cfg;self.errors={}
        for k,v in cfg.items():
            if not v.get("enabled"):continue
            try:
                if k=="dht":
                    import board,adafruit_dht
                    self.devices[k]=getattr(adafruit_dht,v.get("type","DHT22"))(getattr(board,"D"+str(v["pin"])),use_pulseio=False)
                elif k=="ultrasonic":self.devices[k]=g.DistanceSensor(echo=v["echo"],trigger=v["trigger"],max_distance=4)
                elif k=="adc":
                    for name,ch in v["channels"].items():self.devices[name]=g.MCP3008(channel=ch)
                elif k=="servo":
                    self.devices[k]=g.AngularServo(v["pin"],initial_angle=None,min_angle=v.get("min_angle",0),max_angle=v.get("max_angle",180))
                elif k in ("led1","led2","relay"):
                    self.devices[k]=g.OutputDevice(v["pin"],active_high=not v.get("active_low",False),initial_value=False)
                else:self.devices[k]=g.DigitalInputDevice(v["pin"],pull_up=v.get("active_low",False))
            except Exception as e:self.errors[k]="initialization: "+type(e).__name__
    def sample(self):
        values={};errors=dict(self.errors)
        for k,obj in self.devices.items():
            try:
                if k=="dht":
                    t=obj.temperature;h=obj.humidity
                    if t is None or h is None:raise RuntimeError("DHT not available")
                    values.update(temperature=round(t,2),humidity=round(h,2))
                elif k=="ultrasonic":values["distance_cm"]=round(obj.distance*100,2)
                elif k=="servo":values["servo_deg"]=None if obj.angle is None else round(obj.angle,1)
                elif k.endswith("_raw"):values[k]=round(obj.value*1023)
                else:values[k]=int(obj.value)
            except Exception as e:
                errors[k]=type(e).__name__
                if k=="dht":values.update(temperature=None,humidity=None)
                elif k=="ultrasonic":values["distance_cm"]=None
                elif k=="servo":values["servo_deg"]=None
                else:values[k]=None
        return values,errors
    def set_output(self,k,v):
        if k not in ("led1","led2","relay") or k not in self.devices:raise ValueError("output not enabled")
        self.devices[k].value=int(v)
    def set_servo(self,angle):
        if "servo" not in self.devices:raise ValueError("servo not enabled")
        v=self.cfg["servo"]
        if type(angle) not in (int,float) or not math.isfinite(angle) or not v.get("min_angle",0)<=angle<=v.get("max_angle",180):raise ValueError("servo angle out of configured range")
        self.devices["servo"].angle=angle
    def close(self):
        for obj in self.devices.values():
            try:(obj.exit if hasattr(obj,"exit") else obj.close)()
            except Exception:pass
def request(url,data=None,headers=None):
    with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=headers or {}),timeout=6) as r:
        return r.read()
def cloud_send(cfg,values):
    results={}
    # Omit absent and invalid sensor values. Never send mock samples.
    v={k:x for k,x in values.items() if x is not None}
    for name in ("adafruit","thingspeak","blynk"):
        c=cfg[name]
        if not c.get("enabled"):results[name]="disabled";continue
        try:
            if name=="adafruit":
                user=os.environ["AIO_USERNAME"];key=os.environ["AIO_KEY"]
                fields=[(c["feeds"][k],x) for k,x in v.items() if k in c["feeds"]]
                # 20 records/min maximum from this hub (other clients also count).
                if len(fields)*60/max(1,cfg["interval_seconds"])>20:raise ValueError("reduce feeds or increase interval")
                for feed,x in fields:
                    request("https://io.adafruit.com/api/v2/"+urllib.parse.quote(user,safe="")+"/feeds/"+urllib.parse.quote(feed,safe="")+"/data",json.dumps({"value":x}).encode(),{"X-AIO-Key":key,"Content-Type":"application/json"})
                results[name]=f"sent {len(fields)}"
            elif name=="thingspeak":
                fields={"field"+str(n):v[k] for k,n in c["fields"].items() if k in v and 1<=int(n)<=8}
                if not fields:results[name]="no mapped data";continue
                fields["api_key"]=os.environ["THINGSPEAK_WRITE_KEY"]
                res=request("https://api.thingspeak.com/update",urllib.parse.urlencode(fields).encode()).decode().strip()
                if not res.isdigit() or int(res)==0:raise ValueError("write rejected")
                results[name]="sent"
            else:
                fields={pin:v[k] for k,pin in c["pins"].items() if k in v}
                if not fields:results[name]="no mapped data";continue
                host=c.get("server","blynk.cloud")
                if host!="blynk.cloud" and not host.endswith(".blynk.cloud"):raise ValueError("invalid Blynk server")
                fields["token"]=os.environ["BLYNK_TOKEN"]
                request("https://"+host+"/external/api/batch/update?"+urllib.parse.urlencode(fields))
                results[name]="sent"
        except urllib.error.HTTPError as e:results[name]="HTTP "+str(e.code)
        except Exception as e:results[name]=type(e).__name__
    return results
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=["mock","esp","pi","both","existing","bridge"],default="mock")
    p.add_argument("--config",default=str(BASE/"pi-sensors.example.json"))
    p.add_argument("--cloud-config",default=str(BASE/"cloud.example.json"))
    p.add_argument("--cloud",action="store_true")
    p.add_argument("--bind",default="127.0.0.1")
    p.add_argument("--port",type=int,default=8089)
    p.add_argument("--db",default=str(BASE/"hub.sqlite3"))
    p.add_argument("--mariadb-config",help="optional local JSON config for independent MariaDB table")
    a=p.parse_args();key=os.environ.get("IOT_INGEST_KEY","")
    if a.mode in ("esp","both","bridge") and not key:p.error("set IOT_INGEST_KEY")
    if a.mode=="mock" and a.cloud:p.error("mock cannot publish cloud data")
    cfg=read_json(a.config);cloud=read_json(a.cloud_config)
    if a.cloud and cloud["interval_seconds"]<30:p.error("cloud interval >=30 seconds")
    sensors=PiSensors(cfg) if a.mode in ("pi","both") else None
    lock=threading.RLock();stop=threading.Event();latest={};cloud_status={};servo_command={};db_status={"sqlite":"ready","mariadb":"disabled"}
    db=Path(a.db);db.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db) as c:c.execute("CREATE TABLE IF NOT EXISTS samples(id INTEGER PRIMARY KEY, timestamp REAL, source TEXT, payload TEXT)")
    maria=read_json(a.mariadb_config) if a.mariadb_config else None
    if maria:
        import pymysql
        c=pymysql.connect(**maria,connect_timeout=3)
        try:
            with c.cursor() as cur:cur.execute("SELECT 1 FROM hub_samples LIMIT 1")
        finally:c.close()
        db_status["mariadb"]="ready"
    def record(source,values,errors=None):
        values=valid(values);ts=time.time();payload=json.dumps(values,allow_nan=False)
        with lock:latest[source]={"timestamp":ts,"values":values,"errors":errors or {}}
        with sqlite3.connect(db,timeout=5) as c:c.execute("INSERT INTO samples(timestamp,source,payload) VALUES(?,?,?)",(ts,source,payload))
        if maria:
            try:
                c=pymysql.connect(**maria,connect_timeout=3)
                try:
                    with c.cursor() as cur:cur.execute("INSERT INTO hub_samples(timestamp,source,payload) VALUES(%s,%s,%s)",(ts,source,payload))
                    c.commit()
                finally:c.close()
                db_status["mariadb"]="saved"
            except Exception as e:db_status["mariadb"]=type(e).__name__
    def poll():
        while not stop.is_set():
            try:
                if a.mode=="mock":record("mock",{"temperature":round(25+random.random(),1),"humidity":56,"ir":0,"flame":0,"soil_raw":350})
                elif a.mode in ("existing","bridge"):
                    d=json.loads(request("http://127.0.0.1/api/data.php"))
                    if not d.get("online"):raise RuntimeError("existing source offline")
                    if d.get("server_received_at") and time.time()-float(d["server_received_at"])>20:raise RuntimeError("existing source stale")
                    vals={"temperature":d.get("temp_c"),"humidity":d.get("humidity"),"ir":d.get("ir_obstacle"),"flame":d.get("flame"),"distance_cm":d.get("distance_cm"),"led1":d.get("led1"),"led2":d.get("led2")}
                    record("pi",vals,{"dht":d.get("dht_status","")})
                elif sensors:
                    with lock:values,errors=sensors.sample()
                    record("pi",values,errors)
            except Exception as e:
                with lock:db_status["poll"]=type(e).__name__
            stop.wait(3)
    def publish():
        while not stop.is_set():
            with lock:
                if cloud["source"]=="merged":
                    combined={}
                    # ESP values used for unique keys; Pi takes priority on overlapping fresh valid metrics.
                    for source in ("esp","pi"):
                        row=latest.get(source)
                        if row and time.time()-row["timestamp"]<20:
                            combined.update({k:v for k,v in row["values"].items() if v is not None})
                    s={"timestamp":time.time(),"values":combined} if combined else None
                else:s=latest.get(cloud["source"])
            if s and time.time()-s["timestamp"]<20:
                res=cloud_send(cloud,s["values"])
                with lock:cloud_status.update(res)
            else:
                with lock:cloud_status["state"]="waiting for fresh real data"
            stop.wait(cloud["interval_seconds"])
    page=(BASE/"index.html").read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def send(self,x,code=200,typ="application/json"):
            b=x if isinstance(x,bytes) else json.dumps(x,allow_nan=False).encode()
            self.send_response(code);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if self.path=="/":return self.send(page,typ="text/html; charset=utf-8")
            if self.path=="/api/state":
                with lock:
                    data={k:dict(v,stale=time.time()-v["timestamp"]>20) for k,v in latest.items()}
                    return self.send({"mode":a.mode,"sources":data,"cloud":dict(cloud_status) if a.cloud else {"state":"disabled"},"db":dict(db_status)})
            if self.path=="/api/history":
                with sqlite3.connect(db) as c:
                    rows=[{"timestamp":t,"source":s,"values":json.loads(v)} for t,s,v in c.execute("SELECT timestamp,source,payload FROM samples ORDER BY id DESC LIMIT 30")]
                return self.send(rows)
            return self.send({"error":"not found"},404)
        def do_POST(self):
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<=8192 or self.headers.get_content_type()!="application/json":raise ValueError("JSON size/type")
                d=json.loads(self.rfile.read(n))
                if not isinstance(d,dict):raise ValueError("object required")
                if self.path=="/api/telemetry":
                    if a.mode not in ("esp","both","bridge") or not hmac.compare_digest(key,self.headers.get("X-Ingest-Key","")):return self.send({"error":"unauthorized"},403)
                    record("esp",d.get("values"),{})
                    with lock:
                        command=dict(servo_command)
                        if command and (time.monotonic()>command["expires"] or "servo_deg" not in d["values"] or d["values"].get("servo_deg")==command["angle"]):
                            servo_command.clear();command={}
                    return self.send({"ok":True,"servo_angle":command.get("angle")})
                if self.path=="/api/output":
                    if not ipaddress.ip_address(self.client_address[0]).is_loopback:return self.send({"error":"local control only"},403)
                    if d.get("name")=="servo":
                        angle=d.get("angle");target=d.get("source","pi")
                        if type(angle) not in (int,float) or not math.isfinite(angle) or not 0<=angle<=180:raise ValueError("angle must be 0..180")
                        if target=="pi":
                            if not sensors:raise ValueError("direct Pi control unavailable")
                            with lock:sensors.set_servo(angle)
                        elif target=="esp":
                            if a.mode not in ("esp","both","bridge"):raise ValueError("ESP control unavailable")
                            with lock:
                                row=latest.get("esp")
                                if not row or time.time()-row["timestamp"]>15 or "servo_deg" not in row["values"]:raise ValueError("no fresh servo-enabled ESP")
                                servo_command.update(angle=round(angle),expires=time.monotonic()+15)
                        else:raise ValueError("unknown source")
                        return self.send({"ok":True})
                    if not sensors:return self.send({"error":"direct Pi outputs unavailable"},403)
                    if type(d.get("on")) is not bool:raise ValueError("on must be bool")
                    with lock:sensors.set_output(d["name"],d["on"])
                    return self.send({"ok":True})
                return self.send({"error":"not found"},404)
            except (ValueError,KeyError,TypeError) as e:return self.send({"error":str(e)},400)
    server=ThreadingHTTPServer((a.bind,a.port),Handler);threads=[]
    def terminate(sig,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,terminate)
    try:
        if a.mode!="esp":
            t=threading.Thread(target=poll,daemon=True);t.start();threads.append(t)
        if a.cloud:
            t=threading.Thread(target=publish,daemon=True);t.start();threads.append(t)
        print(f"{a.mode} hub: http://{a.bind}:{a.port} cloud={a.cloud}",flush=True);server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        stop.set();server.server_close()
        for t in threads:t.join(2)
        if sensors:sensors.close()
if __name__=="__main__":main()
