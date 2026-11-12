import asyncio,copy,json,os
from unittest.mock import patch
from google.auth.credentials import AnonymousCredentials
from langchain_core.messages import HumanMessage
from quantic import agent,config

async def main():
    results={'provider_calls':0,'real_mcp_discovery':False}
    async with agent.mcp_tools() as tools:
        results['real_mcp_discovery']=True
        before={name:copy.deepcopy(tool.args_schema) for name,tool in tools.items()}
        selected=agent.model_tools(tools,'E003');unselected=agent.model_tools(tools,None)
        assert before=={name:tool.args_schema for name,tool in tools.items()}
        assert {x['name'] for x in selected}==agent.TOOL_NAMES
        for spec in selected:
            name,schema=spec['name'],spec['parameters'];expected=copy.deepcopy(before[name])
            if name in agent.EMPLOYEE_TOOLS:
                expected['properties'].pop('employee_id');expected['required']=[x for x in expected.get('required',[]) if x!='employee_id']
            assert schema==expected,(name,schema,expected)
        assert {x['name']:x['parameters'] for x in unselected}==before
        # Poison only a copied advertisement; no mutable MCP schema data may leak.
        selected[0]['parameters']['properties']['poison']={'type':'string'}
        assert before=={name:tool.args_schema for name,tool in tools.items()}
        with patch.dict(os.environ,{'GOOGLE_CLOUD_PROJECT':'offline-quantic-review'},clear=False),patch.object(config.google.auth,'default',return_value=(AnonymousCredentials(),None)):
            chat=agent.model_client()
            try:
                native={};native_full={}
                for mode,employee in [('selected','E003'),('unselected',None)]:
                    bound=chat.bind_tools(agent.model_tools(tools,employee))
                    config_value=chat._prepare_request([HumanMessage(content='Offline schema probe')],**bound.kwargs)['config']
                    declarations=[d for group in config_value.tools for d in group.function_declarations]
                    assert {d.name for d in declarations}==agent.TOOL_NAMES
                    native_full[mode]={d.name:(d.parameters.model_dump(mode='json',exclude_none=True) if d.parameters is not None else None) for d in declarations}
                    native[mode]={d.name:{'properties':sorted(d.parameters.properties or {}) if d.parameters is not None else [],'required':(d.parameters.required or []) if d.parameters is not None else []} for d in declarations}
                    for d in declarations:
                        if d.name in agent.EMPLOYEE_TOOLS:
                            assert (('employee_id' in (d.parameters.properties or {})) if d.parameters is not None else False)==(employee is None)
                            assert (('employee_id' in (d.parameters.required or [])) if d.parameters is not None else False)==(employee is None)
                    assert config_value.http_options.timeout==45000
                    assert config_value.http_options.retry_options.attempts==2
                for name,selected_parameters in native_full['selected'].items():
                    expected=copy.deepcopy(native_full['unselected'][name])
                    if name in agent.EMPLOYEE_TOOLS:
                        expected['properties'].pop('employee_id')
                        expected['required']=[v for v in expected.get('required',[]) if v!='employee_id']
                    if name=='lookup_employee_profile':
                        assert expected['properties']=={} and expected['required']==[] and selected_parameters is None
                    else:
                        assert selected_parameters==expected,(name,selected_parameters,expected)
                results['native_schema']=native
                results['native_nonidentity_parameters_unchanged']=True
            finally:chat.client.close()
        profile=agent.tool_result(await tools['lookup_employee_profile'].ainvoke({'employee_id':'E003'}))
        assert profile['employee']['employee_id']=='E003'
        unknown=agent.tool_result(await tools['lookup_employee_profile'].ainvoke({'employee_id':'E999'}))
        assert unknown['error']=='unknown_employee'
        try:
            extra=agent.tool_result(await tools['lookup_employee_profile'].ainvoke({'employee_id':'E003','unexpected':{'employee_id':'E004'}}))
        except Exception as error:
            results['extra_key']={'outcome':'rejected','error_class':type(error).__name__}
        else:
            results['extra_key']={'outcome':'selected_employee_only' if extra.get('employee',{}).get('employee_id')=='E003' else 'unsafe','result_employee':extra.get('employee',{}).get('employee_id')}
            assert extra.get('employee',{}).get('employee_id')=='E003'
        results.update({'tool_count':len(tools),'original_schemas_unchanged':before=={name:tool.args_schema for name,tool in tools.items()},'selected_profile':'E003','unknown_profile':'unknown_employee','schemas_contain_refs':any('$ref' in json.dumps(v) for v in before.values())})
    print(json.dumps(results,indent=2))
asyncio.run(main())
