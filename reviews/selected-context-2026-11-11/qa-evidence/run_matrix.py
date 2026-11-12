from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, time
BASE=Path(os.environ.get('QUANTIC_QA_SNAPSHOT','/private/tmp/quantic-selected-context-snapshot-v1'))
OUT=Path('/private/tmp/quantic-selected-context-qa')
manifest=json.loads(Path(os.environ.get('QUANTIC_QA_MANIFEST','/private/tmp/quantic-selected-context-manifest-v1.json')).read_text())
mode=sys.argv[1]
phase=sys.argv[2] if len(sys.argv)>2 else 'native'
candidates=[x for x in json.loads((OUT/'candidates.json').read_text()) if x['mode']==mode and not x.get('exclude') and not x.get('invalid_syntax') and (phase=='recheck' or bool(x.get('explicit_seed')) == (phase=='seed'))]
if len(sys.argv)>3:
    ids=set(sys.argv[3].split(','))
    candidates=[x for x in candidates if x['id'] in ids]
    assert {x['id'] for x in candidates}==ids
results=[]
for candidate in [{'id':mode+'-'+phase+'-control','mode':mode,'file':'quantic/agent.py'},*candidates]:
    directory=OUT/'copies'/(phase+'-'+candidate['id'])
    shutil.copytree(BASE,directory)
    if 'mutated_source' in candidate:
        (directory/candidate['file']).write_bytes(Path(candidate['mutated_source']).read_bytes())
    for path,digest in manifest['hashes'].items():
        if path==candidate['file'] and 'sha256' in candidate:
            digest=candidate['sha256']
        assert hashlib.sha256((directory/path).read_bytes()).hexdigest()==digest,path
    logdir=OUT/'logs'/(phase+'-'+candidate['id'])
    logdir.mkdir(parents=True)
    environment={**os.environ,'QUANTIC_QA_LOG_DIR':str(logdir)}
    start=time.monotonic()
    result=subprocess.run([sys.executable,str(OUT/'docker_runner.py'),mode],cwd=directory,env=environment,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (logdir/'wrapper.log').write_text(result.stdout)
    record={**candidate,'returncode':result.returncode,'elapsed_seconds':round(time.monotonic()-start,3),'log':str(logdir/'wrapper.log')}
    if 'WATCHDOG_NOT_A_KILL' in result.stdout:
        record['outcome']='watchdog_needs_recheck'
    elif result.returncode==0:
        record['outcome']='control_pass' if 'mutated_source' not in candidate else 'survived_needs_triage'
    elif 'FAILED (' in result.stdout and ('FAIL:' in result.stdout or 'ERROR:' in result.stdout):
        record['outcome']='killed_by_test'
    else:
        record['outcome']='harness_or_import_error_needs_triage'
    results.append(record)
    (OUT/(mode+'-'+phase+'-results.json')).write_text(json.dumps(results,indent=2)+'\n')
    print(candidate['id'],record['outcome'],record['elapsed_seconds'],flush=True)
    shutil.rmtree(directory)
    if candidate['id'].endswith('-control') and result.returncode!=0:
        raise SystemExit('Mutation control failed; stopped')
