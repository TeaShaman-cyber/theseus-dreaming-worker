"""Fetch only the pinned tokenizer file; no model weights."""
import hashlib, sys, urllib.request
from scratch import scratch_file, write_new
REV='7ae557604adf67be50417f59c2c2f167def9a775'
OID='443909a61d429dff23010e5bddd28ff530edda00'
SIZE=7031645
URL='https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/resolve/'+REV+'/tokenizer.json'
SHA256='c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539'
def verify_bytes(data):
    if len(data)!=SIZE or hashlib.sha256(data).hexdigest()!=SHA256:
        raise ValueError('tokenizer SHA256 or size mismatch')
if __name__=='__main__':
    target=scratch_file("tokenizer.json",sys.argv[1])
    with urllib.request.urlopen(URL,timeout=60) as r:
        b=r.read(SIZE+1)
    verify_bytes(b)
    write_new(target,b)
    print('verified tokenizer',REV,hashlib.sha256(b).hexdigest())
