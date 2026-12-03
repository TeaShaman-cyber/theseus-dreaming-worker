"""Opt-in local custody of completed text responses, before client delivery."""
import hashlib
import json
import os
import re
import stat

MAX_FINAL_BYTES = 1024 * 1024
FINAL_NAME = 'provider-final.json'
TEMP_NAME = 'provider-final.tmp'


def text_parts(events):
    for event in events:
        for choice in event.get('choices', []):
            yield choice_text(choice)


def choice_text(choice):
    delta = choice.get('delta') or {}
    if choice.get('index', 0) != 0 or delta.get('tool_calls') or delta.get('function_call'):
        raise ValueError('not a single no-tool response')
    part = delta.get('content')
    if part is not None and not isinstance(part, str):
        raise ValueError('non-text response')
    return part


def final_content(events, *, limit=MAX_FINAL_BYTES):
    parts = []
    size = 0
    for part in text_parts(events):
        if part is None:
            continue
        size += len(part.encode())
        if size > limit:
            raise ValueError('response custody limit')
        parts.append(part)
    content = ''.join(parts)
    if not content:
        raise ValueError('no final content')
    return content


class ResponseJournal:
    def __init__(self, directory_fd, prompt_sha256, *, advertised_tools=False, final_limit=MAX_FINAL_BYTES):
        info = os.fstat(directory_fd)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o077):
            raise ValueError('response journal requires private owned directory')
        if not re.fullmatch(r'[0-9a-f]{64}', prompt_sha256):
            raise ValueError('invalid prompt identity')
        self.directory_fd = directory_fd
        self.advertised_tools = advertised_tools
        self.final_limit = final_limit
        self.prompt_sha256 = prompt_sha256

    def save(self, row, events, wire):
        if (row.get('http') != 200 or row.get('stream_done') is not True
                or row.get('finish') != 'stop'
                or (not self.advertised_tools and row.get('tools') != [])):
            raise ValueError('response not eligible for final custody')
        content = final_content(events, limit=self.final_limit)
        record = {
            'schema': 1, 'provider_complete': True,
            'prompt_sha256': self.prompt_sha256,
            'wire_sha256': hashlib.sha256(wire).hexdigest(),
            'final_sha256': hashlib.sha256(content.encode()).hexdigest(),
            'final_content': content,
            **{key: row.get(key) for key in ('model', 'http', 'finish', 'usage',
                'reasoning_tokens', 'reasoning_chars', 'output_chars', 'cached_tokens', 'estimated_cost')},
        }
        if row.get("dispatch_status") == "RESERVED":
            record.update(logical_id=row["logical_id"], dispatch_sha256=row["dispatch_sha256"])
        data = (json.dumps(record, ensure_ascii=False, sort_keys=True)+'\n').encode()
        self.commit(data)
        return hashlib.sha256(data).hexdigest()

    def commit(self, data):
        # Fixed names relative to the supervisor-owned directory descriptor.
        # Exclusive temp creation and link publish prevent overwriting earlier evidence.
        fd = os.open(TEMP_NAME, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=self.directory_fd)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.link(TEMP_NAME, FINAL_NAME, src_dir_fd=self.directory_fd,
                    dst_dir_fd=self.directory_fd, follow_symlinks=False)
        finally:
            os.unlink(TEMP_NAME, dir_fd=self.directory_fd)
        os.fsync(self.directory_fd)
