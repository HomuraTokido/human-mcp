"""Integration checks using a temporary Codex home and a simulated UI."""
import argparse, json, subprocess, sys, os, tempfile
from pathlib import Path
parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
parser.add_argument("--test", action="store_true", help="run stdio and Codex app-server tests")
if not parser.parse_args().test:
    parser.print_help()
    sys.exit()
if not __debug__:
    sys.exit("Run without -O so assertions are enabled.")
base = Path(__file__).resolve().parent
path = base / "human_mcp.py"
message="请确认当前窗口\nEnglish & 中文 <tag> $(echo hello)\n"*100
def start(cmd,**kw):
    return subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,**kw)
def send(**kw):
    print(json.dumps(kw),file=p.stdin,flush=True)
def recv():
    return json.loads(p.stdout.readline())
def call(i,t=3):
    send(jsonrpc='2.0',id=i,method='tools/call',params=dict(name='request_human_action',arguments=dict(message=message,timeout_seconds=t)))
def cancel(i):
    send(jsonrpc='2.0',method='notifications/cancelled',params=dict(requestId=i))
def answer(i):
    send(jsonrpc='2.0',id=i,result=dict(action='accept',content={}))
p=start([sys.executable,str(path),'--stdio'])
send(jsonrpc='2.0',id=0,method='initialize',params=dict(protocolVersion='2025-11-25',capabilities=dict(elicitation=dict(form={}))))
assert recv()['id']==0
send(jsonrpc='2.0',method='notifications/initialized')
call(1)
e=recv()['id']
call(2)
call(3)
cancel(2)
cancel(1)
r=recv()
assert r['method']=='notifications/cancelled' and r['params']['requestId']==e
e2=recv()['id']
answer(e)
answer(e2)
assert recv()['id']==3
call(4,1)
e=recv()['id']
assert recv()['params']['requestId']==e
assert recv()['result']['content'][0]['text']=='timeout'
answer(e)
call(5)
assert recv()['method']=='elicitation/create'
p.stdin.close()
assert p.wait(2)==0
print('PASS concurrent queue, queued + active cancellation, timeout withdrawal, late answers, EOF')
temp = tempfile.TemporaryDirectory(dir=base)
home = Path(temp.name)
env = dict(os.environ, CODEX_HOME=str(home))
subprocess.run(["codex", "mcp", "add", "human", "--", sys.executable, str(path), "--stdio"],
               check=True, env=env, stdout=subprocess.DEVNULL)
p=start(['codex','app-server'],env=env,stderr=subprocess.DEVNULL)
def rpc(i,method,action=None,**params):
    send(id=i,method=method,params=params)
    got=False
    while True:
        m=recv()
        if m.get('method')=='mcpServer/elicitation/request':
            assert m['params']['message']==message and m['params']['requestedSchema']['properties']=={}
            assert not got
            got=True
            if action:
                send(id=m['id'],result={'action':action,'content':{} if action=='accept' else None})
        elif m.get('id')==i:
            if i>=3: assert got,m
            return m['result']
        elif 'resolved' in m.get('method','').lower(): print(m['method'],m['params'].get('requestId'))
try:
    rpc(1,'initialize',clientInfo=dict(name='human_smoke',version='1'),capabilities={'experimentalApi':True})
    send(method='initialized',params={})
    tid=rpc(2,'thread/start',ephemeral=True,cwd=str(base))['thread']['id']
    for i,(act,want) in enumerate([('accept','accepted'),('decline','rejected'),('cancel','rejected'),(None,'timeout'),('accept','accepted')],3):
        r=rpc(i,'mcpServer/tool/call',act,server='human',threadId=tid,tool='request_human_action',arguments=dict(message=message,timeout_seconds=2))
        assert r['content'][0]['text']==want,r
        print('PASS Codex',act,want)
finally:
    p.stdin.close()
    try:p.wait(3)
    except subprocess.TimeoutExpired:p.terminate()
