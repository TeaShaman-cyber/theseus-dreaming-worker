"""Freeze full public comment bodies, not generated summaries."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
SOURCES={
    "round5-plan":("theseus-model-usage-lab",7388583434,34),
    "round5-result":("theseus-model-usage-lab",7389484758,34),
    "round5-reconciled":("theseus-model-usage-lab",7390213268,34),
    "round5-final":("theseus-model-usage-lab",7390569255,34),
    "numeric-partial":("theseus-model-usage-lab",7352915107,32),
    "numeric-terminal":("theseus-model-usage-lab",7353741971,32),
    "gcp-plan":("theseus-cloud-shell",7349721186,72),
    "gcp-accepted":("theseus-cloud-shell",7349787886,72),
    "r04-result":("theseus-public-observatory",7254789873,86),
    "r04-merged":("theseus-public-observatory",7254828959,86),
    "c15-result":("theseus-public-observatory",7257496853,91),
    "c15-merged":("theseus-public-observatory",7257573980,91),
}


def api(path):
    return json.loads(subprocess.check_output(["gh","api",path]))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def sources():
    visibility={}
    out={}
    for key,(repo,cid,issue) in SOURCES.items():
        name="TeaShaman-cyber/"+repo
        if name not in visibility:
            visibility[name]=api("repos/"+name)["visibility"]
        if visibility[name]!="public":
            raise ValueError("nonpublic source")
        row=api(f"repos/{name}/issues/comments/{cid}")
        text=row["body"]
        if row["id"]!=cid or not row["issue_url"].endswith(f"/{name}/issues/{issue}") or not 1<=len(text)<=1800:
            raise ValueError("source identity or size")
        out[key]=dict(kind="public-comment",created_at=row["created_at"],
            updated_at=row["updated_at"],url=row["html_url"],repository=name,
            comment_id=cid,issue=issue,text=text,text_sha256=digest(text),
            body_sha256=digest(text),span=[0,len(text)])
    return out


if __name__=="__main__":
    with (HERE/"sources.json").open("x") as f:
        json.dump(sources(),f,ensure_ascii=False,sort_keys=True,indent=2)
        f.write("\n")
