"""Local-only curl phase witnesses; no provider dispatch."""
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from refresh_hosted_transport.curl_capture import capture
from refresh_hosted_transport.http_diagnostic import diagnose
from refresh_hosted_transport.network_deadline import NetworkDeadlines


class CurlPhaseTest(unittest.TestCase):
    def exchange(self, status, content_type, chunks, body_deadline=2, phase_timing=True, block_timing=False):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length']))
                self.send_response(status)
                self.send_header('Content-Type', content_type)
                self.end_headers()
                try:
                    for delay, chunk in chunks:
                        time.sleep(delay)
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, *args):
                pass

        with tempfile.TemporaryDirectory() as d, HTTPServer(('127.0.0.1', 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                root = Path(d)
                request = root / 'request.json'
                request.write_bytes(b'{}')
                if block_timing:
                    (root / 'curl-timings.txt').mkdir()
                transfer = capture(root, f'http://127.0.0.1:{server.server_port}/', request,
                                   NetworkDeadlines(2, body_deadline, 4), 65536, phase_timing=phase_timing)
                raw = (root / 'provider-response.sse').read_bytes()
                return transfer, raw, diagnose(raw, transfer)
            finally:
                server.shutdown()
                thread.join()

    def test_delayed_data_distinguishes_header_from_first_event(self):
        chunks = [(0.15, b': heartbeat\n\n'), (0.15, b'data: {"choices": []}\n\n'),
                  (0.15, b'data: [DONE]\n\n')]
        transfer, raw, row = self.exchange(200, 'text/event-stream', chunks)
        self.assertEqual(transfer['exit'], 0)
        self.assertEqual(raw, b''.join(chunk for _, chunk in chunks))
        self.assertGreater(row['connect_seconds'], 0)
        self.assertIsNone(row['tls_seconds'])
        self.assertGreater(row['first_byte_seconds'], 0)
        self.assertLess(row['first_header_seconds'], row['first_sse_seconds'])
        self.assertLessEqual(row['first_sse_seconds'], row['total_seconds'])
        self.assertEqual(row['classification'], 'HTTP_SUCCESS_TERMINAL_UNASSESSED')

    def test_refused_response_does_not_invent_sse(self):
        transfer, _, row = self.exchange(429, 'application/json', [(0, b'{"error":{}}')])
        self.assertEqual(transfer['http'], 429)
        self.assertIsNotNone(row['first_header_seconds'])
        self.assertIsNone(row['first_sse_seconds'])

    def test_partial_data_timeout_does_not_invent_event(self):
        transfer, raw, row = self.exchange(200, 'text/event-stream',
            [(0, b'data: {"choices":'), (0.5, b'[]}\n\n')], body_deadline=0.2)
        self.assertEqual(transfer['reason'], 'BODY_TIMEOUT')
        self.assertEqual(raw, b'data: {"choices":')
        self.assertIsNone(row['first_sse_seconds'])
        self.assertEqual(row['classification'], 'LOCAL_CAPTURE_FAILURE')

    def test_existing_call_does_not_require_telemetry_file(self):
        transfer,raw,_=self.exchange(200,'text/event-stream',[(0,b'data: [DONE]\n\n')],phase_timing=False,block_timing=True)
        self.assertEqual(transfer['exit'],0)
        self.assertEqual(raw,b'data: [DONE]\n\n')
        self.assertNotIn('phases',transfer)

    def test_optional_timing_file_failure_preserves_capture(self):
        transfer,raw,row=self.exchange(200,'text/event-stream',[(0,b'data: [DONE]\n\n')],block_timing=True)
        self.assertEqual(transfer['exit'],0)
        self.assertEqual(raw,b'data: [DONE]\n\n')
        self.assertIsNone(row['connect_seconds'])

    def test_optional_timing_read_failure_preserves_capture(self):
        with patch('refresh_hosted_transport.curl_capture.native_timings',side_effect=OSError('synthetic')):
            transfer,raw,row=self.exchange(200,'text/event-stream',[(0,b'data: [DONE]\n\n')])
        self.assertEqual(transfer['exit'],0)
        self.assertEqual(raw,b'data: [DONE]\n\n')
        self.assertIsNone(row['connect_seconds'])
