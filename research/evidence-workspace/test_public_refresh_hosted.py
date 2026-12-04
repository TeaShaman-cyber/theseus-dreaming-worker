"""Public-only hosted transport controls; no external inference in tests."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import public_refresh_hosted as h


def event(delta=None, finish=None, **extra):
    return b"data: "+json.dumps(dict(model=h.PROFILES["super"]["model"],
        choices=[dict(index=0,delta=delta or {},finish_reason=finish)],**extra)).encode()+b"\n\n"


DONE=b"data: [DONE]\n\n"


class HostedTransportTest(unittest.TestCase):
    def test_native_budgets_and_same_frozen_messages(self):
        c=h.utility.roster()[0]
        super_wire=json.loads(h.wire("super",c))
        solar_wire=json.loads(h.wire("solar",c))
        self.assertEqual(super_wire["messages"],solar_wire["messages"])
        self.assertEqual(super_wire["messages"],h.utility.payload(c,2)["messages"])
        for request in (super_wire,solar_wire):
            self.assertEqual(request["max_tokens"],131072)
            self.assertNotIn("thinking_token_budget",request)
            self.assertNotIn("tools",request)
            self.assertNotIn("grammar",request)
        self.assertEqual(super_wire["reasoning_effort"],"high")

    def test_free_catalog_guard(self):
        p=h.PROFILES["solar"]
        row=dict(id=p["model"],pricing={"prompt":"0","completion":"0"},
                 top_provider={"max_completion_tokens":131072})
        h.check_catalog("solar",{"data":[row]})
        for bad in (dict(row,pricing={}),dict(row,pricing={"prompt":"0","completion":"1"}),
                    dict(row,top_provider={"max_completion_tokens":8192})):
            with self.assertRaises(ValueError):
                h.check_catalog("solar",{"data":[bad]})

    def exchange(self,body,status=200,content_type="text/event-stream",expected_capture=None,protocol=None):
        class Handler(BaseHTTPRequestHandler):
            calls=0
            def do_POST(self):
                Handler.calls+=1
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(status)
                self.send_header("Content-Type",content_type)
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self,*args):
                pass
        with tempfile.TemporaryDirectory() as d, HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                folder=Path(d)/"attempt"
                conn=lambda:http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                c=h.packet.cohort(protocol)[0][0]
                out=h.exchange(folder,"super",c,connection=conn,path="/test",protocol=protocol)
                self.assertEqual((folder/"provider-response.sse").read_bytes(),
                                 expected_capture if expected_capture is not None else (body if not body.endswith(DONE) else body.rstrip(b"\n")+b"\n"))
                self.assertEqual(h.readback(folder),out)
                with self.assertRaises(FileExistsError):
                    h.exchange(folder,"super",c,connection=conn,path="/test",protocol=protocol)
                self.assertEqual(Handler.calls,1)
                return out
            finally:
                server.shutdown()
                thread.join()

    def test_long_reasoning_above_old_two_megabyte_limit(self):
        long=event({"reasoning_content":"r"*4096})*600
        body=long+event({"content":"RETAIN | Same result. | PI"},"stop",
                       usage={"prompt_tokens":12,"completion_tokens":13100,"total_tokens":13112,
                              "completion_tokens_details":{"reasoning_tokens":13000}})+DONE
        self.assertGreater(len(body),2*1024*1024)
        row=self.exchange(body)
        self.assertEqual(row["outcome"],"COMPLETE")
        self.assertEqual(row["candidate"]["claim"],"Same result.")
        self.assertEqual(row["reasoning_tokens"],13000)
        self.assertNotIn("reasoning_content",str(row))

    def test_terminal_classification(self):
        text=event({"content":"RETAIN | Same result. | PI"},"stop")
        self.assertEqual(self.exchange(text)["outcome"],"INCOMPLETE_STREAM")
        self.assertEqual(self.exchange(event({"content":"partial"},"length")+DONE)["outcome"],
                         "OUTPUT_BUDGET_EXHAUSTED")
        self.assertEqual(self.exchange(event({},"stop")+DONE)["outcome"],"EMPTY_FINAL")
        self.assertEqual(self.exchange(b'{"error":{"code":429}}',429,"application/json")["outcome"],
                         "RATE_LIMITED")
        self.assertEqual(self.exchange(text+DONE)["usage"],None)

    def test_deadlines_preserve_partial_bytes(self):
        prefix=event({"reasoning_content":"started"})+b'data: {"choices":'
        for deadlines,reason in ((h.NetworkDeadlines(2,.3,3),"BODY_TIMEOUT"),
                                 (h.NetworkDeadlines(2,2,.3),"TOTAL_TIMEOUT")):
            with self.subTest(reason=reason):
                release=threading.Event()
                class Handler(BaseHTTPRequestHandler):
                    def do_POST(self):
                        self.rfile.read(int(self.headers["Content-Length"]))
                        self.send_response(200)
                        self.send_header("Content-Type","text/event-stream")
                        self.send_header("Content-Length",str(len(prefix)+100))
                        self.end_headers()
                        self.wfile.write(prefix)
                        self.wfile.flush()
                        release.wait(5)
                    def log_message(self,*args):
                        pass
                with tempfile.TemporaryDirectory() as d, HTTPServer(("127.0.0.1",0),Handler) as server:
                    thread=threading.Thread(target=server.serve_forever,daemon=True)
                    thread.start()
                    try:
                        folder=Path(d)/"attempt"
                        conn=lambda:http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=4)
                        row=h.exchange(folder,"super",h.utility.roster()[0],
                            connection=conn,path="/test",deadlines=deadlines)
                        self.assertEqual(row["outcome"],"TRANSPORT_INCOMPLETE")
                        self.assertEqual(row["network_timeout_kind"],reason)
                        self.assertEqual((folder/"provider-response.sse").read_bytes(),prefix)
                        self.assertIsNone(row["candidate"])
                        self.assertEqual(h.readback(folder),row)
                    finally:
                        release.set()
                        server.shutdown()
                        thread.join()

    def test_embedded_provider_error_is_not_complete(self):
        prefix=event({"content":"partial"})+b'data: {"error":{"message":"provider failure"}}\n'
        self.assertEqual(self.exchange(prefix+b"\n",expected_capture=prefix)["outcome"],
                         "PROVIDER_STREAM_ERROR")

    def test_exact_donor_source_and_license(self):
        p=Path(h.__file__).parent/"refresh_hosted_transport"
        for line in (p/"PROVENANCE.md").read_text().splitlines():
            if not line.startswith("- "):
                continue
            name,expected=line[2:].split()
            raw=(p/name).read_bytes()
            if name=="network_deadline.py":
                raw=raw.replace(b"from .wire_debug import ",b"from wire_debug import ")
            self.assertEqual(h.digest(raw),expected,name)

    def test_header_deadline_distinct_from_body(self):
        release=threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                release.wait(5)
            def log_message(self,*args):
                pass
        with tempfile.TemporaryDirectory() as d, HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                folder=Path(d)/"attempt"
                conn=lambda:http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=4)
                row=h.exchange(folder,"super",h.utility.roster()[0],connection=conn,
                    path="/test",deadlines=h.NetworkDeadlines(.3,2,3))
                self.assertEqual(row["network_timeout_kind"],"HEADER_TIMEOUT")
                self.assertIsNone(row["http"])
                self.assertIsNone(row["candidate"])
                self.assertEqual(h.readback(folder),row)
            finally:
                release.set()
                server.shutdown()
                thread.join()

    def test_served_model_identity_is_independent_of_completion(self):
        c=h.utility.roster()[0]
        model=h.PROFILES["super"]["model"]
        row=dict(projection_version=2,http=200,stream_done=True,finish="stop",
                 model=model,output_chars=27)
        events=[dict(model="reported-backend-id",choices=[
            dict(index=0,delta={"content":"RETAIN | Same result. | PI"},finish_reason="stop")])]
        result=h.project(row,c,events)
        self.assertEqual(result["outcome"],"COMPLETE")
        self.assertEqual(result["observed_models"],["reported-backend-id"])
        self.assertEqual(result["model_identity"],"DIFFERENT_REPORTED_ID")
        self.assertEqual(result["candidate"]["claim"],"Same result.")

    def test_native_curl_keeps_exact_body_and_reported_identity(self):
        body=event({"content":"RETAIN | Same result. | PI"},"stop")+DONE
        class Handler(BaseHTTPRequestHandler):
            calls=0
            def do_POST(self):
                Handler.calls+=1
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self,*args):
                pass
        with tempfile.TemporaryDirectory() as d, HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                folder=Path(d)/"attempt"
                row=h.exchange_curl(folder,"solar",h.utility.roster()[0],
                    url=f"http://127.0.0.1:{server.server_port}/test",
                    deadlines=h.NetworkDeadlines(2,2,4))
                self.assertEqual(row["outcome"],"COMPLETE")
                self.assertEqual(row["model_identity"],"DIFFERENT_REPORTED_ID")
                self.assertEqual((folder/"provider-response.sse").read_bytes(),body)
                self.assertEqual(h.readback(folder),row)
                self.assertEqual(Handler.calls,1)
            finally:
                server.shutdown()
                thread.join()

    def test_native_curl_body_deadline_retains_prefix(self):
        prefix=event({"reasoning_content":"started"})+b'data: {"choices":'
        release=threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.send_header("Content-Length",str(len(prefix)+100))
                self.end_headers()
                self.wfile.write(prefix)
                self.wfile.flush()
                release.wait(5)
            def log_message(self,*args):
                pass
        with tempfile.TemporaryDirectory() as d, HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                folder=Path(d)/"attempt"
                row=h.exchange_curl(folder,"solar",h.utility.roster()[0],
                    url=f"http://127.0.0.1:{server.server_port}/test",
                    deadlines=h.NetworkDeadlines(2,.3,3))
                self.assertEqual(row["network_timeout_kind"],"BODY_TIMEOUT")
                self.assertEqual((folder/"provider-response.sse").read_bytes(),prefix)
                self.assertIsNone(row["candidate"])
                self.assertEqual(h.readback(folder),row)
            finally:
                release.set()
                server.shutdown()
                thread.join()

    def test_nous_clean_eof_requires_terminal_and_final_usage(self):
        model=h.PROFILES["solar"]["model"]
        a=dict(model=model,choices=[dict(index=0,delta={"content":"answer"},finish_reason=None)])
        b=dict(model=model,choices=[dict(index=0,delta={},finish_reason="stop")],
               usage=dict(prompt_tokens=5,completion_tokens=2,total_tokens=7))
        def raw(events):
            return b"".join(b"data: "+json.dumps(e).encode()+b"\n\n" for e in events)
        self.assertTrue(h.nous_eof(raw([a,b]),[a,b],0))
        malformed=raw([a,b]).replace(b"\n\ndata: ",b"\ndata: ",1)
        self.assertFalse(h.nous_eof(malformed,[a,b],0))
        self.assertFalse(h.nous_eof(raw([a,b])[:-1],[a,b],0))
        self.assertFalse(h.nous_eof(raw([a,b]),[a,b],28))
        self.assertFalse(h.nous_eof(raw([a]),[a],0))
        self.assertFalse(h.nous_eof(raw([b,a]),[b,a],0))
        self.assertFalse(h.nous_eof(raw([a,dict(b,usage=None)]),[a,dict(b,usage=None)],0))
        wrong=dict(b,usage=dict(prompt_tokens=5,completion_tokens=2,total_tokens=8))
        self.assertFalse(h.nous_eof(raw([a,wrong]),[a,wrong],0))

    def test_native_curl_nous_terminal_without_done(self):
        model=h.PROFILES["solar"]["model"]
        events=[
            dict(model=model,choices=[dict(index=0,delta={"content":"RETAIN | Same result. | PI"},finish_reason=None)]),
            dict(model=model,choices=[dict(index=0,delta={},finish_reason="stop")],
                 usage=dict(prompt_tokens=5,completion_tokens=2,total_tokens=7))]
        body=b"".join(b"data: "+json.dumps(e).encode()+b"\n\n" for e in events)
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self,*args):
                pass
        with tempfile.TemporaryDirectory() as d, HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                folder=Path(d)/"attempt"
                row=h.exchange_curl(folder,"solar",h.utility.roster()[0],
                    url=f"http://127.0.0.1:{server.server_port}/test",
                    deadlines=h.NetworkDeadlines(2,2,4))
                self.assertEqual(row["outcome"],"COMPLETE")
                self.assertEqual(row["completion_evidence"],"NOUS_STOP_USAGE_EOF")
                self.assertFalse(row["stream_done"])
                self.assertEqual((folder/"provider-response.sse").read_bytes(),body)
                self.assertEqual(h.readback(folder),row)
                final=json.loads((folder/"provider-final.json").read_bytes())
                self.assertFalse(final["stream_done"])
            finally:
                server.shutdown()
                thread.join()

    def test_pilot_archive_and_frozen_request_roster(self):
        p=Path(h.__file__).resolve().parents[1]/"runs/20261203-hosted-refresh-utility"
        manifest=(p/"SHA256SUMS").read_bytes()
        self.assertEqual(h.digest(manifest),"41125a9beaf8de9d7ad5c49e8ce473c8a6bf8032c9133b180677e4e91e5d1829")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(h.digest((p/name).read_bytes()),expected)
        plan=json.loads((p/"plan.json").read_bytes())
        self.assertEqual(plan["requests"],[dict(profile=m,case=c["id"],request_sha=h.digest(h.wire(m,c)))
                         for m in h.PROFILES for c in h.utility.roster()])
        pilot=json.loads((p/"pilot.json").read_bytes())
        self.assertEqual(pilot["pilot_calls"],2)
        self.assertEqual(pilot["remaining_calls"],20)
        for row in pilot["cases"]:
            self.assertEqual(h.digest(row["final_content"].encode()),row["final_sha256"])
            self.assertEqual(row["derived"]["outcome"],"COMPLETE")
            self.assertFalse(row["rubric_pass"])
            self.assertIsNone(row["derived"]["candidate"])

    def test_malformed_choice_is_durable_failure(self):
        for choices in ([None], [{"delta": [1]}], None, [{"delta": {}, "finish_reason": []}]):
            with self.subTest(choices=choices):
                prefix=b"data: "+json.dumps({"choices":choices}).encode()+b"\n"
                row=self.exchange(prefix+b"\n"+DONE,expected_capture=prefix)
                self.assertEqual(row["outcome"],"TRANSPORT_INCOMPLETE")
                self.assertIsNone(row["candidate"])

    def test_complete_hosted_archive_replay(self):
        import subprocess
        import sys
        p=Path(h.__file__).resolve().parents[1]/"runs/20261203-hosted-refresh-utility/complete"
        manifest=(p/"SHA256SUMS").read_bytes()
        self.assertEqual(h.digest(manifest),"d8d75a71b59fdd92a2ed5c1869ee5f3653920543ef8b2f63b2c3445636e7f0fe")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(h.digest((p/name).read_bytes()),expected)
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(p/"compare_hosted.py")]),
                         (p/"comparison.json").read_bytes())

    def test_packet_protocol_round_trip(self):
        row=self.exchange(event({'content':'RETAIN | Same result.'},'stop')+DONE,protocol=h.packet.PROTOCOL)
        self.assertEqual(row['candidate']['support_status'],'UNASSESSED')
        self.assertEqual(row['candidate']['claim'],'Same result.')

    def test_fresh_packet_protocol_round_trip(self):
        row=self.exchange(event({'content':'RETAIN | Same result.'},'stop')+DONE,protocol=h.packet.FRESH_PROTOCOL)
        self.assertEqual(row['candidate']['support_status'],'UNASSESSED')
        self.assertEqual(row['candidate']['claim'],'Same result.')
