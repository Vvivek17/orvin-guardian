"""Review a diff through an existing Guardian workspace. Standard library only.

Exit 0: focused policy pass; 1: hold; 2: needs review, incomplete context, or error.
No repository code or model-generated patch is executed. Tokens stay in environment.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_server(value):
    value = value.rstrip('/')
    parsed = urlparse(value)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('Server URL must not contain credentials, a query, or a fragment.')
    if parsed.scheme != 'https' and not (parsed.scheme == 'http' and parsed.hostname in {'localhost', '127.0.0.1', '::1'}):
        raise ValueError('Use HTTPS for a remote server; HTTP is allowed only for loopback.')
    if not parsed.hostname:
        raise ValueError('A server hostname is required.')
    return value


def incomplete_diff(diff):
    non_text = re.search(r'(?m)^(?:Binary files |GIT binary patch|Submodule |diff --cc |diff --combined )', diff)
    file_blocks = len(re.findall(r'(?m)^diff --git ', diff))
    text_headers = len(re.findall(r'(?m)^--- ', diff))
    return bool(non_text) or bool(file_blocks and file_blocks != text_headers)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--diff', required=True, help='Path to a complete unified diff')
    parser.add_argument('--service', required=True)
    parser.add_argument('--environment', choices=['production', 'staging', 'development'], default='production')
    parser.add_argument('--title', default='CI preflight review')
    parser.add_argument('--server', default=os.getenv('GUARDIAN_SERVER_URL', 'http://localhost:8000'))
    parser.add_argument('--output', default='guardian-preflight', help='Output filename prefix')
    parser.add_argument('--context-incomplete', action='store_true', help='Require human review for omitted external context')
    parser.add_argument('--ai', action='store_true', help='Request advisory AI narratives; off by default')
    args = parser.parse_args(argv)
    token = os.getenv('GUARDIAN_SESSION_TOKEN', '').strip()
    if not token:
        print('Set GUARDIAN_SESSION_TOKEN privately to the bearer token of the existing workspace.', file=sys.stderr)
        return 2
    try:
        server = validate_server(args.server)
        path = Path(args.diff)
        if path.stat().st_size > 180000:
            raise ValueError('Diff file exceeds the bounded reviewer limit.')
        diff = path.read_text(encoding='utf-8-sig').strip()
        if not diff or len(diff) > 45000:
            raise ValueError('Provide a non-empty complete unified diff of at most 45,000 characters.')
        opener = build_opener(NoRedirect())
        def request(route, body=None):
            req = Request(server + route, data=json.dumps(body).encode() if body is not None else None,
                          headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
            with opener.open(req, timeout=90) as response:
                payload = response.read(2_000_001)
                if len(payload) > 2_000_000:
                    raise ValueError('Server response exceeded the client limit.')
                return payload.decode('utf-8')
        run = json.loads(request('/api/reviews', {'title': args.title, 'diff': diff, 'service': args.service,
                          'environment': args.environment, 'memory_enabled': True, 'use_ai': args.ai,
                          'context_incomplete': args.context_incomplete or incomplete_diff(diff)}))
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.with_suffix('.json').write_text(json.dumps(run, indent=2), encoding='utf-8')
        report = request('/api/reviews/' + run['id'] + '/report')
        output.with_suffix('.md').write_text(report, encoding='utf-8')
        gate = run.get('release_gate')
        if not isinstance(gate, dict) or gate.get('exit_code') not in (0, 1, 2):
            raise ValueError('Server does not expose the current release-gate contract. Upgrade the server.')
        print(f"Guardian: {gate['status']} | priority {run['risk_index']}/100 | memory {run['memory_source']}")
        print(f"Evidence: {output.with_suffix('.json')} and {output.with_suffix('.md')}")
        return gate['exit_code']
    except HTTPError as e:
        print(f'Guardian returned HTTP {e.code}; no clean CI pass is claimed.', file=sys.stderr)
    except (OSError, ValueError, KeyError, URLError):
        print('Guardian preflight could not complete. Check the diff, server, workspace token, and model/provider state. No clean pass is claimed.', file=sys.stderr)
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
