from pathlib import Path
import difflib,hashlib,json
from mutmut import Context,list_mutations,mutate
B=Path('/private/tmp/quantic-single-section-snapshot-v1');O=Path('/private/tmp/quantic-single-section-qa');file='quantic/agent.py';source=(B/file).read_text();lines=source.splitlines()
M=json.loads(Path('/private/tmp/quantic-single-section-manifest-v1.json').read_text())
for path,digest in M['hashes'].items():assert hashlib.sha256((B/path).read_bytes()).hexdigest()==digest,path
xs=[]
for mid in list_mutations(Context(source=source,filename=file)):
 line=lines[mid.line_number]
 mode='schema' if '"minItems": 1, "maxItems": 1' in line else 'runtime' if 'or len(ids) != 1' in line else None
 if mode is None:continue
 changed,count=mutate(Context(source=source,filename=file,mutation_id=mid));assert count==1
 start=next((i for i,(a,b) in enumerate(zip(source,changed)) if a!=b),min(len(source),len(changed)))
 suffix=0
 while suffix < min(len(source),len(changed))-start and source[-1-suffix]==changed[-1-suffix]:suffix+=1
 end=len(source)-suffix
 line_start=sum(len(x)+1 for x in lines[:mid.line_number])
 wanted=line_start+line.index('"minItems"') if mode=='schema' else line_start+line.index('or len(ids)')
 if start < wanted and end < wanted:continue
 ident=mode+'-native-'+str(1+sum(x['mode']==mode for x in xs))
 patch=''.join(difflib.unified_diff(source.splitlines(True),changed.splitlines(True),fromfile=file,tofile=file))
 (O/(ident+'.diff')).write_text(patch);(O/(ident+'.py')).write_text(changed)
 try:compile(changed,file,'exec');invalid=None
 except SyntaxError as e:invalid=str(e)
 xs.append({'id':ident,'mode':mode,'file':file,'line':mid.line_number+1,'code':line,'diff':str(O/(ident+'.diff')),'mutated_source':str(O/(ident+'.py')),'sha256':hashlib.sha256(changed.encode()).hexdigest(),'invalid_syntax':invalid})
def seed(mode,name,before,after):
 assert source.count(before)==1,(name,source.count(before))
 changed=source.replace(before,after,1);ident=mode+'-seed-'+name
 (O/(ident+'.diff')).write_text(''.join(difflib.unified_diff(source.splitlines(True),changed.splitlines(True),fromfile=file,tofile=file)));(O/(ident+'.py')).write_text(changed)
 try:compile(changed,file,'exec');invalid=None
 except SyntaxError as e:invalid=str(e)
 xs.append({'id':ident,'mode':mode,'file':file,'diff':str(O/(ident+'.diff')),'mutated_source':str(O/(ident+'.py')),'sha256':hashlib.sha256(changed.encode()).hexdigest(),'invalid_syntax':invalid,'explicit_seed':True})
seed('schema','remove-minimum',', "minItems": 1, "maxItems": 1',', "maxItems": 1')
seed('schema','remove-maximum',', "minItems": 1, "maxItems": 1',', "minItems": 1')
seed('runtime','remove-cardinality',' or len(ids) != 1','')
seed('runtime','dedup-before-check','text, ids = claim_text(policy["text"]), policy["source_ids"]','text, ids = claim_text(policy["text"]), list(dict.fromkeys(policy["source_ids"]))')
seed('runtime','truncate-before-check','text, ids = claim_text(policy["text"]), policy["source_ids"]','text, ids = claim_text(policy["text"]), policy["source_ids"][:1]')
seed('runtime','allow-empty','len(ids) != 1','len(ids) > 1')
seed('runtime','global-answer-cap','        for policy in policies:\n','        for policy in policies[:1]:\n')
seed('runtime','remove-global-dedup','"citations": list(dict.fromkeys(citations))','"citations": list(citations)')
(O/'candidates.json').write_text(json.dumps(xs,indent=2)+'\n')
print(json.dumps({'count':len(xs),'candidates':[{k:x.get(k) for k in ['id','line','invalid_syntax']} for x in xs]},indent=2))
