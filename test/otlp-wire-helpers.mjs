import assert from 'node:assert/strict';

export function otlpFields(bytes){
 const fields=new Map();let i=0;
 function varint(){
  let value=0n,shift=0n;
  for(;;){assert.ok(i<bytes.length&&shift<70n);const b=bytes[i++];value|=BigInt(b&127)<<shift;if(!(b&128))return value;shift+=7n;}
 }
 while(i<bytes.length){
  const tag=Number(varint()),field=tag>>>3,kind=tag&7;
  let value;
  if(kind===0)value=varint();
  else if(kind===1){assert.ok(i+8<=bytes.length);value=bytes.readBigUInt64LE(i);i+=8;}
  else if(kind===2){const n=Number(varint());assert.ok(i+n<=bytes.length);value=bytes.subarray(i,i+n);i+=n;}
  else if(kind===5){assert.ok(i+4<=bytes.length);value=bytes.readUInt32LE(i);i+=4;}
  else throw Error('unexpected OTLP wire type');
  if(!fields.has(field))fields.set(field,[]);
  fields.get(field).push(value);
 }
 return fields;
}
export function onlyField(fields,n){assert.equal(fields.get(n)?.length,1);return fields.get(n)[0];}
export function otlpSpan(wire){
 const resource=otlpFields(onlyField(otlpFields(wire),1));
 const scope=otlpFields(onlyField(resource,2));
 return otlpFields(onlyField(scope,2));
}
