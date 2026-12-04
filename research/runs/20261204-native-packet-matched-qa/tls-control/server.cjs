// Loopback-only synthetic HTTP/2 control; never dispatch to a provider.
const http2 = require('node:http2');
const fs = require('node:fs');
const server = http2.createSecureServer({
  key: fs.readFileSync(process.argv[2]), cert: fs.readFileSync(process.argv[3]),
  allowHTTP1: false,
});
server.on('stream', (stream, headers) => {
  stream.on('error', () => {});
  stream.resume();
  stream.on('end', () => {
    if (headers[':path'] === '/refusal') {
      stream.respond({ ':status': 429, 'content-type': 'application/json',
        'x-openrouter-error-origin': 'provider', 'retry-after': '1' });
      stream.end('{"error":{"metadata":{"provider_name":"Particle AI","provider_error_code":"admission_queue_timeout","limit_source":"upstream_provider_shared_pool"}}}');
      return;
    }
    stream.respond({ ':status': 200, 'content-type': 'text/event-stream' });
    setTimeout(() => { if (!stream.destroyed) stream.write(': heartbeat\n\n'); }, 100);
    setTimeout(() => { if (!stream.destroyed) stream.write('data: {"choices": []}\n\n'); }, 300);
    setTimeout(() => { if (!stream.destroyed) stream.end('data: [DONE]\n\n'); }, 500);
  });
});
server.listen(0, '127.0.0.1', () => console.log(server.address().port));
