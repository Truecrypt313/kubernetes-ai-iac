#!/usr/bin/env python3
"""After approval, compare an isolated restored Grafana with the saved inventory.

Creates only a temporary Docker API client in the restore container's network
namespace. Credentials travel through stdin, never command-line arguments.
"""

import argparse
import base64
import json
from pathlib import Path
import subprocess

CLIENT = r'''
import base64,http.cookiejar,json,sys,time,urllib.request
from collections import Counter
def permissions_equal(actual,expected):
 # Preserve every field and duplicate; only the outer entry order is irrelevant.
 def entries(rows):
  return Counter(json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False) for row in rows)
 return entries(actual)==entries(expected)
p=json.load(sys.stdin)
auth='Basic '+base64.b64encode((p['username']+':'+p['password']).encode()).decode()
def get(path):
 r=urllib.request.Request('http://127.0.0.1:3000'+path,headers={'Authorization':auth})
 with urllib.request.urlopen(r,timeout=10) as response:return json.load(response)
for attempt in range(60):
 try:
  if get('/api/health')['database']=='ok':break
 except OSError:pass
 time.sleep(1)
else:raise SystemExit('Isolated Grafana did not become ready')
b=p['baseline']
# Check the normal password/session login as well as Basic-authenticated reads.
cookies=http.cookiejar.CookieJar()
session=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(cookies))
login=urllib.request.Request('http://127.0.0.1:3000/login',data=json.dumps({'user':p['username'],'password':p['password']}).encode(),headers={'Content-Type':'application/json'},method='POST')
with session.open(login,timeout=10) as response:assert response.status==200
assert any(c.name=='grafana_session' for c in cookies)
with session.open('http://127.0.0.1:3000/api/user',timeout=10) as response:assert json.load(response)['login']==p['username']
dash=get('/api/search?type=dash-db&limit=1000')
assert len(dash)<1000 and {d['uid'] for d in dash}==set(b['dashboards'])
for d in dash:
 uid=d['uid']
 actual=get('/api/dashboards/uid/'+uid)['dashboard']
 expected=b['dashboards'][uid]['dashboard']
 # Provisioning can advance a database revision; require the full model otherwise.
 assert {k:v for k,v in actual.items() if k!='version'}=={k:v for k,v in expected.items() if k!='version'}
 assert permissions_equal(get('/api/dashboards/uid/'+uid+'/permissions'),b['dashboard_permissions'][uid]),'Dashboard permissions mismatch: '+uid
def stable(rows,keys):return sorted(json.dumps({k:r.get(k) for k in keys},sort_keys=True) for r in rows)
users=get('/api/users?perpage=1000');assert len(users)<1000
assert stable(users,['id','login','email','isAdmin','isDisabled'])==stable(b['users'],['id','login','email','isAdmin','isDisabled'])
assert stable(get('/api/org/users'),['userId','login','email','role'])==stable(b['org_users'],['userId','login','email','role'])
assert get('/api/datasources')==b['datasources']
folders=get('/api/folders?limit=1000');assert len(folders)<1000
assert {f['uid'] for f in folders}=={f['uid'] for f in b['folders']}
for f in folders:assert permissions_equal(get('/api/folders/'+f['uid']+'/permissions'),b['folder_permissions'][f['uid']]),'Folder permissions mismatch: '+f['uid']
assert get('/api/org/preferences')==b['org_preferences']
print(json.dumps({'restore_api_check':'passed','session_login':'passed','dashboards':len(dash),'users':len(users),'dashboard_permission_entries':sum(len(v) for v in b['dashboard_permissions'].values()),'datasources':len(b['datasources']),'permissions':'matched','production_targets_not_queried':True}))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--container", default="grafana-restore-phase1")
    parser.add_argument("--approved-isolated-test", action="store_true")
    args = parser.parse_args()
    if not args.approved_isolated_test:
        raise SystemExit("Separate approval is required before creating a Docker test client")
    baseline = json.loads((args.bundle / "inventory.json").read_text())
    secret = json.loads((args.bundle / "admin-secret.json").read_text())["data"]
    source = json.loads((args.bundle / "source.json").read_text())
    target = json.loads(subprocess.check_output(["docker", "inspect", args.container]))[0]
    if target["HostConfig"]["NetworkMode"] != "none" or target["HostConfig"].get("PortBindings"):
        raise SystemExit("Restore target must have no network and no published ports")
    payload = {"baseline": baseline,
               "username": base64.b64decode(secret["admin-user"]).decode(),
               "password": base64.b64decode(secret["admin-password"]).decode()}
    subprocess.run([
        "docker", "run", "--rm", "-i", "--name", "grafana-restore-check-phase1",
        "--pull=never", "--network", "container:" + args.container,
        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges:true",
        "--user", "472:472", "--pids-limit=64", "--memory=256m", "--cpus=0.5",
        "--entrypoint", "python3", source["helper_image"], "-B", "-c", CLIENT,
    ], input=json.dumps(payload).encode(), check=True, timeout=180)


if __name__ == "__main__":
    main()
