from pathlib import Path
import hashlib,json,shutil,subprocess
B=Path('/private/tmp/quantic-last-two-v1/source');O=Path('/private/tmp/quantic-last-two-qa')
runner='''import hashlib,json,pathlib,sys
from quantic import agent
from langchain_core.messages import AIMessage
assert hashlib.sha256(pathlib.Path('quantic/agent.py').read_bytes()).hexdigest()==sys.argv[1]
cid='c_'+'a'*20
base={'status':'ok','policy_claims':[{'text':'International work has a30-day annual ceiling.','source_ids':[cid]}],'record_claims':[],'request_claims':[],'evidence_gaps':[],'include_app_limits':False,'answer':''}
result={}
for name,requests in [('wrong-object',{}),('wrong-empty-string',''),('multiple-request-claims',['The requested inclusive period is42calendar days.','It exceeds the30-day ceiling by12days.'])]:
 payload={**base,'request_claims':requests}
 value=agent.final_payload(agent.render_checked(AIMessage(content=json.dumps(payload)),[],None))
 result[name]={'status':value.get('status'),'request_statements_in_answer':value.get('answer','').count('Based on the requested dates:'),'present':bool(value)}
print(json.dumps(result))
'''
rows=[]
for name,path in [('clean',B/'quantic/agent.py'),('remove-list-guard',O/'seed-remove-request-list-guard.py'),('truncate-claims',O/'seed-truncate-request-claims.py')]:
 work=O/'proof-copies'/name;shutil.copytree(B,work);data=path.read_bytes();(work/'quantic/agent.py').write_bytes(data);digest=hashlib.sha256(data).hexdigest();cmd=['docker','run','--rm','--read-only','--network','none','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:mode=1777,size=128m,exec','-e','PYTHONPATH=/workspace:/workspace/tests','-v',str(work)+':/workspace:ro','-w','/workspace','quantic-rag-app:review','python','-c',runner,digest];result=subprocess.run(cmd,capture_output=True,text=True,timeout=25);assert result.returncode==0,(name,result.stderr);values=json.loads(result.stdout);rows.append({'source':name,'sha256':digest,'observations':values});shutil.rmtree(work)
assert rows[0]['observations']['wrong-object']['present'] is False
assert rows[0]['observations']['wrong-empty-string']['present'] is False
assert rows[0]['observations']['multiple-request-claims']['request_statements_in_answer']==2
assert rows[1]['observations']['wrong-object']['status']=='ok'
assert rows[1]['observations']['wrong-empty-string']['status']=='ok'
assert rows[2]['observations']['multiple-request-claims']['request_statements_in_answer']==1
(O/'gap-proofs.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
