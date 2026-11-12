from pathlib import Path
import ast,difflib,hashlib,json
from mutmut import Context,list_mutations,mutate
B=Path('/private/tmp/quantic-selected-context-snapshot-v1');O=Path('/private/tmp/quantic-selected-context-qa')
M=json.loads(Path('/private/tmp/quantic-selected-context-manifest-v1.json').read_text())
for path,digest in M['hashes'].items():assert hashlib.sha256((B/path).read_bytes()).hexdigest()==digest,path
file='quantic/agent.py';source=(B/file).read_text();lines=source.splitlines();tree=ast.parse(source)
helper=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='model_tools')
advertisement=set(range(helper.lineno-1,helper.end_lineno))|{i for i,l in enumerate(lines) if 'bound_model = chat.bind_tools(model_tools' in l}
identity={i for i,l in enumerate(lines) if 'if name in EMPLOYEE_TOOLS and employee_id is not None and "employee_id" not in arguments:' in l or 'arguments = {**arguments, "employee_id": employee_id}' in l or 'if name in EMPLOYEE_TOOLS and (employee_id is None or arguments.get("employee_id") != employee_id)' in l}
xs=[]
for mid in list_mutations(Context(source=source,filename=file)):
 if mid.line_number not in advertisement|identity:continue
 changed,count=mutate(Context(source=source,filename=file,mutation_id=mid));assert count==1
 mode='advertisement' if mid.line_number in advertisement else 'identity'
 ident=mode+'-native-'+str(1+sum(x['mode']==mode for x in xs))
 patch=''.join(difflib.unified_diff(source.splitlines(True),changed.splitlines(True),fromfile=file,tofile=file))
 (O/(ident+'.diff')).write_text(patch);(O/(ident+'.py')).write_text(changed)
 try:compile(changed,file,'exec');invalid=None
 except SyntaxError as e:invalid=str(e)
 xs.append({'id':ident,'mode':mode,'file':file,'line':mid.line_number+1,'code':lines[mid.line_number],'diff':str(O/(ident+'.diff')),'mutated_source':str(O/(ident+'.py')),'sha256':hashlib.sha256(changed.encode()).hexdigest(),'invalid_syntax':invalid})
(O/'candidates.json').write_text(json.dumps(xs,indent=2)+'\n')
print(json.dumps({'count':len(xs),'by_mode':{m:sum(x['mode']==m for x in xs) for m in ['advertisement','identity']},'candidates':[{k:x[k] for k in ['id','line','code','invalid_syntax']} for x in xs]},indent=2))
