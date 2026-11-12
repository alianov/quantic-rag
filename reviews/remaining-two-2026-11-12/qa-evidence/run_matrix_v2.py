from pathlib import Path
import hashlib,json,shutil,subprocess,time
BASE=Path('/private/tmp/quantic-last-two-v2/source');OUT=Path('/private/tmp/quantic-last-two-qa');original=(BASE/'quantic/agent.py').read_bytes();manifest=json.loads(Path('/private/tmp/quantic-last-two-v2/manifest.json').read_text());IMAGE='quantic-rag-app:review'
assert subprocess.check_output(['docker','image','inspect',IMAGE,'--format','{{.Id}}'],text=True).strip()=='sha256:cb39a41a0cccc4d68011196dcdc05b7776b61503429da6fb8a5bdceef0e07df9'
runner='''import hashlib,pathlib,sys,unittest
assert hashlib.sha256(pathlib.Path('quantic/agent.py').read_bytes()).hexdigest()==sys.argv[1]
result=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:]))
sys.exit(not result.wasSuccessful())
'''
tests={'native_schema':['test_vertex.VertexSettingsTests.test_native_checker_schema_keeps_tools_off_and_original_generation_unchanged'], 'runtime_request_claims':[
 'test_agent.AgentTests.test_request_date_comparison_survives_the_full_checked_answer_path',
 'test_agent.AgentTests.test_checked_claim_renderer_rejects_invalid_fields_markers_and_legacy_free_form',
 'test_agent.AgentTests.test_checked_claim_non_substantive_output_rejects_each_mixed_claim_kind']}
results=[]
for boundary in ['native_schema','runtime_request_claims']:
 selected=[{'id':boundary+'-control','boundary':boundary}]+[candidate for candidate in json.loads((OUT/'candidates.json').read_text()) if candidate['boundary']==boundary and not candidate['invalid_syntax']]
 for candidate in selected:
  ident=candidate['id'];work=OUT/'copies'/ident;shutil.copytree(BASE,work)
  source=(OUT/candidate['mutated_source']).read_bytes() if 'mutated_source' in candidate else original
  (work/'quantic/agent.py').write_bytes(source)
  for name,digest in manifest.items(): assert hashlib.sha256((work/name).read_bytes()).hexdigest()==(hashlib.sha256(source).hexdigest() if name=='quantic/agent.py' else digest),name
  command=['docker','run','--rm','--name','quantic-last-two-'+ident,'--read-only','--network','none','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:mode=1777,size=128m,exec','-e','PYTHONPATH=/workspace:/workspace/tests','-v',str(work)+':/workspace:ro','-w','/workspace',IMAGE,'python','-c',runner,hashlib.sha256(source).hexdigest(),*tests[boundary]]
  started=time.monotonic()
  try: process=subprocess.run(command,capture_output=True,text=True,timeout=25);output=process.stdout+process.stderr;code=process.returncode
  except subprocess.TimeoutExpired as error:
   subprocess.run(['docker','rm','-f','quantic-last-two-'+ident],capture_output=True);output='WATCHDOG_NOT_A_KILL';code=124
  (OUT/(ident+'-v2.log')).write_text(output)
  if code==0:outcome='control_pass' if 'mutated_source' not in candidate else 'SURVIVED'
  elif code==1 and 'FAILED (' in output and ('FAIL:' in output or 'ERROR:' in output):outcome='KILLED'
  else:outcome='HARNESS_ERROR_OR_WATCHDOG'
  results.append({**candidate,'outcome':outcome,'returncode':code,'elapsed_seconds':round(time.monotonic()-started,3),'log':ident+'-v2.log','test_ids':tests[boundary]})
  (OUT/'matrix-v2.json').write_text(json.dumps(results,indent=2)+'\n');print(ident,outcome,flush=True)
  for name,digest in manifest.items(): assert hashlib.sha256((BASE/name).read_bytes()).hexdigest()==digest,name
  shutil.rmtree(work)
  if ident.endswith('-control') and outcome!='control_pass':raise SystemExit('Control failed')
