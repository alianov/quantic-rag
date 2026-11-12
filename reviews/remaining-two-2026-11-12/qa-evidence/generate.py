from pathlib import Path
import difflib, hashlib, json
from mutmut import Context, list_mutations, mutate
BASE=Path('/private/tmp/quantic-last-two-v1/source');OUT=Path('/private/tmp/quantic-last-two-qa');FILE='quantic/agent.py';source=(BASE/FILE).read_text();lines=source.splitlines(True)
manifest=json.loads(Path('/private/tmp/quantic-last-two-v1/manifest.json').read_text())
assert hashlib.sha256(Path('/private/tmp/quantic-last-two-v1/manifest.json').read_bytes()).hexdigest()=='7836fc066e723c44df5ca6c6f440ee597f30069ad1e8a9fa46f98c402214b468'
for path,digest in manifest.items(): assert hashlib.sha256((BASE/path).read_bytes()).hexdigest()==digest,path
candidates=[]
def save(ident,boundary,changed,origin,line=None):
 assert changed!=source
 patch=''.join(difflib.unified_diff(source.splitlines(True),changed.splitlines(True),fromfile=FILE,tofile=FILE))
 (OUT/(ident+'.diff')).write_text(patch);(OUT/(ident+'.py')).write_text(changed)
 try:compile(changed,FILE,'exec');invalid=None
 except SyntaxError as error:invalid=str(error)
 candidates.append(dict(id=ident,boundary=boundary,file=FILE,origin=origin,line=line,diff=ident+'.diff',mutated_source=ident+'.py',source_sha256=hashlib.sha256(changed.encode()).hexdigest(),invalid_syntax=invalid))
for mid in list_mutations(Context(source=source,filename=FILE)):
 line=lines[mid.line_number];boundary=None;span=None
 if '"required": ["status"' in line:
  span=(line.index('"request_claims"'),line.index('"request_claims"')+len('"request_claims"'));boundary='native_schema'
 elif line.strip()=='"request_claims": {"type": "array", "items": {"type": "string"}},':
  span=(0,len(line));boundary='native_schema'
 elif 'requests = parsed["request_claims"]' in line:
  span=(0,len(line));boundary='runtime_request_claims'
 elif 'not isinstance(requests, list)' in line:
  start=line.index('or not isinstance(requests, list)');span=(start,start+len('or not isinstance(requests, list)'));boundary='runtime_request_claims'
 if boundary is None: continue
 changed,count=mutate(Context(source=source,filename=FILE,mutation_id=mid));assert count==1
 a=next((i for i,(old,new) in enumerate(zip(source,changed)) if old!=new),min(len(source),len(changed)))
 suffix=0
 while suffix<min(len(source),len(changed))-a and source[-1-suffix]==changed[-1-suffix]:suffix+=1
 b=len(source)-suffix;offset=sum(len(value) for value in lines[:mid.line_number])
 if b<offset+span[0] or a>offset+span[1]:continue
 save(boundary+'-native-'+str(1+sum(c['boundary']==boundary for c in candidates)),boundary,changed,'mutmut2.5.1',mid.line_number+1)
def seed(name,old,new,boundary='runtime_request_claims'):
 assert source.count(old)==1,(name,source.count(old));save('seed-'+name,boundary,source.replace(old,new,1),'directed_seed')
seed('drop-all-request-claims','for request in requests:','for request in ():')
seed('truncate-request-claims','for request in requests:','for request in requests[:1]:')
seed('duplicate-request-claims','for request in requests:','for request in requests + requests:')
seed('wrong-provenance','Based on the requested dates: {claim_text(request)}','According to lookup_employee_profile (synthetic data): {claim_text(request)}')
seed('bypass-claim-text','Based on the requested dates: {claim_text(request)}','Based on the requested dates: {request}')
seed('default-missing-request-field','requests = parsed["request_claims"]','requests = parsed.get("request_claims", [])')
seed('remove-request-list-guard',' or not isinstance(requests, list)','')
seed('allow-requests-in-non-ok','policies or records or requests or gaps or app_limits','policies or records or gaps or app_limits')
seed('drop-native-required-request',', "request_claims", "evidence_gaps"',', "evidence_gaps"','native_schema')
(OUT/'candidates.json').write_text(json.dumps(candidates,indent=2)+'\n')
print(json.dumps({'candidates':len(candidates),'native_schema':sum(c['boundary']=='native_schema' for c in candidates),'runtime':sum(c['boundary']=='runtime_request_claims' for c in candidates),'invalid_syntax':sum(bool(c['invalid_syntax']) for c in candidates)},indent=2))
