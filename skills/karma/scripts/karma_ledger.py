#!/usr/bin/env python3
"""KARMA v3: local tamper-evident QA ledger, zero paid services.

Full chain verification precedes each batch append; batching amortizes validation.
Not immutable or externally anchored; use independent signed/WORM checkpoints.
"""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import pathlib
import re
import stat
import sys
import uuid

MAX_EVENT_BYTES = 65536
MAX_BATCH = 1000
ALLOWED = {'OBSERVED','REPRODUCED','TRIAGED','FIX_PROPOSED','VERIFIED','REGRESSED','BLOCKED'}
SENSITIVE_KEYS = re.compile(r'(?i)(password|secret|token|api.?key|authorization|cookie|private.?key|credential|session)')
SENSITIVE_TEXT = re.compile(r'(?i)(bearer\s+\S+|(?:password|secret|token|api[_-]?key|authorization|cookie)\s*[:=]\s*\S+)')

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)

def digest(obj):
    return hashlib.sha256(canonical(obj).encode('utf-8')).hexdigest()

def sanitize(value, depth=0):
    if depth > 16: raise ValueError('excessive nesting')
    if isinstance(value, str): return SENSITIVE_TEXT.sub('[REDACTED]', value)[:8192]
    if isinstance(value, dict):
        if len(value) > 512: raise ValueError('too many object fields')
        return {str(k): ('[REDACTED]' if SENSITIVE_KEYS.search(str(k)) else sanitize(v,depth+1)) for k,v in value.items()}
    if isinstance(value, list):
        if len(value) > 1000: raise ValueError('too many array elements')
        return [sanitize(v,depth+1) for v in value]
    if value is None or isinstance(value,(bool,int,float)): return value
    raise ValueError('unsupported event value')

def safe_path(path):
    path=pathlib.Path(path)
    if path.is_symlink(): raise ValueError('refusing symlink path')
    if path.exists():
        s=path.stat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1: raise ValueError('not a regular singly-linked file')
    return path

def verify(path, checkpoint=None):
    path=safe_path(path)
    previous=None; count=0
    if path.exists():
        with path.open('rb') as stream:
            for raw in stream:
                count+=1
                if not raw.endswith(b'\n'): raise ValueError(f'incomplete line {count}')
                if len(raw)>MAX_EVENT_BYTES: raise ValueError(f'oversized line {count}')
                try: event=json.loads(raw)
                except (UnicodeDecodeError,json.JSONDecodeError) as ex: raise ValueError(f'invalid JSON at {count}') from ex
                if not isinstance(event,dict) or event.get('sequence')!=count or event.get('previous_digest')!=previous:
                    raise ValueError(f'chain mismatch at {count}')
                supplied=event.get('event_digest')
                if not isinstance(supplied,str) or supplied!=digest({k:v for k,v in event.items() if k!='event_digest'}):
                    raise ValueError(f'digest mismatch at {count}')
                previous=supplied
    result={'events':count,'head_digest':previous,'status':'PASS'}
    if checkpoint is not None:
        checkpoint=safe_path(checkpoint)
        trusted=json.loads(checkpoint.read_text(encoding='utf-8'))
        if trusted.get('events')!=count or trusted.get('head_digest')!=previous:
            raise ValueError('trusted checkpoint mismatch; possible truncation/rewrite')
        result['checkpoint']='MATCH'
    return result

def _fsync_parent(path):
    fd=os.open(str(path.parent),os.O_RDONLY | getattr(os,'O_DIRECTORY',0))
    try: os.fsync(fd)
    finally: os.close(fd)

def append_batch(path,payloads):
    path=safe_path(path)
    if not isinstance(payloads,list) or not 1<=len(payloads)<=MAX_BATCH: raise ValueError('batch must contain 1..1000 events')
    cleaned=[]
    for payload in payloads:
        if not isinstance(payload,dict): raise ValueError('event must be an object')
        if payload.get('status','OBSERVED') not in ALLOWED: raise ValueError('invalid status')
        obj=sanitize(payload)
        if len(canonical(obj).encode('utf-8')) > MAX_EVENT_BYTES-1024: raise ValueError('event too large')
        cleaned.append(obj)
    path.parent.mkdir(parents=True,exist_ok=True)
    lock=safe_path(path.with_suffix(path.suffix+'.lock'))
    lockfd=os.open(str(lock),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(lockfd,'a+') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX)
        state=verify(path)
        previous=state['head_digest']; items=[]
        for i,obj in enumerate(cleaned,1):
            event={k:v for k,v in obj.items() if k not in ('event_digest','sequence','previous_digest','event_id','timestamp_utc','schema_version')}
            event.update(schema_version='1.2',event_id=str(uuid.uuid4()),timestamp_utc=dt.datetime.now(dt.timezone.utc).isoformat(),sequence=state['events']+i,previous_digest=previous)
            event['event_digest']=digest(event)
            line=(canonical(event)+'\n').encode('utf-8')
            if len(line)>MAX_EVENT_BYTES: raise ValueError('serialized event too large')
            items.append((event,line));previous=event['event_digest']
        fd=os.open(str(path),os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o600)
        try:
            if os.fstat(fd).st_nlink!=1: raise ValueError('refusing hardlinked ledger')
            data=b''.join(line for _,line in items)
            # Complete writes even if the OS returns a short write.
            with os.fdopen(fd,'ab',closefd=False) as stream:
                stream.write(data);stream.flush();os.fsync(stream.fileno())
        finally: os.close(fd)
        _fsync_parent(path)
        return [event for event,_ in items]

def append(path,payload): return append_batch(path,[payload])[0]

def make_checkpoint(path,destination):
    # Local checkpoint is NOT independently trusted; copy to separately controlled WORM storage.
    path=safe_path(path);dest=safe_path(destination)
    if dest.exists(): raise ValueError('checkpoint destination already exists')
    lock=safe_path(path.with_suffix(path.suffix+'.lock'))
    lockfd=os.open(str(lock),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(lockfd,'a+') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX)
        state=verify(path)
        state.update(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),note='Copy independently to signed WORM storage; local copy is not trusted')
        fd=os.open(str(dest),os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w',encoding='utf-8') as out:
            out.write(canonical(state)+'\n');out.flush();os.fsync(out.fileno())
        _fsync_parent(dest)
        return state

def main():
    parser=argparse.ArgumentParser(description='KARMA v3 forensic ledger')
    sub=parser.add_subparsers(dest='command',required=True)
    a=sub.add_parser('append');a.add_argument('ledger');a.add_argument('event_json')
    b=sub.add_parser('append-batch');b.add_argument('ledger');b.add_argument('events_json_array')
    v=sub.add_parser('verify');v.add_argument('ledger');v.add_argument('--checkpoint')
    c=sub.add_parser('checkpoint');c.add_argument('ledger');c.add_argument('output')
    args=parser.parse_args()
    try:
        if args.command=='append': out=append(args.ledger,json.loads(pathlib.Path(args.event_json).read_text(encoding='utf-8')))
        elif args.command=='append-batch': out={'appended':len(append_batch(args.ledger,json.loads(pathlib.Path(args.events_json_array).read_text(encoding='utf-8'))))}
        elif args.command=='verify': out=verify(args.ledger,args.checkpoint)
        else: out=make_checkpoint(args.ledger,args.output)
        print(canonical(out))
    except (ValueError,OSError,json.JSONDecodeError) as exc:
        print('FAIL: '+str(exc),file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
