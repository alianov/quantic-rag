import asyncio,json,os
from unittest.mock import AsyncMock,patch
from google.auth.credentials import AnonymousCredentials
from langchain_core.messages import AIMessage,HumanMessage
from quantic import agent,config
A='c_'+'a'*20;B='c_'+'b'*20;C='c_'+'c'*20
S=lambda cid,text:{'id':cid,'document_id':'OFFLINE','title':'Offline','section':cid,'text':text,'snippet':text,'url':'/api/policies/OFFLINE'}
def checked(claims):return AIMessage(content=json.dumps({'status':'ok','answer':'','policy_claims':claims,'record_claims':[],'evidence_gaps':[],'include_app_limits':False}))
async def main():
    report={'provider_calls':0,'database_calls':0,'negative_cases':[]}
    evidence={A:S(A,'Manager approval is required.'),B:S(B,'Use company equipment.')}
    positive=checked([{'text':'Manager approval is required.','source_ids':[A]},{'text':'Use company equipment.','source_ids':[B]},{'text':'Obtain manager approval before the request is approved.','source_ids':[A]}])
    rendered=agent.render_checked(positive,[],None)
    expected=f'Manager approval is required. [{A}]\n\nUse company equipment. [{B}]\n\nObtain manager approval before the request is approved. [{A}]'
    assert agent.final_payload(rendered)=={'status':'ok','answer':expected,'citations':[A,B]}
    with patch.object(agent,'sources_current',AsyncMock(return_value=True)) as fresh:
        result=await agent.finish(rendered,evidence,[],None)
        assert result['status']=='ok' and result['answer']==expected
        fresh.assert_awaited_once_with([A,B])
    report['positive_split']={'status':result['status'],'answer':result['answer'],'citations':[x['id'] for x in result['citations']],'cross_claim_dedup_retained':True}
    for ids in [[A,A],[A,B],[A,B,C],[],A]:
        with patch.object(agent,'sources_current',AsyncMock()) as fresh:
            rendered=agent.render_checked(checked([{'text':'Manager approval is required.','source_ids':ids}]),[],None)
            assert agent.final_payload(rendered)=={},ids
            result=await agent.finish(rendered,evidence,[],None)
            assert result['status']=='unsupported' and result['citations']==[]
            fresh.assert_not_awaited()
            report['negative_cases'].append({'source_ids':ids,'status':result['status'],'validation':result['trace'],'freshness_queries':0})
    with patch.object(agent,'sources_current',AsyncMock()) as fresh:
        rendered=agent.render_checked(checked([{'text':'A forged source.','source_ids':[C]}]),[],None)
        result=await agent.finish(rendered,evidence,[],None)
        assert result['status']=='unsupported' and result['citations']==[]
        assert result['trace'][-1]['error']=='citation_set'
        fresh.assert_not_awaited()
        report['unknown_single_source_rejected']=True
    with patch.dict(os.environ,{'GOOGLE_CLOUD_PROJECT':'offline-quantic-review'},clear=False),patch.object(config.google.auth,'default',return_value=(AnonymousCredentials(),None)):
        chat=agent.model_client()
        try:
            check=chat.bind(response_mime_type='application/json',response_json_schema=agent.CHECK_SCHEMA)
            request=chat._prepare_request([HumanMessage(content='Offline cardinality schema probe')],**check.kwargs)['config']
            schema=request.response_json_schema['properties']['policy_claims']['items']['properties']['source_ids']
            assert schema=={'type':'array','items':{'type':'string'},'minItems':1,'maxItems':1}
            assert request.tools is None and request.tool_config is None
            assert request.http_options.retry_options.attempts==2 and request.http_options.timeout==45000
            report['native_request']={'source_ids_schema':schema,'tools':None,'tool_config':None,'http_attempts':2,'http_timeout_ms':45000}
        finally:chat.client.close()
    print(json.dumps(report,indent=2))
asyncio.run(main())
