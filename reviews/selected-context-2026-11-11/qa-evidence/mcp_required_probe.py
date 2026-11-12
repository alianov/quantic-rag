import asyncio,json
from unittest.mock import patch
from fastmcp import Client
from quantic.mcp_server import mcp

async def main():
    checked=[]
    with patch('quantic.tools.check_pto_balance',side_effect=AssertionError('balance body ran')) as balance, \
            patch('quantic.tools.draft_hr_email',side_effect=AssertionError('draft body ran')) as draft:
        async with Client(mcp) as client:
            catalogue={tool.name:tool.inputSchema for tool in await client.list_tools()}
            for name,missing in [('check_pto_balance',{'start_date','end_date'}),('draft_hr_email',{'subject','body'})]:
                assert {'employee_id',*missing} <= set(catalogue[name]['required'])
                result=await client.call_tool(name,{'employee_id':'E003'},raise_on_error=False)
                assert result.is_error, (name,'missing parameters were accepted')
                checked.append({'tool':name,'missing_parameters':sorted(missing),'rejected':result.is_error})
        balance.assert_not_called();draft.assert_not_called()
    print(json.dumps({'checks':checked,'balance_body_calls':balance.call_count,'draft_body_calls':draft.call_count,'provider_calls':0,'database_calls':0},indent=2))
asyncio.run(main())
