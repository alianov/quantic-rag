from pathlib import Path
import difflib, hashlib, json, shutil
from mutmut import Context, list_mutations, mutate

BASE = Path('/private/tmp/quantic-gap-stream-snapshot-v1')
OUT = Path('/private/tmp/quantic-gap-stream-qa')
manifest = json.loads(Path('/private/tmp/quantic-gap-stream-manifest-v1.json').read_text())
for path, digest in manifest['hashes'].items():
    assert hashlib.sha256((BASE/path).read_bytes()).hexdigest() == digest, path

candidates=[]
for filename, mode in [('quantic/agent.py','gap'),('quantic/web.py','sse')]:
    source=(BASE/filename).read_text()
    lines=source.splitlines()
    if mode=='gap':
        allowed={i for i,line in enumerate(lines) if 'evidence_gaps' in line and i>94 or 'isinstance(gaps' in line or 'policies or records or gaps' in line or 'for gap in gaps' in line or 'Missing from the provided context:' in line}
    else:
        allowed={i for i,line in enumerate(lines) if 111 <= i <=125 and ('started' in line) or 142 <= i <=145 or i>=203 and i<=259}
    for mid in list_mutations(Context(source=source, filename=filename)):
        if mid.line_number not in allowed:
            continue
        mutated, count=mutate(Context(source=source, filename=filename, mutation_id=mid))
        assert count==1
        start = next((i for i, (a, b) in enumerate(zip(source, mutated)) if a != b), min(len(source), len(mutated)))
        suffix = 0
        while suffix < min(len(source), len(mutated)) - start and source[-1-suffix] == mutated[-1-suffix]:
            suffix += 1
        end_old, end_new = len(source)-suffix, len(mutated)-suffix
        changes = [(start, end_old, source[start:end_old], mutated[start:end_new])]
        original_line=lines[mid.line_number]
        if mode=='gap':
            # The old required/OR fields share lines with the newly added field.
            if '"required": ["status"' in original_line:
                line_start=sum(len(x)+1 for x in lines[:mid.line_number])
                field_start=line_start+original_line.index('"evidence_gaps"')
                field_end=field_start+len('"evidence_gaps"')
                if not any(field_start <= a <= field_end or field_start <= b <= field_end for a,b,_,_ in changes):
                    continue
            if 'isinstance(gaps' in original_line:
                line_start=sum(len(x)+1 for x in lines[:mid.line_number])
                start=line_start+original_line.index(' or not isinstance(gaps')
                end=line_start+original_line.index(' or type(app_limits)')
                if not any(start <= a <= end or start <= b <= end for a,b,_,_ in changes):
                    continue
        ident=f'{mode}-native-{len([x for x in candidates if x["mode"]==mode])+1}'
        patch=''.join(difflib.unified_diff(source.splitlines(True),mutated.splitlines(True),fromfile=filename,tofile=filename))
        (OUT/(ident+'.diff')).write_text(patch)
        (OUT/(ident+'.py')).write_text(mutated)
        candidates.append({'id':ident,'mode':mode,'file':filename,'line':mid.line_number+1,'code':original_line,'diff':str(OUT/(ident+'.diff')),'mutated_source':str(OUT/(ident+'.py')),'sha256':hashlib.sha256(mutated.encode()).hexdigest()})
(OUT/'candidates.json').write_text(json.dumps(candidates,indent=2)+'\n')
print(json.dumps({'count':len(candidates),'by_mode':{mode:sum(x['mode']==mode for x in candidates) for mode in ['gap','sse']},'candidates':[{k:x[k] for k in ['id','line','code']} for x in candidates]},indent=2))
