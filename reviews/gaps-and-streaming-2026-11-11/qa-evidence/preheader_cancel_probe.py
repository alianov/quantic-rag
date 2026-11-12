"""Discriminate a request cancelled while its answer has started, before SSE headers."""
import asyncio,json,unittest
from unittest.mock import patch
from uuid import uuid4
from quantic import web

async def probe():
    web.sessions.clear()
    sid,user=str(uuid4()),{'sub':'cancel-before-header'}
    entered,cancelled=asyncio.Event(),asyncio.Event()
    async def receive():
        return {'type':'http.request','body':json.dumps({'sessionId':sid,'message':'PTO?'}).encode(),'more_body':False}
    request=web.Request({'type':'http','method':'POST','path':'/api/chat/embed/quantic-chat/stream-chat','headers':[]},receive)
    async def answer(*args,**kwargs):
        entered.set()
        try:
            await asyncio.Future()
        finally:
            cancelled.set()
    before=asyncio.all_tasks()
    with patch.object(web,'employees',return_value=[{'employee_id':'E001','name':'Example'}]),patch.object(web.agent,'answer',side_effect=answer):
        request_task=asyncio.create_task(web.widget_chat(request,user))
        try:
            await asyncio.wait_for(entered.wait(),.5)
            assert not request_task.done(),'probe did not catch the preheader window'
            state=web.conversation(user,sid)
            assert state.lock.locked()
            request_task.cancel()
            done,pending=await asyncio.wait({request_task},timeout=.1)
            assert request_task in done,'cancelled request failed to finish cleanup'
            try:
                await request_task
            except asyncio.CancelledError:
                pass
            else:
                raise AssertionError('request cancellation was swallowed')
            assert cancelled.is_set(),'answer kept running after request cancellation'
            assert not state.lock.locked(),'conversation lock remained held'
            assert state.history==[] and state.result=={},'cancelled work entered history'
            assert asyncio.all_tasks()==before,'orphan answer task survived'
            print('PREHEADER_CANCEL_PASS',flush=True)
        finally:
            for task in asyncio.all_tasks()-before:
                task.cancel()
            await asyncio.gather(*(asyncio.all_tasks()-before),return_exceptions=True)
asyncio.run(probe())
