"""Verified loopback TLS/HTTP2 fixture; no model calls or trust-store mutation."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'evidence-workspace'))
from refresh_hosted_transport.curl_capture import capture
from refresh_hosted_transport.http_diagnostic import diagnose, header_origin
from refresh_hosted_transport.network_deadline import NetworkDeadlines


def observe(root, port, name):
    folder = root / name
    folder.mkdir()
    request = folder / 'request.json'
    request.write_bytes(b'{}')
    transfer = capture(folder, f'https://localhost:{port}/{name}', request,
                       NetworkDeadlines(3, 3, 6), 65536, phase_timing=True)
    headers = (folder / 'curl-headers.txt').read_bytes()
    raw = (folder / 'provider-response.sse').read_bytes()
    status_line = headers.splitlines()[0].decode().strip()
    row = diagnose(raw, transfer, origin=header_origin(headers, transfer['http']))
    if transfer['exit'] != 0 or not status_line.startswith('HTTP/2 '):
        raise ValueError('HTTP/2 transfer not established')
    if not 0 < row['connect_seconds'] <= row['tls_seconds'] <= row['first_byte_seconds']:
        raise ValueError('native TLS timing order')
    if name == 'success':
        expected = b': heartbeat\n\ndata: {"choices": []}\n\ndata: [DONE]\n\n'
        if raw != expected or row['http'] != 200 or not (
                row['first_header_seconds'] < row['first_sse_seconds'] <= row['total_seconds']):
            raise ValueError('SSE control mismatch')
    elif row['classification'] != 'PROVIDER_REPORTED_ADMISSION_TIMEOUT' or row['first_sse_seconds'] is not None:
        raise ValueError('synthetic refusal mismatch')
    return dict(status_line=status_line, diagnosis=row, raw_bytes=len(raw))


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        key, cert = root / 'key.pem', root / 'cert.pem'
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                        '-days', '1', '-subj', '/CN=localhost', '-addext',
                        'subjectAltName=DNS:localhost', '-keyout', str(key), '-out', str(cert)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        with subprocess.Popen(['node', str(HERE / 'server.cjs')], cwd=root,
                              stdout=subprocess.PIPE, text=True) as server:
            try:
                if not select.select([server.stdout], [], [], 5)[0]:
                    raise TimeoutError('fixture readiness')
                port = int(server.stdout.readline())
                with patch.dict(os.environ, {'CURL_CA_BUNDLE': str(cert), 'NO_PROXY': 'localhost,127.0.0.1',
                                             'no_proxy': 'localhost,127.0.0.1'}):
                    rows = {name: observe(root, port, name) for name in ('success', 'refusal')}
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
        print(json.dumps(dict(status='PASS', scope='LOOPBACK_SYNTHETIC', cases=rows), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
