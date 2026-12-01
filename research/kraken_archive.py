"""Read only selected CSV members of Kraken's official concatenated ZIP via HTTP ranges.
Bounded traffic; no credentials; ZIP CRC + CSV SHA-256, not a full-archive hash.
"""
import argparse
import bisect
import io
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tempfile
from urllib.request import Request, urlopen
import zipfile
from paper.import_kraken import convert, day

BASE="https://assets.kraken.com/marketing/institutions/"
URLS=[BASE+f"Kraken_OHLCVT_Full.zip.part{i:02d}" for i in range(5)]
SOURCE="https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data"
PUBLISHED_FULL_SHA256="bc273e9027470b07d790a7fa4df9bb43f0dfc527c20c6ecae48402e123e7b1c7"
LIMIT=128*1024*1024

class RemoteArchive(io.RawIOBase):
    def __init__(self,urls):
        self.parts=[]; self.ends=[]; self.pos=0; self.fetched=0
        for url in urls:
            # One-byte range also proves the CDN supports random access.
            with urlopen(Request(url,headers={"Range":"bytes=0-0","Accept-Encoding":"identity"}),timeout=30) as resp:
                m=re.fullmatch(r"bytes 0-0/(\d+)",resp.headers.get("Content-Range",""))
                if resp.status!=206 or not m or len(resp.read(2))!=1:
                    raise RuntimeError("Archive range requests unavailable: "+url)
                size=int(m[1]); etag=resp.headers.get("ETag")
                modified=resp.headers.get("Last-Modified")
                if not etag and not modified: raise RuntimeError("No version identity for archive part")
                self.parts.append({"url":url,"size":size,"etag":etag,"last_modified":modified})
                self.ends.append((self.ends[-1] if self.ends else 0)+size)
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self,offset,whence=0):
        pos=offset if whence==0 else self.pos+offset if whence==1 else self.ends[-1]+offset if whence==2 else -1
        if not 0<=pos<=self.ends[-1]: raise OSError("Seek outside archive")
        self.pos=pos
        return pos
    def read(self,size=-1):
        size=self.ends[-1]-self.pos if size<0 else min(size,self.ends[-1]-self.pos)
        if self.fetched+size>LIMIT: raise RuntimeError("Archive transfer budget exceeded")
        chunks=[]
        while size:
            i=bisect.bisect_right(self.ends,self.pos)
            part=self.parts[i]; local=self.pos-(self.ends[i-1] if i else 0)
            n=min(size,part["size"]-local)
            headers={"Range":f"bytes={local}-{local+n-1}","Accept-Encoding":"identity"}
            if part["etag"] and not part["etag"].startswith("W/"): headers["If-Match"]=part["etag"]
            elif part["last_modified"]: headers["If-Unmodified-Since"]=part["last_modified"]
            with urlopen(Request(part["url"],headers=headers),timeout=60) as resp:
                expected=f"bytes {local}-{local+n-1}/{part['size']}"
                if resp.status!=206 or resp.headers.get("Content-Range")!=expected or (part["etag"] and resp.headers.get("ETag")!=part["etag"]) or (part["last_modified"] and resp.headers.get("Last-Modified")!=part["last_modified"]):
                    raise RuntimeError("Archive part changed or range unsupported")
                data=resp.read(n+1)
                if len(data)!=n: raise RuntimeError("Truncated or oversized range")
            chunks.append(data); self.pos+=n; self.fetched+=n; size-=n
        return b"".join(chunks)

def extract_members(archive,dest,start,end,provenance):
    if dest.exists(): raise FileExistsError("Use a new data directory")
    records=[]
    with tempfile.TemporaryDirectory() as td:
        for pair,prefix in (("BTC/EUR",r"(?:XBT|BTC)"),("ETH/EUR","ETH")):
            for minutes in (60,240,1440):
                regex=re.compile(prefix+"EUR_"+str(minutes)+r"\.csv",re.I)
                matches=[x for x in archive.infolist() if regex.fullmatch(PurePosixPath(x.filename).name)]
                if len(matches)!=1: raise RuntimeError("Missing or ambiguous archive member: "+pair+" "+str(minutes))
                info=matches[0]
                if info.file_size>64*1024*1024: raise RuntimeError("CSV extraction limit exceeded")
                src=Path(td)/PurePosixPath(info.filename).name
                src.write_bytes(archive.read(info))
                record=convert(src,dest,pair,minutes,start,end)
                record.update(archive_member=info.filename,zip_crc32=f"{info.CRC:08x}",source_authenticity=("official full archive SHA-256 verified" if provenance["full_hash_verified"] else "official HTTPS member; CRC checked; full archive SHA-256 not verified"))
                p=dest/record["output_file"]
                p.with_suffix(".manifest.json").write_text(json.dumps(record,indent=2))
                records.append(record)
                print(json.dumps(record),flush=True)
    return records

def acquire(dest,start,end,local_archive=None):
    dest=dest.resolve()
    if dest.exists(): raise FileExistsError("Use a new data directory")
    provenance={"source":SOURCE,"published_full_sha256":PUBLISHED_FULL_SHA256,"full_hash_verified":False}
    if local_archive is not None:
        with local_archive.open("rb") as f:
            actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=PUBLISHED_FULL_SHA256: raise ValueError("Full archive SHA-256 mismatch; wrong snapshot or damaged download")
        provenance.update(full_hash_verified=True,archive_sha256=actual)
        with zipfile.ZipFile(local_archive) as archive:
            records=extract_members(archive,dest,start,end,provenance)
    else:
        with RemoteArchive(URLS) as remote, zipfile.ZipFile(remote) as archive:
            records=extract_members(archive,dest,start,end,provenance)
            provenance.update(parts=remote.parts,bytes_transferred=remote.fetched)
    provenance["members"]=records
    (dest/"archive_provenance.json").write_text(json.dumps(provenance,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path);p.add_argument("--archive",type=Path,help="Local full ZIP, checked against Kraken's published SHA-256")
    p.add_argument("--start",type=day,default=day("20190101"));p.add_argument("--end",type=day,default=day("20261001"))
    a=p.parse_args();acquire(a.dest,a.start,a.end,a.archive)
