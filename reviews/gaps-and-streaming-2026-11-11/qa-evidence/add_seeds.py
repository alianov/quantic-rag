from pathlib import Path
import difflib,hashlib,json
B=Path('/private/tmp/quantic-gap-stream-snapshot-v1');O=Path('/private/tmp/quantic-gap-stream-qa')
xs=json.loads((O/'candidates.json').read_text())
for x in xs:
    if x['id'] in {'gap-native-11','sse-native-2','sse-native-3','sse-native-18','sse-native-19','sse-native-20'}:
        x['exclude']='unchanged_lines_outside_delta'

def seed(mode,name,before,after):
    file='quantic/agent.py' if mode=='gap' else 'quantic/web.py'
    source=(B/file).read_text()
    assert source.count(before)==1,(name,source.count(before))
    changed=source.replace(before,after,1)
    ident=mode+'-seed-'+name
    (O/(ident+'.diff')).write_text(''.join(difflib.unified_diff(source.splitlines(True),changed.splitlines(True),fromfile=file,tofile=file)))
    (O/(ident+'.py')).write_text(changed)
    xs.append({'id':ident,'mode':mode,'file':file,'diff':str(O/(ident+'.diff')),'mutated_source':str(O/(ident+'.py')),'sha256':hashlib.sha256(changed.encode()).hexdigest(),'explicit_seed':True})
seed('gap','list-guard',' or not isinstance(gaps, list)','')
seed('gap','nonok-guard','if policies or records or gaps or app_limits:','if policies or records or app_limits:')
seed('gap','drop-context','for gap in gaps:','for gap in []:')
seed('gap','raw-context','{claim_text(gap)} Please ask People Operations','{gap} Please ask People Operations')
seed('gap','remove-referral',' Please ask People Operations to confirm the applicable terms.','')
seed('gap','wrong-citation','{claim_text(gap)} Please ask People Operations','{claim_text(gap)} [{citations[0]}] Please ask People Operations')
seed('sse','class-cancel','            await cancel_answer(self.answer_task)\n','')
seed('sse','class-close','            await self.body_iterator.aclose()\n','')
seed('sse','generator-cancel','        finally:\n            await cancel_answer(task)\n\n    return ChatStreamingResponse','        finally:\n            pass\n\n    return ChatStreamingResponse')
seed('sse','early-cancel','    except BaseException:\n        await cancel_answer(task)\n        raise','    except BaseException:\n        raise')
seed('sse','cancel-signal','    task.cancel()\n    await asyncio.gather','    await asyncio.gather')
seed('sse','cancel-join','    await asyncio.gather(task, return_exceptions=True)','    return')
seed('sse','preheader-result','        if task.done():\n            task.result()  # Keep validation failures as HTTP errors before stream headers.','        if task.done():\n            pass')
seed('sse','await-before-ack','            yield "data: " + json.dumps(event) + "\\n\\n"\n            try:','            await task\n            yield "data: " + json.dumps(event) + "\\n\\n"\n            try:')
seed('sse','session-identity','sessions.get((user["sub"], str(body["sessionId"]))) is not state','False')
seed('sse','revision','state.revision != revision + 1','False')
seed('sse','result-identity','state.result is not result','False')
seed('sse','validation-signal','            started.set_result((state, revision))','            pass')
seed('sse','write-identity','async def widget_chat(request: Request, user=Depends(write_user)):','async def widget_chat(request: Request, user=Depends(current_user)):')
(O/'candidates.json').write_text(json.dumps(xs,indent=2)+'\n')
