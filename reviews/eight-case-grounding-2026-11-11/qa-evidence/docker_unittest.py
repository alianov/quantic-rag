from pathlib import Path
import os,sys
source=Path.cwd().resolve()
expected=__import__("hashlib").sha256((source/"quantic/agent.py").read_bytes()).hexdigest()
program="import hashlib,os,signal,runpy,sys; assert hashlib.sha256(open('/workspace/quantic/agent.py','rb').read()).hexdigest()==sys.argv.pop(1), 'source hash mismatch'; signal.signal(signal.SIGALRM,lambda *_:os._exit(124)); signal.alarm(8); sys.argv=['unittest',*sys.argv[1:]]; runpy.run_module('unittest',run_name='__main__')"
command=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:mode=1777,size=128m,exec',
         '-v',f'{source}:/workspace:ro','-w','/workspace','-e','PYTHONPATH=/workspace',
         '-e','PYTHONDONTWRITEBYTECODE=1','quantic-rag-app:review','python','-c',program,expected,*sys.argv[1:]]
os.execvp(command[0],command)
