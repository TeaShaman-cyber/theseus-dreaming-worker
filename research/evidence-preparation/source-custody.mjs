import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';

export function cleanExecutionSha(cwd){
  const git=(...args)=>execFileSync('/usr/bin/git',args,{cwd,encoding:'utf8'});
  assert.equal(git('status','--porcelain','--untracked-files=normal'),'','dirty execution checkout');
  const sha=git('rev-parse','HEAD').trim();
  assert.match(sha,/^[a-f0-9]{40}$/);
  return sha;
}
