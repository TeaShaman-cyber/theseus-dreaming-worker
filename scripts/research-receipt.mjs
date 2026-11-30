// The operator chooses the working directory; the runner chooses only a new
// basename within it. Keep the opened inode for the entire receipt lifetime.
import {appendFileSync,closeSync,openSync} from 'node:fs';

export function requireReceiptFilename(name){
  if(typeof name!=='string'||!/^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.jsonl$/.test(name)){
    throw new Error('RECEIPT_FILENAME_ONLY');
  }
  return name;
}

export function openResearchReceipt(name){
  const fd=openSync(requireReceiptFilename(name),'ax',0o600);
  return {append(line){appendFileSync(fd,line+'\n');},close(){closeSync(fd);}};
}
