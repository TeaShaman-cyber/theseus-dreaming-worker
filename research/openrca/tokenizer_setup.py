"""Fetch only the pinned tokenizer file; no model weights."""
import hashlib, pathlib, sys, urllib.request
REV='7ae557604adf67be50417f59c2c2f167def9a775'
OID='443909a61d429dff23010e5bddd28ff530edda00'
SIZE=7031645
URL='https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/resolve/'+REV+'/tokenizer.json'
if __name__=='__main__':
    with urllib.request.urlopen(URL,timeout=60) as r:
        b=r.read(SIZE+1)
    assert len(b)==SIZE
    assert hashlib.sha1(('blob %d\0'%SIZE).encode()+b).hexdigest()==OID
    pathlib.Path(sys.argv[1]).write_bytes(b)
    print('verified tokenizer',REV,hashlib.sha256(b).hexdigest())
