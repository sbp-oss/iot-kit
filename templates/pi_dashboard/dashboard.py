#!/usr/bin/env python3
"""Offline-first Pi GPIO or ESP telemetry dashboard. Default mode is simulated."""
import argparse, hmac, ipaddress, json, math, os, random, sqlite3, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['mock','gpio','esp'],default='mock')
    p.add_argument('--bind',default='127.0.0.1')
    p.add_argument('--port',type=int,default=8088)
    p.add_argument('--db',default=str(Path(__file__).with_name('readings.sqlite3')))
    for name,pin in [('dht',24),('ir',17),('flame',27),('led1',22),('led2',23)]:
        p.add_argument('--'+name,type=int,default=pin)
    p.add_argument('--ir-active-low',action='store_true')
    p.add_argument('--flame-active-low',action='store_true')
    args=p.parse_args()
    key=os.environ.get('IOT_INGEST_KEY','')
    if args.mode=='esp' and not key: p.error('Set IOT_INGEST_KEY first.')
    if args.mode=='gpio':
        pins=[args.dht,args.ir,args.flame,args.led1,args.led2]
        if len(set(pins))!=5 or not all(0<=n<=27 for n in pins): p.error('Use distinct BCM GPIO pins 0–27.')
    lock=threading.RLock(); stop=threading.Event()
    state={'source':args.mode,'temperature':None,'humidity':None,'ir':None,'flame':None,
           'led1':False,'led2':False,'timestamp':None,'error':None}
    hardware=[]
    db=Path(args.db); db.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db) as c:
        c.execute('CREATE TABLE IF NOT EXISTS readings (id INTEGER PRIMARY KEY, timestamp REAL, source TEXT, temperature REAL, humidity REAL, ir INTEGER, flame INTEGER, led1 INTEGER, led2 INTEGER)')
    if args.mode=='gpio':
        from gpiozero import LED, DigitalInputDevice
        import board, adafruit_dht
        try:
            red=LED(args.led1,initial_value=False); hardware.append(red)
            blue=LED(args.led2,initial_value=False); hardware.append(blue)
            ir=DigitalInputDevice(args.ir,pull_up=args.ir_active_low,active_state=None); hardware.append(ir)
            flame=DigitalInputDevice(args.flame,pull_up=args.flame_active_low,active_state=None); hardware.append(flame)
            dht=adafruit_dht.DHT22(getattr(board,'D'+str(args.dht)),use_pulseio=False); hardware.append(dht)
        except Exception:
            for obj in reversed(hardware):
                try: (obj.exit if hasattr(obj,'exit') else obj.close)()
                except Exception: pass
            raise
    def record(data):
        with lock:
            state.update(data,timestamp=time.time(),error=None)
            with sqlite3.connect(db,timeout=5) as c:
                c.execute('INSERT INTO readings(timestamp,source,temperature,humidity,ir,flame,led1,led2) VALUES(?,?,?,?,?,?,?,?)',
                tuple(state[x] for x in ('timestamp','source','temperature','humidity','ir','flame','led1','led2')))
    def poll():
        while not stop.is_set():
            try:
                if args.mode=='mock':
                    record(dict(temperature=round(25+random.uniform(-1,1),1),humidity=round(55+random.uniform(-4,4),1),ir=random.random()<.2,flame=False))
                elif args.mode=='gpio':
                    record(dict(temperature=dht.temperature,humidity=dht.humidity,ir=bool(ir.is_active),flame=bool(flame.is_active)))
            except Exception as e:
                with lock: state['error']=str(e)
            stop.wait(3)
    def validated(data):
        result={}
        for n,lo,hi in [('temperature',-40,80),('humidity',0,100)]:
            v=data.get(n)
            if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi: raise ValueError(n+' out of range')
            result[n]=v
        for n in ('ir','flame','led1','led2'):
            v=data.get(n,False)
            if not (type(v) is bool or type(v) is int and v in (0,1)): raise ValueError(n+' must be boolean')
            result[n]=bool(v)
        return result
    html=Path(__file__).with_name('index.html').read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def send_data(self,data,status=200,ctype='application/json'):
            body=data if isinstance(data,bytes) else json.dumps(data,allow_nan=False).encode()
            self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def do_GET(self):
            if self.path=='/': return self.send_data(html,ctype='text/html; charset=utf-8')
            if self.path=='/api/state':
                with lock:
                    snapshot=dict(state)
                snapshot['stale']=not snapshot['timestamp'] or time.time()-snapshot['timestamp']>15
                return self.send_data(snapshot)
            if self.path=='/api/history':
                with sqlite3.connect(db) as c:
                    c.row_factory=sqlite3.Row
                    rows=[dict(x) for x in c.execute('SELECT * FROM readings WHERE source=? ORDER BY id DESC LIMIT 30',(args.mode,))]
                return self.send_data(rows)
            return self.send_data({'error':'not found'},404)
        def do_POST(self):
            try:
                if self.headers.get_content_type()!='application/json': raise ValueError('JSON required')
                length=int(self.headers.get('Content-Length',0))
                if not 0<length<=4096: raise ValueError('invalid body size')
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict): raise ValueError('object required')
                if self.path=='/api/telemetry':
                    if args.mode!='esp' or not hmac.compare_digest(self.headers.get('X-Ingest-Key',''),key):
                        return self.send_data({'error':'telemetry disabled or invalid key'},403)
                    record(validated(data)); return self.send_data({'ok':True})
                if self.path=='/api/led':
                    if args.mode=='esp' or not ipaddress.ip_address(self.client_address[0]).is_loopback:
                        return self.send_data({'error':'local control unavailable'},403)
                    n=data.get('led'); value=data.get('on')
                    if n not in ('led1','led2') or type(value) is not bool: raise ValueError('led1/led2 and boolean on required')
                    with lock:
                        if args.mode=='gpio': (red if n=='led1' else blue).value=int(value)
                        state[n]=value
                    return self.send_data({'ok':True,'led':n,'on':value})
                return self.send_data({'error':'not found'},404)
            except (ValueError,TypeError,KeyError) as e: return self.send_data({'error':str(e)},400)
    server=None; worker=None
    try:
        server=ThreadingHTTPServer((args.bind,args.port),Handler)
        if args.mode!='esp':
            worker=threading.Thread(target=poll,daemon=True);worker.start()
        print(f'{args.mode.upper()} dashboard: http://{args.bind}:{args.port} | DB: {db}',flush=True)
        server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        stop.set()
        if server: server.server_close()
        if worker: worker.join(5)
        for obj in reversed(hardware):
            try: (obj.exit if hasattr(obj,'exit') else obj.close)()
            except Exception: pass

if __name__=='__main__': main()
