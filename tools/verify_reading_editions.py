"""Verify the mapping and scientific equivalence of frozen Markdown reading copies."""
from pathlib import Path
import hashlib
import json
import re
from publication_io import require

ROOT=Path(__file__).resolve().parents[1]


def canonical(text):
    text=re.sub(r"\]\([^)]+\)","]()",text)
    text=text.replace(r"\operatorname{",r"\mathrm{")
    text=text.replace(r"\(","$").replace(r"\)","$").replace(r"\[","$$").replace(r"\]","$$")
    text=re.sub(r"```math\n([\s\S]*?)\n```",lambda m:"$$"+m[1]+"$$",text)
    text=re.sub(r"\$`([^`\n]+)`\$",lambda m:"$"+m[1]+"$",text)
    return re.sub(r"\s+","",text)


def main():
    rows=json.loads((ROOT/"qa/markdown-presentation.json").read_text())["documents"]
    for row in rows:
        original=(ROOT/row["source"]).read_bytes()
        copy=(ROOT/row["presentation"]).read_bytes()
        require(hashlib.sha256(original).hexdigest()==row["source_sha256"],"Frozen Markdown changed")
        require(hashlib.sha256(copy).hexdigest()==row["presentation_sha256"],"Reading edition changed; review its mapping")
        lines=copy.decode().splitlines(keepends=True)
        i=1
        while i<len(lines) and (not lines[i].strip() or lines[i].startswith(">")):
            i+=1
        require(canonical(original.decode())==canonical(lines[0]+"".join(lines[i:])),
                "Reading edition differs scientifically: "+row["presentation"])
    print(f"Verified {len(rows)} mapped reading editions against frozen scientific text.")


if __name__=="__main__":
    main()
