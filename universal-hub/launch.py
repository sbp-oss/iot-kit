import os,sys,json
from pathlib import Path
base=Path(__file__).resolve().parent
if (base/'.env').exists():
 for line in (base/'.env').read_text().splitlines():
  if '=' in line and not line.startswith('#'):
   k,v=line.split('=',1);os.environ.setdefault(k,json.loads(v))
args=sys.argv[1:]
if (base/'db.local.json').exists() and '--mariadb-config' not in args:args+=['--mariadb-config',str(base/'db.local.json')]
os.execv(sys.executable,[sys.executable,str(base/'hub.py'),*args])
