import asyncio,json
from unittest.mock import patch
from uuid import uuid4
from quantic import web

async def main():
    web.sessions.clear(); sid,user=str(uuid4()),{'sub':'same-user'}
    body=json.dumps({'sessionId':sid,'message':'Policy question'}).encode()
    async def request_receive():return {'type':'http.request','body':body,'more_body':False}
    request=web.Request({'type':'http','method':'POST','path':'/api/chat/embed/quantic-chat/stream-chat','headers':[]},request_receive)
    cancelled,first=asyncio.Event(),asyncio.Event()
    sent=[]
    async def answer(*args,**kwargs):
        try:await asyncio.Future()
        finally:cancelled.set()
    async def send(message):
        sent.append(message)
        if message['type']=='http.response.body':first.set()
    async def receive():
        await first.wait()
        return {'type':'http.disconnect'}
    with patch.object(web,'employees',return_value=[{'employee_id':'E001'}]),patch.object(web.agent,'answer',side_effect=answer):
        response=await web.widget_chat(request,user)
        await asyncio.wait_for(response({'type':'http','asgi':{'spec_version':'2.3'}},receive,send),1)
        state=web.conversation(user,sid)
        print(json.dumps({'cancelled':cancelled.is_set(),'answer_task_done':response.answer_task.done(),'lock_released':not state.lock.locked(),'history':state.history,'result':state.result,'frames':[{k:v.decode() if isinstance(v,bytes) else v for k,v in x.items()} for x in sent if x['type']=='http.response.body']},indent=2))
        assert cancelled.is_set() and response.answer_task.done() and not state.lock.locked()
        assert state.history==[] and state.result=={}
asyncio.run(main())
