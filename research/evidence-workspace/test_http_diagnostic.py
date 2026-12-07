"""Transport observations do not establish model quality or provider capacity."""
import json
import unittest

from refresh_hosted_transport.http_diagnostic import diagnose


class HttpDiagnosticTest(unittest.TestCase):
    def test_provider_queue_refusal(self):
        raw=json.dumps({"error":{"code":429,"metadata":{
            "provider_name":"Particle AI","provider_error_code":"admission_queue_timeout",
            "limit_source":"upstream_provider_shared_pool","retry_after_seconds":1,
            "raw":"untrusted provider text"}}}).encode()
        row=diagnose(raw,dict(http=429,exit=0,reason=None,seconds=8.4,
            headers={"retry-after":"1"}),origin="provider")
        self.assertEqual(row["classification"],"PROVIDER_REPORTED_ADMISSION_TIMEOUT")
        self.assertEqual(row["provider_error_code"],"admission_queue_timeout")
        self.assertEqual(row["limit_source"],"upstream_provider_shared_pool")
        self.assertEqual(row["retry_after_seconds"],1)
        self.assertNotIn("untrusted provider text",json.dumps(row))
        self.assertIsNone(row["first_sse_seconds"])

    def test_unknown_origin_and_untrusted_fields(self):
        raw=b'{"error":{"metadata":{"provider_name":"secret","raw":"secret","limit_source":"secret"}}}'
        row=diagnose(raw,dict(http=429,exit=0,reason=None),origin="secret")
        self.assertEqual(row["classification"],"HTTP_ERROR_ORIGIN_UNKNOWN")
        self.assertNotIn("secret",json.dumps(row))

    def test_local_failure_is_separate(self):
        row=diagnose(b"",dict(http=None,exit=28,reason="HEADER_TIMEOUT"))
        self.assertEqual(row["classification"],"LOCAL_CAPTURE_FAILURE")

    def test_successful_http_is_not_terminal_success(self):
        row=diagnose(b"",dict(http=200,exit=0,reason=None))
        self.assertEqual(row["classification"],"HTTP_SUCCESS_TERMINAL_UNASSESSED")

    def test_malformed_or_oversize_error_body(self):
        for raw in (b'{broken',b' '*65537):
            row=diagnose(raw,dict(http=429,exit=0,reason=None),origin="provider")
            self.assertEqual(row["classification"],"PROVIDER_REPORTED_HTTP_ERROR")
            self.assertIsNone(row["limit_source"])

    def test_local_failure_not_hidden_by_http_status(self):
        row=diagnose(b"",dict(http=200,exit=28,reason="BODY_TIMEOUT"))
        self.assertEqual(row["classification"],"LOCAL_CAPTURE_FAILURE")

    def test_origin_requires_matching_final_http_block(self):
        from refresh_hosted_transport.http_diagnostic import header_origin
        raw=(b'HTTP/1.1 100 Continue\r\n\r\n'
             b'HTTP/2 429\r\nx-openrouter-error-origin: provider\r\n\r\n')
        self.assertEqual(header_origin(raw,429),"provider")
        self.assertIsNone(header_origin(raw,200))
        duplicate=(b'HTTP/2 429\r\nx-openrouter-error-origin: provider\r\n'
                   b'x-openrouter-error-origin: openrouter\r\n\r\n')
        self.assertIsNone(header_origin(duplicate,429))
        self.assertIsNone(header_origin(raw+b' '*65537,429))

    def test_conflicting_json_metadata_is_not_attributed(self):
        raw=b'{"error":{"metadata":{"provider_error_code":"admission_queue_timeout","limit_source":"other","limit_source":"upstream_provider_shared_pool"}}}'
        row=diagnose(raw,dict(http=429,exit=0,reason=None),origin="provider")
        self.assertEqual(row["classification"],"PROVIDER_REPORTED_HTTP_ERROR")
        self.assertIsNone(row["limit_source"])
