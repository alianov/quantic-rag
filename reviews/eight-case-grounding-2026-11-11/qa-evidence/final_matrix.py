from pathlib import Path
import ast,hashlib,json,shutil,subprocess,sys,time
source=Path(sys.argv[1]).resolve();root=Path('/private/tmp/quantic-eight-grounding-qa');out=root/'final-matrix';out.mkdir(exist_ok=False)
original=(source/'quantic/agent.py').read_bytes()
assert original==(Path('/private/tmp/quantic-eight-grounding-review-snapshot-v1-i9g0d5sq')/'quantic/agent.py').read_bytes(),'Runtime source changed: regenerate the scoped mutants before use'
items=[]
for boundary in ('publication','packet'):
 for mutant in json.loads((root/(boundary+'-mutants.json')).read_text()):
  items.append(dict(id=boundary+'-native-'+str(mutant['id']),boundary=boundary,diff=mutant['diff'],test='test_' if boundary=='publication' else 'test_unbound_check_uses_full_evidence_and_filtered_candidate_to_correct_extra_claim',native_status=mutant['status']))
for seed in json.loads((root/'seed-results.json').read_text()):
 items.append(dict(id=seed['id'],boundary=seed['boundary'],diff=Path(seed['diff']).read_text(),test=seed['test'],prior_status=seed['status']))
results=[];seen={}
for item in items:
 name=item['id'];target=out/name;shutil.copytree(source,target,ignore=shutil.ignore_patterns('.git','__pycache__','.mutmut-cache*'))
 patch=out/(name+'.diff');patch.write_text(item['diff'])
 subprocess.run(['patch','--batch','--forward','-p0','-i',str(patch)],cwd=target,check=True,capture_output=True,text=True)
 mutated=(target/'quantic/agent.py').read_bytes();digest=hashlib.sha256(mutated).hexdigest()
 result={key:value for key,value in item.items() if key!='diff'}
 result.update(diff=str(patch),source_sha256=digest)
 if digest in seen:
  result.update(status='duplicate_excluded',duplicate_of=seen[digest]);results.append(result)
  shutil.rmtree(target)
 elif name=='publication-native-17':
  seen[digest]=name;result.update(status='cosmetic_excluded',reason='Only private caught ValueError message changes; public validation code and decisions unchanged.');results.append(result);shutil.rmtree(target)
 else:
  seen[digest]=name;log=out/(name+'.log');started=time.monotonic()
  with log.open('w') as stream:
   run=subprocess.run(['python3',str(root/'docker_unittest.py'),'discover','-s','tests','-p','test_agent.py','-k',item['test']],cwd=target,stdout=stream,stderr=subprocess.STDOUT)
  output=log.read_text()
  if 'Ran 0 tests' in output or 'hash mismatch' in output:status='invalid_harness'
  else:status='killed' if run.returncode else 'survived'
  result.update(status=status,returncode=run.returncode,elapsed_seconds=round(time.monotonic()-started,3),log=str(log))
  results.append(result)
 print(json.dumps(result),flush=True)
 (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
summary={boundary:{status:sum(x['boundary']==boundary and x['status']==status for x in results) for status in sorted(set(x['status'] for x in results))} for boundary in ('publication','packet','shared_budget')}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
