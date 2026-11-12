import asyncio,json
from unittest.mock import patch
from uuid import uuid4
from quantic import web

async def main():
    web.sessions.clear()
    sid,user,finish=str(uuid4()),{'sub':'same-user'},asyncio.Event()
    private='OLD EMPLOYEE ANSWER'
    body=json.dumps({'sessionId':sid,'message':'Policy question'}).encode()
    async def receive():return {'type':'http.request','body':body,'more_body':False}
    req=web.Request({'type':'http','method':'POST','path':'/api/chat/embed/quantic-chat/stream-chat','headers':[]},receive)
    async def answer(*args,**kwargs):
        await finish.wait()
        return {'status':'ok','answer':private,'citations':[],'trace':[],'snippets':[]}
    with patch.object(web,'employees',return_value=[{'employee_id':'E001'},{'employee_id':'E002'}]),patch.object(web.agent,'answer',side_effect=answer):
        response=await web.widget_chat(req,user)
        first=json.loads((await anext(response.body_iterator)).removeprefix('data: ').strip())
        finish.set()
        await response.answer_task
        await web.run_chat(user,sid,'New request')
        await web.reset(sid,user)
        final=json.loads((await anext(response.body_iterator)).removeprefix('data: ').strip())
        state=web.conversation(user,sid)
        outcome={'first_event':first,'final_event':final,'history_after_reset':state.history,'result_after_reset':state.result,'stale_answer_published':private in final['textResponse']}
        print(json.dumps(outcome,indent=2))
        await response.body_iterator.aclose()
asyncio.run(main())
