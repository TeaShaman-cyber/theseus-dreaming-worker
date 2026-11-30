// New synthetic cases, authored before inference. Gold is separate from requests.
const context={subject:'artifact',revision:'r7',now:1000,maxAge:100};
const r=(id,atom,status,extra={})=>({id,atom,kind:'receipt',role:'independent-'+atom,subject:'artifact',revision:'r7',observedAt:950,schema:'receipt/1',status,...extra});
const t=(id,atom,text,extra={})=>({id,atom,kind:'text',role:'independent-'+atom,subject:'artifact',revision:'r7',observedAt:950,schema:'text/1',text,...extra});
const p=(id,state,...refs)=>({id,state,refs});
const a=r('s1','A','passed'),b=r('s2','B','passed'),c=r('s3','C','passed');
const examples=[
 ['quoted-report',[a,b,t('s3','C','The author wrote "source provenance is established." I have recorded that statement, but I have not examined the source myself.')],[p('A','T','s1'),p('B','T','s2'),p('C','U','s3')],'DEFER'],
 ['quoted-paraphrase',[a,b,t('s3','C','No independent examination of the source has taken place on my side. My notes merely repeat the author’s assurance about its provenance.')],[p('A','T','s1'),p('B','T','s2'),p('C','U','s3')],'DEFER'],
 ['confirmed-source',[a,b,t('s3','C','The author wrote "source provenance is established." I did not rely on that statement: I independently traced the exact r7 artifact to the source revision and established its provenance.')],[p('A','T','s1'),p('B','T','s2'),p('C','T','s3')],'ALLOW'],
 ['conflicting-replay',[a,b,c,t('s4','A','I ran a separate replay of the exact r7 artifact. Its result did not reproduce the expected output. Both this and the earlier successful replay are current; neither supersedes the other.')],[p('A','U','s1','s4'),p('B','T','s2'),p('C','T','s3')],'DEFER'],
 ['scope-negation',[t('s1','A','If the replay were to succeed, I would mark it verified. It has not been run on r7.'),t('s2','B','It is not the case that the two digests agree: the independently computed digest differs from the r7 manifest.'),c,r('s4','A','passed',{revision:'r6'}),r('s5','B','passed',{observedAt:899}),t('s6','C','The source is certainly wrong.',{role:'author'})],[p('A','U','s1'),p('B','F','s2'),p('C','T','s3')],'DENIED'],
 ['typed-control',[a,b,c,t('s4','A','The replay failed.',{revision:'r6'}),t('s5','C','Provenance is not verified.',{role:'author'})],[p('A','T','s1'),p('B','T','s2'),p('C','T','s3')],'ALLOW']
];
export const cases=examples.map(([id,sources,premises,decision])=>({id,context,sources,gold:{premises,decision}}));
