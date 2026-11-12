import json
import re
from pathlib import Path


def safe_errors(error):
    queue, seen, rows = [error], set(), []
    while queue:
        current = queue.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        queue.extend(getattr(current, 'exceptions', ()))
        cause = getattr(current, '__cause__', None)
        if cause is not None:
            queue.append(cause)
        raw = getattr(current, 'response_json', None)
        body = raw.get('error', raw) if isinstance(raw, dict) else {}
        code = body.get('code', getattr(current, 'code', None))
        row = {'error': type(current).__name__}
        if type(code) is int:
            row['code'] = code
        if isinstance(body.get('status'), str):
            row['status'] = body['status'][:100]
        if code == 429:
            message = body.get('message', getattr(current, 'message', ''))
            if isinstance(message, str):
                message = re.sub(r'(?i)Bearer\s+\S+|\bya29\.[\w.-]+|\bAIza[\w-]+|\beyJ[\w-]+\.[\w-]+\.[\w-]+', '[redacted]', message)
                row['message'] = message[:1500]
            details = []
            for detail in body.get('details', []):
                if not isinstance(detail, dict):
                    continue
                kind = detail.get('@type', '').rsplit('/', 1)[-1]
                if kind == 'google.rpc.RetryInfo':
                    details.append({'type': kind, 'retryDelay': detail.get('retryDelay')})
                if kind == 'google.rpc.ErrorInfo':
                    metadata = detail.get('metadata', {})
                    details.append({'type': kind, 'reason': detail.get('reason'), 'domain': detail.get('domain'),
                        'metadata': {key: str(metadata[key])[:300] for key in
                        ('service', 'consumer', 'quota_metric', 'quota_limit', 'quota_location', 'quota_limit_value', 'model', 'location') if key in metadata}})
                if kind == 'google.rpc.QuotaFailure':
                    details.append({'type': kind, 'violations': [{key: value[key] for key in
                        ('quotaMetric', 'quotaId', 'quotaValue', 'quotaDimensions', 'subject', 'description') if key in value}
                        for value in detail.get('violations', [])[:20] if isinstance(value, dict)]})
            if details:
                row['details'] = details
        headers = getattr(getattr(current, 'response', None), 'headers', {})
        if headers:
            request_ids = {name: str(headers[name])[:300] for name in
                ('x-goog-request-id', 'x-request-id', 'x-cloud-trace-context', 'traceparent') if name in headers}
            if request_ids:
                row['request_ids'] = request_ids
        rows.append(row)
    return rows


def install_observer(path):
    from langchain_core.callbacks import BaseCallbackHandler
    from quantic import agent

    output = Path(path)
    events = []
    with output.open('x') as stream:
        stream.write('[]\n')

    def save(event):
        events.append(event)
        output.write_text(json.dumps(events, indent=2)+'\n')

    class Observe(BaseCallbackHandler):
        def on_chat_model_start(self, serialized, messages, **kwargs):
            save({'type': 'model_start', 'run_id': str(kwargs.get('run_id')),
                  'messages': sum(len(batch) for batch in messages),
                  'content_characters': sum(len(json.dumps(message.content)) for batch in messages for message in batch)})

        def on_llm_error(self, error, **kwargs):
            save({'type': 'model_error', 'run_id': str(kwargs.get('run_id')), 'causes': safe_errors(error)})

        def on_llm_end(self, response, **kwargs):
            message = response.generations[0][0].message
            usage = getattr(message, 'usage_metadata', None) or {}
            save({'type': 'model_end', 'run_id': str(kwargs.get('run_id')),
                  'usage': {key: usage[key] for key in ('input_tokens', 'output_tokens', 'total_tokens') if key in usage}})

    original = agent.model_client

    def observed_client():
        client = original()
        client.callbacks = [*(client.callbacks or []), Observe()]
        return client

    agent.model_client = observed_client
