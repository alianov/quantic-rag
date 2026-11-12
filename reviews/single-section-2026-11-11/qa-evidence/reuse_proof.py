from pathlib import Path
import ast,copy,hashlib,json,subprocess
B=Path('/private/tmp/quantic-single-section-snapshot-v2');O=Path('/private/tmp/quantic-single-section-qa');R=Path('/private/tmp/quantic-fix-eight')
base='7483265e74477948d177e2025077e2bf47002494'
def old(file):return subprocess.check_output(['git','show',base+':'+file],cwd=R)
def functions(data):return {n.name:n for n in ast.parse(data).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
original=functions(old('quantic/agent.py'));current=functions((B/'quantic/agent.py').read_bytes())
unchanged={name:ast.dump(n,include_attributes=False)==ast.dump(current[name],include_attributes=False) for name,n in original.items() if name!='render_checked'}
assert all(unchanged.values())
class Normalize(ast.NodeTransformer):
 def visit_Compare(self,node):
  if ast.dump(node,include_attributes=False)==ast.dump(ast.parse('len(ids) != 1',mode='eval').body,include_attributes=False):return ast.parse('not ids',mode='eval').body
  return self.generic_visit(node)
 def visit_Expr(self,node):
  if ast.dump(node,include_attributes=False)==ast.dump(ast.parse('citations.extend(ids)').body[0],include_attributes=False):return [ast.parse('ids = list(dict.fromkeys(ids))').body[0],node]
  return self.generic_visit(node)
normalized=Normalize().visit(copy.deepcopy(current['render_checked']))
same=ast.dump(normalized,include_attributes=False)==ast.dump(original['render_checked'],include_attributes=False);assert same
files={}
for file in ['quantic/web.py','quantic/auth.py','quantic/usage.py','quantic/config.py','quantic/tools.py','quantic/mcp_server.py','quantic/retrieval.py','requirements.txt','compose.yaml','migrations/002_daily_ai_usage.sql','tests/test_web.py','tests/test_usage.py','static/chat.js','static/widget/anythingllm-chat-widget.min.js','evaluation/cases.json','mock_data/employees.json']:
 data=(B/file).read_bytes();assert data==old(file),file
 files[file]={'equal_to_base':True,'sha256':hashlib.sha256(data).hexdigest()}
versions={}
for version in ['v1','v2']:
 M=json.loads(Path('/private/tmp/quantic-single-section-manifest-'+version+'.json').read_text());snapshot=Path(M['snapshot'])
 for file,digest in M['hashes'].items():assert hashlib.sha256((snapshot/file).read_bytes()).hexdigest()==digest,(version,file)
 versions[version]={'manifest_inputs_verified':len(M['hashes']),'agent_sha256':hashlib.sha256((snapshot/'quantic/agent.py').read_bytes()).hexdigest()}
assert versions['v1']['agent_sha256']==versions['v2']['agent_sha256']
p={'base':base,'final_snapshot':str(B),'unchanged_functions':unchanged,'renderer_identical_after_normalizing_only_cardinality_and_per_claim_dedup':same,'normalizations':['len(ids)!=1 to prior nonempty list guard','restore prior per-claim duplicate filtering before accumulating global citations'],'unchanged_files':files,'snapshot_versions':versions,'prior_scores':'Prior79/46/137 remain historical. This fresh matrix counts only new cardinality schema/runtime boundaries plus directly necessary global source-reuse validation.'}
(O/'reuse-proof.json').write_text(json.dumps(p,indent=2)+'\n')
print('unchanged helpers',len(unchanged),'files',len(files),'renderer normalized identical',same)
