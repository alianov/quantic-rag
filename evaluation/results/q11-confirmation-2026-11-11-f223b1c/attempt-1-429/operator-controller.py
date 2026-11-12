import argparse, hashlib, json, pathlib, shlex, subprocess
ROOT = pathlib.Path('/private/tmp/quantic-q11-confirm-20261112T051942Z-v2')
ROOT.mkdir(exist_ok=True)
CASES=['Q11']
GCP=['gcloud','compute','ssh','quantic-rag','--project=sturdy-yen-505700-j0','--zone=us-central1-a','--account=support@funnelops.cv','--tunnel-through-iap','--quiet']
def remote(code):
    command='sudo docker exec -i quantic-rag-app-1 python - <<\'PYREMOTE\'\n'+code+'\nPYREMOTE'
    return subprocess.check_output(GCP+['--command='+command],text=True)
def preflight():
    return json.loads(remote('''import asyncio,hashlib,json,os
from pathlib import Path
import psycopg
from quantic.agent import health
from quantic.config import database_parameters
async def main():
    async with await psycopg.AsyncConnection.connect(**database_parameters()) as c:
        cur=await c.execute("SELECT (statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date AS today, COALESCE((SELECT messages FROM app.daily_ai_usage WHERE usage_date=(statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date),0)")
        date,used=await cur.fetchone()
    print(json.dumps({'health':await health(),'usage':{'date':str(date),'used':used,'limit':50},'generation_model':os.environ.get('GENERATION_MODEL'),'hashes':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ['quantic/agent.py','quantic/web.py','evaluation/cases.json','mock_data/employees.json','mock_data/holidays.json']}}))
asyncio.run(main())'''))
def save(name,obj):
    (ROOT/name).write_text(json.dumps(obj,indent=2)+'\n')
p=argparse.ArgumentParser();p.add_argument('--revision');p.add_argument('--preflight',action='store_true');a=p.parse_args()
before=preflight();save('runtime-before.json',before)
if a.preflight:
    print(json.dumps(before,indent=2));raise SystemExit()
assert a.revision and len(a.revision)==40 and all(c in '0123456789abcdef' for c in a.revision)
assert before['health']['status']=='ok'
release=subprocess.check_output(GCP+['--command=readlink -f /opt/quantic-rag/current'],text=True).strip()
assert release.endswith('/'+a.revision),(release,a.revision)
local=pathlib.Path('/private/tmp/quantic-fix-eight')
for name,digest in before['hashes'].items():
    assert hashlib.sha256((local/name).read_bytes()).hexdigest()==digest,name
out='/tmp/quantic-eight-'+a.revision[:12]+'-q11-user-confirm-20261112T051942Z.json';audit=out[:-5]+'-usage.json'
code=(local/'evaluation/results/targeted-eight-2026-11-11-e8bb9ec/operator-wrapper.txt').read_text()
code=code.replace('/tmp/quantic-eight-e8bb9ecf1678-i9g0d5sq.json',out).replace('/tmp/quantic-eight-e8bb9ecf1678-i9g0d5sq-usage.json',audit)
code=code.replace("CASES=['Q01', 'Q06', 'Q11', 'Q15', 'Q18', 'Q20', 'Q24', 'Q25']","CASES=['Q11']").replace('limit=8','limit=1')
assert "CASES=['Q11']" in code and 'limit=1' in code
(ROOT/'operator-wrapper.txt').write_text(code)
result=subprocess.run(GCP+['--command=sudo docker exec -i quantic-rag-app-1 python - <<\'PYREMOTE\'\n'+code+'\nPYREMOTE'],text=True)
for src,name in [(out,'targeted-eight-raw.json'),(audit,'usage-audit.json')]:
    raw=subprocess.check_output(GCP+['--command=sudo docker exec quantic-rag-app-1 cat '+shlex.quote(src)],text=True)
    with (ROOT/name).open('x') as f:f.write(raw)
after=preflight();save('runtime-after.json',after)
assert after['usage']['used']==50,'Normal-cap proof requires the full, unchanged normal counter'
proof=json.loads(remote("""import asyncio,json
from unittest.mock import patch
from quantic import agent
async def main():
    with patch.object(agent,'mcp_tools',side_effect=AssertionError('MCP must not open')) as mcp, patch.object(agent,'model_client',side_effect=AssertionError('Model must not construct')) as model:
        r=await agent.answer('What PTO rules apply?',None)
    assert r['status']=='limit'
    assert not mcp.called and not model.called
    print(json.dumps({'checked':True,'status':r['status'],'mcp_opened':mcp.called,'model_constructed':model.called,'trace':r['trace']}))
asyncio.run(main())"""))
final=preflight();proof['counter_before']=after['usage']['used'];proof['counter_after']=final['usage']['used'];assert proof['counter_before']==proof['counter_after']==50
save('normal-cap-proof.json',proof)
raw=json.loads((ROOT/'targeted-eight-raw.json').read_text());aud=json.loads((ROOT/'usage-audit.json').read_text())
assert raw['case_ids']==CASES and [x['case']['id'] for x in raw['records']]==CASES
assert [x['case_id'] for x in aud]==CASES
save('run-metadata.json',{'tested_commit':a.revision,'case_ids':CASES,'attempted_cases':len(raw['records']),'configured_model':before['generation_model'],'served_model_version':'Not independently captured; configured alias only.','scope':'User-authorized Q11 confirmation after preserved deadline and Google429 failures. One request only. Real deployed Vertex/MCP/pgvector, unchanged question/source/timeout. HTTP/Cloudflare/widget outside evaluator.','before_usage':before['usage'],'after_usage':after['usage'],'temporary_override_authorized_by_owner':True,'temporary_override_requests':sum(x['mode']=='owner_authorized_temporary_evaluation_override' for x in aud),'normal_requests':sum(x['mode']=='normal_daily_allowance' for x in aud),'public_daily_cap':50,'override_scope':'Only this user-authorized one-case confirmation process, normal reserve first, no DB counter/config reset or refund. Process ended.','raw_sha256':hashlib.sha256((ROOT/'targeted-eight-raw.json').read_bytes()).hexdigest(),'operator_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'cases_unchanged':before['hashes']['evaluation/cases.json']==after['hashes']['evaluation/cases.json'],'returncode':result.returncode})
print(json.dumps({'attempts':len(raw['records']),'usage':after['usage'],'returncode':result.returncode}))
