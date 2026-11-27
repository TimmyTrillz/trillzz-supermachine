"""Decode the local MT5 cache by its timestamp/bid/ask block layout."""
import hashlib
import re
import zlib

import numpy as np


def blocks(data):
    until=0
    view=memoryview(data)
    for match in re.finditer(b"\x78[\x01\x5e\x9c\xda]",data):
        offset=match.start()
        if offset<until:
            continue
        stream=zlib.decompressobj()
        chunks=[]
        try:
            pos=offset
            while pos<len(data) and not stream.eof:
                nxt=min(pos+65_536,len(data))
                chunks.append(stream.decompress(view[pos:nxt]))
                pos=nxt
            if stream.eof:
                until=pos-len(stream.unused_data)
                block=b"".join(chunks)
                if len(block)>=16:
                    yield block
        except zlib.error:
            continue


def timestamp_block(b):
    return len(b)%8==0 and 1_500_000_000_000<=int.from_bytes(b[:8],"little")<=1_900_000_000_000


def tape(path, symbol, intervals, *, price_bounds=(500, 100_000)):
    raw=path.read_bytes()
    if int.from_bytes(raw[:4],"little")!=509 or symbol.encode("utf-16-le") not in raw[:512]:
        raise ValueError(f"Unexpected header {path}")
    pending=[]
    found={}
    total=0
    block_count=0
    for b in blocks(raw):
        if timestamp_block(b):
            pending=[b]
            continue
        if not pending:
            continue
        pending.append(b)
        if len(pending)!=5:
            continue
        if len({len(pending[k]) for k in (0,3,4)})!=1:
            raise ValueError(f"Timestamp and price lengths differ: {path}")
        t=np.cumsum(np.frombuffer(pending[0],dtype="<u8"),dtype=np.int64)
        bid,ask=(np.frombuffer(pending[k],dtype="<f8") for k in (3,4))
        pending=[]
        valid=np.isfinite(bid)&np.isfinite(ask)&(bid>0)&(ask>=bid)
        if (not valid.any() or np.any(np.diff(t)<0) or t[-1]-t[0]>172_800_000
                or not price_bounds[0]<np.median(bid[valid])<price_bounds[1]):
            raise ValueError(f"Unexpected timestamp or quote data: {path}")
        total+=len(t)
        block_count+=1
        for day,(a,z) in intervals.items():
            if z<t[0] or a>t[-1]:
                continue
            i,j=np.searchsorted(t,(a,z))
            mask=valid[i:j]
            if mask.any():
                found.setdefault(day,[]).append((t[i:j][mask],bid[i:j][mask],ask[i:j][mask]))
    if not block_count:
        raise RuntimeError(f"No price blocks: {path}")
    checked={}
    for day,parts in found.items():
        values=tuple(np.concatenate(xs) for xs in zip(*parts))
        order=np.argsort(values[0],kind="stable")
        checked[day]=tuple(x[order] for x in values)
    return checked,dict(file=path.name,symbol=symbol,sha256=hashlib.sha256(raw).hexdigest(),
                        blocks=block_count,raw_records=total,sessions=len(checked))
