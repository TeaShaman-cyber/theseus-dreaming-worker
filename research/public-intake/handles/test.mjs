import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makeContext,compactVersion} from '../../model-pool/quality/packet-handles.mjs';
import {parseProposalSet} from '../../../src/dreaming/proposal-schema.ts';
const work=JSON.parse(readFileSync(new URL('../v2/work.json',import.meta.url)));
const request=work.request;
const options={allowPublicationSafe:true};
assert.throws(()=>makeContext(request));
const c=makeContext(request,options);
const good={schema:compactVersion,proposals:[{type:'FACT',claim:'Public documentation states a design commitment.',source_refs:['E1','E2']}]};
const resolve=x=>c.resolve(JSON.stringify(x),'stop',c.fingerprint);
assert.deepEqual(resolve(good).proposals[0].source_refs,request.packet.evidence.slice(0,2).map(e=>({source_ref:e.sourceRef,evidence_hash:e.evidenceHash})));
for(const change of [p=>p.source_refs=['E5'],p=>p.source_refs=['E1','E1'],p=>p.source_refs=[{source_ref:'E1'}],p=>p.claim='See E2 for evidence',p=>p.claim='See E99 for evidence',p=>p.extra='unexpected']){
 const bad=structuredClone(good);change(bad.proposals[0]);assert.throws(()=>resolve(bad));
}
assert.throws(()=>c.resolve(JSON.stringify(good),'length',c.fingerprint));
assert.throws(()=>c.resolve(JSON.stringify(good),'stop','wrong'));
const wrong=structuredClone(request);wrong.packet.evidence[0].text+=' altered';assert.throws(()=>makeContext(wrong,options));
const unsafe=structuredClone(request);unsafe.scope='PRIVATE_HISTORY';assert.throws(()=>makeContext(unsafe,options));
const duplicate=structuredClone(request);duplicate.packet.evidence.push(duplicate.packet.evidence[0]);assert.throws(()=>makeContext(duplicate,options));
const raw=JSON.stringify(good).replace('"claim":','"claim":"duplicate","claim":');assert.throws(()=>c.resolve(raw,'stop',c.fingerprint));
const rows=readFileSync(new URL('../v2/run-02/live.jsonl',import.meta.url),'utf8').trim().split('\n').map(JSON.parse);
for(const route of ['ernie-openrouter','hy4-nous']){
 const a=rows.find(x=>x.kind==='adapter-final'&&x.route===route);
 const p=parseProposalSet(a.result.text,request.packet);
 assert.deepEqual(resolve(c.compactForComparison(p)),p);
}
console.log('PUBLIC_HANDLE_BOUNDARY_PASS');
