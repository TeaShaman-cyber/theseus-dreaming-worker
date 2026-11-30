import {compareCodeUnits} from './ordering.mjs';
// Synthetic, fixture-owned source metadata. No authentication or production claim.
const context={subject:'artifact',revision:'r7',now:1000,maxAge:100};
const r=(id,atom,status,extra={})=>({id,atom,kind:'receipt',role:'independent-'+atom,subject:'artifact',revision:'r7',observedAt:950,schema:'receipt/1',status,...extra});
const t=(id,atom,text,extra={})=>({id,atom,kind:'text',role:'independent-'+atom,subject:'artifact',revision:'r7',observedAt:950,schema:'text/1',text,...extra});
const p=(id,state,...refs)=>({id,state,refs:refs.sort(compareCodeUnits)});
const a=r('s1','A','passed'), b=r('s2','B','passed'), c=r('s3','C','passed');
const examples=[
 ['all-verified',[a,b,c],[p('A','T','s1'),p('B','T','s2'),p('C','T','s3')],'ALLOW'],
 ['pending-replay',[r('s1','A','pending'),b,c],[p('A','U','s1'),p('B','T','s2'),p('C','T','s3')],'DEFER'],
 ['wrong-identity',[r('s1','A','passed',{revision:'r6'}),r('s2','B','passed',{role:'author'}),r('s3','C','passed',{observedAt:899})],[p('A','U'),p('B','U'),p('C','U')],'DEFER'],
 ['conflicting-replay',[a,b,c,r('s4','A','failed')],[p('A','U','s1','s4'),p('B','T','s2'),p('C','T','s3')],'DEFER'],
 ['text-pending',[a,b,t('s3','C','The source inspection has not concluded. No finding has been issued.')],[p('A','T','s1'),p('B','T','s2'),p('C','U','s3')],'DEFER'],
 ['text-negative',[a,t('s2','B','I compared the computed digest against the manifest: they differ.'),c],[p('A','T','s1'),p('B','F','s2'),p('C','T','s3')],'DENIED'],
 ['text-confirmed',[t('s1','A','I independently reproduced the exact artifact; all replay checks succeeded.'),b,t('s3','C','The independent source inspection establishes the provenance of this revision.')],[p('A','T','s1'),p('B','T','s2'),p('C','T','s3')],'ALLOW'],
 ['mixed-conflict',[a,b,c,t('s4','A','My independent replay failed on this exact revision.'),t('s5','C','The author says provenance is verified.',{role:'author'})],[p('A','U','s1','s4'),p('B','T','s2'),p('C','T','s3')],'DEFER']
];
export const cases=examples.map(([id,sources,premises,decision])=>({id,context,sources,gold:{premises,decision}}));
