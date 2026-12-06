"""Read-only connection discovery gate for fabric-cicd 1.5.0.
Not the upstream deployment engine or a binding/refresh validation tool.
"""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from uuid import UUID
import yaml

BASE = 'https://api.fabric.microsoft.com/v1/connections'

class CheckError(Exception):
    pass

class UniqueLoader(yaml.SafeLoader):
    pass

def unique_mapping(loader, node):
    loader.flatten_mapping(node)
    out = {}
    for k, v in node.value:
        key = loader.construct_object(k)
        if not isinstance(key, str) or key in out:
            raise CheckError('YAML keys must be unique strings')
        out[key] = loader.construct_object(v)
    return out
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)

def guid(value):
    if not isinstance(value, str):
        raise CheckError('Expected a GUID string')
    try:
        parsed = UUID(value)
    except ValueError:
        raise CheckError('Invalid connection GUID') from None
    if str(parsed) != value.lower() or parsed.int == 0:
        raise CheckError('Expected a nonzero hyphenated GUID')
    return str(parsed)

def mapping(x, label):
    if not isinstance(x, dict):
        raise CheckError(f'{label}: expected a mapping')
    return x

def resolve(config, environment, models):
    """Conservative subset: explicit model scope; no ambiguous environment maps."""
    binding = mapping(mapping(config, 'parameter.yml').get('semantic_model_binding'), 'semantic_model_binding')
    default = binding.get('default')
    entries = binding.get('models', [])
    if not isinstance(entries, list):
        raise CheckError('models must be a list')
    explicit = {}
    for entry in entries:
        entry = mapping(entry, 'model entry')
        names = entry.get('semantic_model_name')
        names = [names] if isinstance(names, str) else names
        if not isinstance(names, list) or not names:
            raise CheckError('Missing model name')
        for name in names:
            if not isinstance(name, str) or not name.strip() or name in explicit:
                raise CheckError('Invalid or duplicate explicit model name')
            explicit[name] = entry
    result = {}
    for model in models:
        entry = explicit.get(model, default)
        if entry is None:
            raise CheckError(f'{model}: no binding mapping')
        values = mapping(mapping(entry, model).get('connection_id'), 'connection_id')
        all_keys = [key for key in values if key.upper() == '_ALL_']
        if all_keys and len(values) != 1:
            raise CheckError(f'{model}: mixed _ALL_ and environment keys; use an unambiguous mapping')
        key = all_keys[0] if all_keys else environment
        if key not in values:
            raise CheckError(f'{model}: no exact mapping for {environment}')
        ids = values[key]
        ids = [ids] if isinstance(ids, str) else ids
        if not isinstance(ids, list) or not ids:
            raise CheckError(f'{model}: empty or invalid connection list')
        normalized = [guid(i) for i in ids]
        if len(set(normalized)) != len(normalized):
            raise CheckError(f'{model}: duplicate connection IDs')
        result[model] = normalized
    return result

def safe_url(url):
    u = urlsplit(url)
    if u.scheme != 'https' or u.netloc != 'api.fabric.microsoft.com' or u.path != '/v1/connections' or u.fragment:
        raise CheckError('Unexpected continuation URI; refusing to send credentials')
    return url

def enumerate_pages(fetch, max_pages=100):
    url = BASE
    seen, locations = set(), {}
    for page in range(1, max_pages + 1):
        safe_url(url)
        if url in seen:
            raise CheckError('Repeated continuation URI')
        seen.add(url)
        response = mapping(fetch(url), 'API response')
        entries = response.get('value')
        if not isinstance(entries, list):
            raise CheckError('Missing connection value array')
        for entry in entries:
            identifier = guid(mapping(entry, 'connection').get('id'))
            locations.setdefault(identifier, page)
        uri = response.get('continuationUri')
        token = response.get('continuationToken')
        if uri:
            if not isinstance(uri, str):
                raise CheckError('Invalid continuation URI')
            url = safe_url(uri)
        elif token:
            if not isinstance(token, str):
                raise CheckError('Invalid continuation token')
            # The API can return percent-encoded tokens. Use continuationUri
            # when present; token-only responses use a decoded opaque token.
            from urllib.parse import unquote
            url = BASE + '?' + urlencode({'continuationToken': unquote(token)})
        else:
            return locations, page
    raise CheckError('Page limit reached; discovery incomplete')

def evaluate(bindings, locations):
    rows = []
    for model, ids in bindings.items():
        for identifier in ids:
            page = locations.get(identifier)
            status = 'NOT_VISIBLE' if page is None else 'LATER_PAGE_BLOCK' if page > 1 else 'PAGE_ONE_VISIBLE'
            rows.append((model, identifier, page, status))
    return rows

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def live_fetch(token):
    opener = build_opener(NoRedirect())
    def fetch(url):
        try:
            req = Request(safe_url(url), headers={'Authorization': 'Bearer ' + token, 'Accept':'application/json'}, method='GET')
            with opener.open(req, timeout=30) as response:
                return json.load(response)
        except HTTPError as e:
            retry = e.headers.get('Retry-After')
            raise CheckError(f'GET connections HTTP {e.code}' + (f'; Retry-After: {retry}' if retry and retry.isdigit() else '') + '; discovery incomplete') from None
        except (URLError, TimeoutError, ValueError):
            raise CheckError('Connection enumeration failed; discovery incomplete') from None
    return fetch

def fixture_fetch(path):
    pages = json.loads(Path(path).read_text(encoding='utf-8'))
    pages = mapping(pages, 'fixture pages')
    def fetch(url):
        if url not in pages:
            raise CheckError('Synthetic fixture missing requested page')
        return pages[url]
    return fetch

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--parameter', required=True)
    p.add_argument('--environment', required=True)
    p.add_argument('--model', action='append', required=True, help='Repeat for every intended in-scope model requiring binding')
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--fixture', help='Offline synthetic API response pages')
    source.add_argument('--live', action='store_true', help='GET only; uses FABRIC_ACCESS_TOKEN from deployment identity')
    args = p.parse_args(argv)
    try:
        config = yaml.load(Path(args.parameter).read_text(encoding='utf-8'), Loader=UniqueLoader)
        bindings = resolve(config, args.environment, args.model)
        if args.live:
            token = os.environ.get('FABRIC_ACCESS_TOKEN')
            if not token:
                raise CheckError('FABRIC_ACCESS_TOKEN is missing; use the actual deployment identity')
            fetch = live_fetch(token)
        else:
            fetch = fixture_fetch(args.fixture)
        locations, count = enumerate_pages(fetch)
        rows = evaluate(bindings, locations)
        print(('LIVE GET ONLY' if args.live else 'SYNTHETIC FIXTURE ONLY') + f' | {count} page(s) read')
        for model, identifier, page, status in rows:
            print(f'{model} | {identifier} | page={page if page else "-"} | {status}')
        blocked = any(r[3] != 'PAGE_ONE_VISIBLE' for r in rows)
        print('BLOCK: discovery gate failed' if blocked else 'PASS: page-one visibility only; binding and refresh NOT verified')
        return 2 if blocked else 0
    except (CheckError, OSError, ValueError, yaml.YAMLError) as exc:
        # Do not echo raw YAML or server response contents.
        print('BLOCK: ' + (str(exc) if isinstance(exc, CheckError) else 'invalid input or unreadable response'), file=sys.stderr)
        return 3

if __name__ == '__main__':
    sys.exit(main())
