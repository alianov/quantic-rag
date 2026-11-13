import subprocess,json,shlex,hashlib
from pathlib import Path
REPO=Path('/private/tmp/quantic-druim-fix-q15-q16')
REV='6bf79d1d5ea5df81d9a4e7dbda50b87d09a7cc96'
OUT=Path('/private/tmp/quantic-druim-targeted-6bf79d1a')
GCP=['gcloud','compute','ssh','quantic-rag','--project=sturdy-yen-505700-j0','--zone=us-central1-a','--account=support@funnelops.cv','--tunnel-through-iap','--quiet']
def remote(code,capture=True):
 command="sudo docker exec -i quantic-rag-app-1 python - <<'PYREMOTE'\n"+code+'\nPYREMOTE'
 return subprocess.check_output(GCP+['--command='+command],text=True) if capture else subprocess.run(GCP+['--command='+command],check=True)
def main():
 OUT.mkdir()
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==REV
 paths=subprocess.check_output(['git','ls-files','quantic','static','corpus','mock_data','migrations','evaluation'],cwd=REPO,text=True).splitlines()
 paths=[p for p in paths if not p.startswith('evaluation/results/')]
 proof='''import asyncio,json,hashlib,os
from pathlib import Path
import psycopg
from quantic.agent import health
from quantic.config import database_parameters
async def main():
 async with await psycopg.AsyncConnection.connect(**database_parameters()) as c:
  cur=await c.execute("SELECT v.document_id,v.jurisdiction,count(c.chunk_id) FROM app.policy_versions v JOIN app.policy_chunks c USING(version_id) WHERE v.active GROUP BY v.document_id,v.jurisdiction ORDER BY v.document_id")
  documents=await cur.fetchall()
  cur=await c.execute("SELECT (statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date,COALESCE((SELECT messages FROM app.daily_ai_usage WHERE usage_date=(statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date),0)")
  day,used=await cur.fetchone()
 print(json.dumps({'health':await health(),'documents':documents,'usage':{'date':str(day),'used':used,'limit':50},'hashes':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in PATHS},'generation_model':os.getenv('GENERATION_MODEL')}))
asyncio.run(main())
'''.replace('PATHS',repr(paths))
 before=json.loads(remote(proof))
 (OUT/'runtime-before.json').write_text(json.dumps(before,indent=2)+'\n')
 assert before['health']['status']=='ok' and len(before['documents'])==15
 assert all(row[0].startswith('POL-DRUIM-') for row in before['documents'])
 assert before['usage']['used']<=50
 for p,h in before['hashes'].items(): assert hashlib.sha256((REPO/p).read_bytes()).hexdigest()==h,p
 print(json.dumps({'preflight':'verified','usage':before['usage'],'documents':15}),flush=True)
 output='/tmp/druim-targeted-6bf79d1a.json'
 code='''import argparse,asyncio
from pathlib import Path
from evaluation import run
from quantic import agent
import json
model_creations=[]
current_case=None
reservations=[]
reserve=agent.reserve_message
async def bounded_reserve():
 if current_case not in ('Q15','Q16') or len(reservations)>=2: return False
 allowed=await reserve()
 reservations.append({'case_id':current_case,'mode':'normal_daily_allowance' if allowed else 'owner_authorized_two_case_process_override'})
 Path('/tmp/druim-targeted-6bf79d1a-usage.json').write_text(json.dumps(reservations))
 return True
agent.reserve_message=bounded_reserve
client=agent.model_client
def observed_client():
 model_creations.append(current_case)
 return client()
agent.model_client=observed_client
answer=agent.answer
case_lookup={c['question']:c['id'] for c in json.loads(Path('evaluation/cases.json').read_text())}
async def observed_answer(question,employee_id):
 global current_case
 current_case=case_lookup[question]
 try:
  return await answer(question,employee_id)
 finally:
  Path('/tmp/druim-targeted-6bf79d1a-model-audit.json').write_text(json.dumps({'model_client_creation_case_ids':model_creations,'note':'Default live answer path, no injected model. Zero creations plus early return before model_client establishes no model invocation for missing work state.'}))
agent.answer=observed_answer
original=run.operational_response
def recorded(response):
 saved=original(response)
 events=[e for e in response.get('trace',[]) if isinstance(e,dict)]
 for src,dst in zip(events,saved['trace']):
  for key in ('type','number','notice','approval'):
   if key in src: dst[key]=src[key]
 return saved
run.operational_response=recorded
asyncio.run(run.run(argparse.Namespace(limit=2,case_ids=["Q15","Q16"],output=Path(OUTPUT),retrieval_only=False,retrieval_k=3)))
'''.replace('OUTPUT',repr(output))
 remote(code,False)
 (OUT/'raw.json').write_text(remote('from pathlib import Path; print(Path('+repr(output)+').read_text())'))
 (OUT/'model-audit.json').write_text(remote("from pathlib import Path; print(Path('/tmp/druim-targeted-6bf79d1a-model-audit.json').read_text())"))
 (OUT/'usage-audit.json').write_text(remote("from pathlib import Path; print(Path('/tmp/druim-targeted-6bf79d1a-usage.json').read_text())"))
 after=json.loads(remote(proof));(OUT/'runtime-after.json').write_text(json.dumps(after,indent=2)+'\n')
 raw=json.loads((OUT/'raw.json').read_text())
 assert len(raw['records'])==2 and raw['case_ids']==['Q15','Q16']
 assert before['hashes']==after['hashes'] and after['health']['status']=='ok'
 reserved=sum(e.get('status')=='reserved' for r in raw['records'] for e in r.get('response',{}).get('trace',[]))
 assert before['usage']['date']==after['usage']['date'] and before['usage']['used']<=after['usage']['used']<=50
 metadata={'tested_commit':REV,'before_usage':before['usage'],'after_usage':after['usage'],'normal_reservations_observed':sum(r['mode']=='normal_daily_allowance' for r in json.loads((OUT/'usage-audit.json').read_text())), 'temporary_override_reservations':sum(r['mode']=='owner_authorized_two_case_process_override' for r in json.loads((OUT/'usage-audit.json').read_text())),'quota_override':any(r['mode']=='owner_authorized_two_case_process_override' for r in json.loads((OUT/'usage-audit.json').read_text())),'case_count':2,'source_files_verified':len(paths),'raw_sha256':hashlib.sha256((OUT/'raw.json').read_bytes()).hexdigest(),'scope':'Actual deployed Vertex/MCP/pgvector; independent histories. Operational recorder extension only; no model/settings changes. Owner-authorized quota exception is process-only for Q15/Q16, at most2 reservations, normal reservation first; no public setting/reset/refund. Semantic review is separate.'}
 (OUT/'run-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
 print(json.dumps(metadata),flush=True)
if __name__=='__main__':main()
