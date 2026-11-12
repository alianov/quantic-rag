from pathlib import Path
import ast,copy,hashlib,json,subprocess
B=Path('/private/tmp/quantic-selected-context-snapshot-v1');O=Path('/private/tmp/quantic-selected-context-qa');R=Path('/private/tmp/quantic-fix-eight')
base='a25a1f4ded42e841fe3a49e55575badc41c2b805'
def old(file):return subprocess.check_output(['git','show',base+':'+file],cwd=R)
def functions(data):return {n.name:n for n in ast.parse(data).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
old_functions=functions(old('quantic/agent.py'));new_functions=functions((B/'quantic/agent.py').read_bytes())
unchanged={name:ast.dump(n,include_attributes=False)==ast.dump(new_functions[name],include_attributes=False) for name,n in old_functions.items() if name!='answer'}
assert all(unchanged.values())
condition=ast.dump(ast.parse('if name in EMPLOYEE_TOOLS and employee_id is not None and "employee_id" not in arguments:\n pass').body[0].test,include_attributes=False)
class Normalize(ast.NodeTransformer):
 def visit_If(self,node):
  if ast.dump(node.test,include_attributes=False)==condition:return None
  return self.generic_visit(node)
 def visit_Assign(self,node):
  if len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='bound_model':return ast.parse('bound_model = chat.bind_tools(list(tools.values()))').body[0]
  return self.generic_visit(node)
normalized=Normalize().visit(copy.deepcopy(new_functions['answer']))
answer_rest_equal=ast.dump(normalized,include_attributes=False)==ast.dump(old_functions['answer'],include_attributes=False)
assert answer_rest_equal
files={}
for file in ['quantic/web.py','quantic/auth.py','quantic/usage.py','quantic/config.py','quantic/tools.py','quantic/mcp_server.py','quantic/retrieval.py','requirements.txt','compose.yaml','migrations/002_daily_ai_usage.sql','tests/test_web.py','tests/test_usage.py','static/chat.js','static/widget/anythingllm-chat-widget.min.js','evaluation/cases.json','mock_data/employees.json']:
 content=(B/file).read_bytes();assert old(file)==content,file
 files[file]={'equal_to_base':True,'sha256':hashlib.sha256(content).hexdigest()}
manifest=json.loads(Path('/private/tmp/quantic-selected-context-manifest-v1.json').read_text())
for file,digest in manifest['hashes'].items():assert hashlib.sha256((B/file).read_bytes()).hexdigest()==digest,file
proof={'base':base,'snapshot':str(B),'all_manifest_inputs_verified_after_mutations':len(manifest['hashes']),'unchanged_agent_functions':unchanged,'answer_unchanged_after_normalizing_only_two_delta_sites':answer_rest_equal,'normalizations':['private model_tools advertisement passed to existing bind_tools','new omitted-ID injection block before existing mismatch guard'],'unchanged_files':files,'previous_scores':'No historical79/137 scores aggregated into the new score; source/runtime paths only reused where exact checks above hold.'}
(O/'reuse-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
print(json.dumps({'unchanged_functions':len(unchanged),'normalized_answer_remainder_identical':answer_rest_equal,'unchanged_files':len(files),'manifest_inputs':len(manifest['hashes'])}))
