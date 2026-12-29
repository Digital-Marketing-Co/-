#!/usr/bin/env python3
"""CLARITY explicit lexical revision preview; non-mutating and offline."""
import argparse
import json
import re
import sys
VERSION = "1.0.0"
WORD = re.compile(r"(?<!\\w)([\\w]+)(?!\\w)", re.UNICODE)
PROTECTED = re.compile(r"(```[\\s\\S]*?```|`[^`\\n]+`|https?://[^\\s<>]+|\\b[\\w.+-]+@[\\w.-]+\\.[A-Za-z]{2,})")
def plural(word):
    if re.search(r"[^aeiou]y$", word, re.I):
        return word[:-1] + "ies"
    if re.search(r"(?:s|x|z|ch|sh)$", word, re.I):
        return word + "es"
    return word + "s"
def case_like(old, new):
    if old.isupper(): return new.upper()
    if old.islower(): return new.lower()
    if old.istitle(): return new.title()
    return new
def rules(mapping):
    if not isinstance(mapping,dict) or not mapping:
        raise ValueError("nonempty mapping required")
    output = {}
    for old,new in mapping.items():
        if not isinstance(old,str) or not isinstance(new,str) or not old.isalpha() or not new.isalpha():
            raise ValueError("alphabetic source and target words required")
        for source,target in ((old,new),(plural(old),plural(new))):
            key=source.casefold()
            if key in output and output[key] != target:
                raise ValueError("conflicting morphology rules")
            output[key]=target
    return output
def annotate(text,mapping,protect=True):
    if not isinstance(text,str):
        raise TypeError("text must be a string")
    replacements=rules(mapping)
    protected=[m.span() for m in PROTECTED.finditer(text)] if protect else []
    changes=[]; result=[]; last=0
    for match in WORD.finditer(text):
        before=match.group()
        value=replacements.get(before.casefold())
        if not value or any(a <= match.start() < b for a,b in protected):
            continue
        after=case_like(before,value)
        if after == before: continue
        result.extend((text[last:match.start()],"~~"+before+"~~ **"+after+"**"))
        changes.append({"start":match.start(),"end":match.end(),"before":before,
                        "after":after,"reason":"explicit lexical mapping"})
        last=match.end()
    result.append(text[last:])
    return {"version":VERSION,"original":text,"annotated":"".join(result),
            "changed_count":len(changes),"changes":changes,
            "note":"Preview only. Rich-text and semantic edits require review."}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mapping",required=True)
    p.add_argument("--text")
    a=p.parse_args()
    try:
        text=a.text if a.text is not None else sys.stdin.read()
        print(json.dumps(annotate(text,json.loads(a.mapping)),ensure_ascii=False,indent=2))
    except (TypeError,ValueError) as err:
        print(json.dumps({"error":str(err)}),file=sys.stderr)
        raise SystemExit(2)
if __name__ == "__main__":
    main()
