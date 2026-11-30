import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mkdtempSync,writeFileSync,readFileSync,rmSync,existsSync,statSync,mkdirSync,symlinkSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';

const script=fileURLToPath(new URL('../research/decision-slicing/extract.mjs',import.meta.url));
// Only a synthetic catalog and refusal: no actual HTTP, model or database call.
function probe(dir,output){
 const preload=join(dir,'stub.mjs');
 writeFileSync(preload,`
 import {renameSync,symlinkSync,writeFileSync} from 'node:fs';
 globalThis.fetch=async url=>{
   if(String(url).endsWith('/models'))return Response.json({data:[{id:'upstage/solar-mini4:free',pricing:{prompt:'0',completion:'0'}}]});
   return new Response('{}',{status:429});
 };
 const log=console.log;
 console.log=(line,...rest)=>{
   if(typeof line==='string'&&JSON.parse(line).kind==='catalog'){
     renameSync('receipt.jsonl','original.jsonl');
     symlinkSync('victim.jsonl','receipt.jsonl');
   }
   log(line,...rest);
 };
 `);
 return spawnSync(process.execPath,['--import',preload,script,output],{cwd:dir,encoding:'utf8',timeout:15000});
}

test('a renamed receipt cannot redirect subsequent writes into another file',()=>{
 const dir=mkdtempSync(join(tmpdir(),'dw-receipt-'));
 try{
  const victim=join(dir,'victim.jsonl');
  writeFileSync(victim,'untouched\n');
  const r=probe(dir,'receipt.jsonl');
  assert.ifError(r.error);
  assert.equal(r.status,0,r.stderr);
  assert.equal(readFileSync(victim,'utf8'),'untouched\n');
  const rows=readFileSync(join(dir,'original.jsonl'),'utf8').trim().split('\n').map(line=>JSON.parse(line));
  assert.equal(rows[0].kind,'catalog');
  assert.equal(rows.at(-1).kind,'end');
  assert.equal(statSync(join(dir,'original.jsonl')).mode&0o777,0o600);
 }finally{rmSync(dir,{recursive:true,force:true});}
});

test('an output path outside the chosen working directory is rejected',()=>{
 const dir=mkdtempSync(join(tmpdir(),'dw-receipt-'));
 try{
  const child=join(dir,'child');mkdirSync(child);
  const r=probe(child,'../outside.jsonl');
  assert.ifError(r.error);
  assert.notEqual(r.status,0);
  assert.match(r.stderr,/RECEIPT_FILENAME_ONLY/);
  assert.equal(existsSync(join(dir,'outside.jsonl')),false);
 }finally{rmSync(dir,{recursive:true,force:true});}
});


test('receipt creation refuses an existing file or symbolic link',async()=>{
 const {openResearchReceipt,requireReceiptFilename}=await import('../scripts/research-receipt.mjs');
 const dir=mkdtempSync(join(tmpdir(),'dw-receipt-exclusive-'));
 const old=process.cwd();
 try{
  process.chdir(dir);
  writeFileSync('existing.jsonl','original');
  symlinkSync('existing.jsonl','alias.jsonl');
  for(const name of ['existing.jsonl','alias.jsonl']){
   assert.throws(()=>openResearchReceipt(name),{code:'EEXIST'});
  }
  assert.equal(readFileSync('existing.jsonl','utf8'),'original');
  for(const name of ['../other.jsonl','/tmp/file.jsonl','sub/file.jsonl','file.jsonl\n','file.txt']){
   assert.throws(()=>requireReceiptFilename(name),/RECEIPT_FILENAME_ONLY/);
  }
 }finally{process.chdir(old);rmSync(dir,{recursive:true,force:true});}
});
