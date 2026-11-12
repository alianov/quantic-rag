import json
import sys
from pathlib import Path
from urllib.parse import urlencode

SDK = '/opt/homebrew/share/google-cloud-sdk/lib'
sys.path[:0] = [SDK, SDK + '/third_party']
from googlecloudsdk.core import properties
from googlecloudsdk.core.credentials import http

properties.VALUES.core.account.Set('support@funnelops.cv')
properties.VALUES.core.project.Set('funnelops-quantic-ai-20261101')
client = http.Http(timeout=30, allow_account_impersonation=False)
base = 'https://monitoring.googleapis.com/v3/projects/funnelops-quantic-ai-20261101/'
out = Path('/private/tmp/quantic-vertex-quota-audit')

def get(label, endpoint, params):
    response, content = client.request(base + endpoint + '?' + urlencode(params), method='GET')
    data = json.loads(content)
    if int(response.status) != 200:
        error = data.get('error', {})
        data = {'http_status': response.status, 'status': error.get('status'), 'message': error.get('message')}
    (out / (label + '.json')).write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps({'label': label, 'http_status': response.status, 'keys': list(data), 'series_count': len(data.get('timeSeries', [])), 'descriptor_count': len(data.get('metricDescriptors', [])), 'has_next_page': bool(data.get('nextPageToken'))}))
    return data

if __name__ == '__main__':
    get('publisher-metric-descriptors', 'metricDescriptors', {
        'filter': 'metric.type = starts_with("aiplatform.googleapis.com/publisher/online_serving/")',
        'pageSize': 1000,
        'fields': 'metricDescriptors(type,displayName,labels(key,description),monitoredResourceTypes),nextPageToken',
    })
    get('quota-metric-descriptors', 'metricDescriptors', {
        'filter': 'metric.type = starts_with("serviceruntime.googleapis.com/quota/")',
        'pageSize': 1000,
        'fields': 'metricDescriptors(type,displayName,labels(key,description),monitoredResourceTypes),nextPageToken',
    })
    for name in ['exceeded', 'rate/net_usage']:
        get('quota-' + name.replace('/', '-'), 'timeSeries', {
            'filter': 'metric.type="serviceruntime.googleapis.com/quota/' + name + '" AND resource.labels.service="aiplatform.googleapis.com"',
            'interval.startTime': '2026-11-12T04:50:00Z',
            'interval.endTime': '2026-11-12T05:00:00Z',
            'pageSize': 1000,
            'view': 'FULL',
        })
