"""Private, opt-in, bounded capture of bytes visible to the reviewer relay."""
import hashlib
import json
import os
import stat
import time

MAX_REQUEST = 65536
MAX_RESPONSE = 32 * 1024 * 1024
MAX_ERROR = 65536
MAX_TIMING = 16 * 1024 * 1024
MAX_NATIVE_LOG = 8 * 1024 * 1024


def encoded(value):
    return (json.dumps(value, sort_keys=True) + '\n').encode()


class WireDebug:
    def __init__(self, directory_fd, *, request_limit=MAX_REQUEST):
        info = os.fstat(directory_fd)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o077):
            raise ValueError('wire debug requires private owned directory')
        self.directory_fd = directory_fd
        self.request_limit = request_limit
        self.body = None
        self.timing = None
        self.size = 0
        self.digest = hashlib.sha256()
        self.last_sync = 0
        self.truncated = False
        self.started = False
        self.timing_size = 0
        self.timing_truncated = False

    def open(self, name):
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=self.directory_fd)
        return os.fdopen(fd, 'wb', buffering=0)

    @staticmethod
    def write_exact(file, data):
        if file.write(data) != len(data):
            raise OSError("short debug write")

    def write_record(self, name, data):
        with self.open(name) as file:
            self.write_exact(file, data)
            os.fsync(file.fileno())
        os.fsync(self.directory_fd)

    def start(self, native, wire):
        if max(len(native), len(wire)) > self.request_limit:
            raise ValueError('debug request bound')
        self.write_record('native-request.json', native)
        self.write_record('provider-request.json', wire)
        self.body = self.open('provider-response.sse')
        try:
            self.timing = self.open('wire-timing.jsonl')
        except OSError:
            self.body.close()
            self.body = None
            raise
        self.started = True
        os.fsync(self.directory_fd)

    def append(self, data):
        remaining = MAX_RESPONSE - self.size
        captured = data[:remaining]
        if len(captured) != len(data):
            self.truncated = True
        if not captured:
            return
        self.write_exact(self.body, captured)
        timing = encoded({'offset': self.size, 'bytes': len(captured),
                          'wall_ns': time.time_ns(), 'mono_ns': time.monotonic_ns()})
        if not self.timing_truncated and self.timing_size + len(timing) <= MAX_TIMING:
            self.write_exact(self.timing, timing)
            self.timing_size += len(timing)
        else:
            self.timing_truncated = True
        self.size += len(captured)
        self.digest.update(captured)
        now = time.monotonic()
        if now - self.last_sync >= 1:
            self.sync()
            self.last_sync = now

    def sync(self):
        os.fsync(self.body.fileno())
        os.fsync(self.timing.fileno())

    def response_headers(self, response):
        self.write_record('provider-response-meta.json', encoded({
            'http': response.status,
            'headers': {k: response.getheader(k) for k in ('Content-Type', 'Content-Length', 'Retry-After', 'X-Request-ID')},
        }))

    def native_logs(self, proc):
        flags = {}
        for name, value in (('native-stdout.ndjson', proc.stdout), ('native-stderr.txt', proc.stderr)):
            data = (value or '').encode()
            self.write_record(name, data[:MAX_NATIVE_LOG])
            flags[name] = len(data) > MAX_NATIVE_LOG
        self.write_record('native-process.json', encoded({'exit': proc.returncode, 'truncated': flags}))

    def wrap(self, response, on_read=None):
        return CapturedResponse(response, self, on_read)

    def error_body(self, response):
        data = response.read(MAX_ERROR + 1)
        self.truncated |= len(data) > MAX_ERROR
        self.append(data[:MAX_ERROR])

    def finish(self, row):
        if not self.started:
            return
        try:
            self.sync()
        finally:
            self.body.close()
            self.timing.close()
        self.write_record('wire-terminal.json', encoded({
            'schema': 1, 'bytes': self.size, 'response_sha256': self.digest.hexdigest(),
            'truncated': self.truncated, 'timing_truncated': self.timing_truncated,
            **({'network_timeout_kind': row['network_timeout_kind']} if 'network_timeout_kind' in row else {}),
            **{k: row.get(k) for k in ('http', 'finish', 'stream_done', 'outcome',
                                       'transport_error_class', 'capture_status',
                                       'downstream_delivery', 'usage', 'reasoning_tokens')},
        }))


class CapturedResponse:
    def __init__(self, response, debug, on_read=None):
        self.response = response
        self.debug = debug
        self.on_read = on_read

    def readline(self, limit):
        data = self.response.readline(limit)
        self.debug.append(data)
        if data and self.on_read is not None:
            self.on_read()
        return data
