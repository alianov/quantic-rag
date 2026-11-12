import asyncio,json,os,time
from unittest.mock import patch
from uuid import uuid4
os.environ['APP_ENV']='local'
from quantic import web
async def main():
    first=asyncio.Event();finish=asyncio.Event();messages=[];started=time.monotonic()
    async def answer(*a,**k):
        await finish.wait()
        return {'status':'ok','answer':'VERIFIED ANSWER','citations':[],'snippets':[],'trace':[]}
    body=json.dumps({'sessionId':str(uuid4()),'message':'PTO?'}).encode();read=False
    async def receive():
        nonlocal read
        if not read:
            read=True
            return {'type':'http.request','body':body,'more_body':False}
        await asyncio.Future()
    async def send(message):
        messages.append(message)
        if message['type']=='http.response.body' and b'textResponseChunk' in message.get('body',b''):
            first.set()
    scope={'type':'http','asgi':{'version':'3.0','spec_version':'2.4'},'http_version':'1.1','scheme':'http','method':'POST','path':'/api/chat/embed/quantic-chat/stream-chat','raw_path':b'/api/chat/embed/quantic-chat/stream-chat','query_string':b'','root_path':'','headers':[(b'host',b'127.0.0.1'),(b'origin',b'http://127.0.0.1'),(b'content-type',b'application/json')],'client':('127.0.0.1',12345),'server':('127.0.0.1',80)}
    web.sessions.clear()
    with patch.object(web,'employees',return_value=[{'employee_id':'E001','name':'Synthetic'}]),patch.object(web.agent,'answer',side_effect=answer) as calls:
        task=asyncio.create_task(web.app(scope,receive,send))
        try:
            await asyncio.wait_for(first.wait(),5)
            first_ms=round((time.monotonic()-started)*1000,3)
            before=b''.join(m.get('body',b'') for m in messages)
            assert b'Checking your request' in before and b'VERIFIED ANSWER' not in before and b'Sources' not in before
            assert not task.done() and not finish.is_set()
            assert len(web.sessions)==1 and next(iter(web.sessions.values())).history==[]
            headers=dict(next(m['headers'] for m in messages if m['type']=='http.response.start'))
            assert headers[b'cache-control']==b'no-store, no-transform' and headers[b'x-accel-buffering']==b'no'
            finish.set();await asyncio.wait_for(task,5)
            data=b''.join(m.get('body',b'') for m in messages).decode()
            events=[json.loads(x[6:]) for x in data.strip().split('\n\n')]
            assert len(events)==2 and events[0]['type']=='textResponseChunk' and events[1]['type']=='textResponse'
            assert events[0]['uuid']==events[1]['uuid'] and events[1]['textResponse']=='VERIFIED ANSWER' and events[1]['close'] is True
            calls.assert_awaited_once()
            print(json.dumps({'passed':True,'provider_calls':0,'scope':'Whole FastAPI ASGI app and middleware, blocked fake answer; not public Cloudflare timing','first_feedback_ms_in_process':first_ms,'early_answer_visible':False,'safe_ack_then_final_replacement':True,'sse_no_store_no_transform':True,'x_accel_buffering':'no','remaining_session_locked':next(iter(web.sessions.values())).lock.locked()}))
        finally:
            if not task.done():task.cancel()
            await asyncio.gather(task,return_exceptions=True)
asyncio.run(main())
