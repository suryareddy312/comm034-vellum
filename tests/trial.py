"""Run against a new local store, or explicitly give the URL of a test site."""
import argparse
from datetime import datetime, timezone
import itertools
import json
from pathlib import Path
from statistics import median
import sys
import time
import uuid
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from editor import CHOICES

parser=argparse.ArgumentParser()
parser.add_argument("--site",default="http://127.0.0.1:5058")
parser.add_argument("--pairs",type=int,default=3)
args=parser.parse_args()
base=args.site.rstrip("/")
client=requests.Session()
log=[]
tag=uuid.uuid4().hex[:8]


def compare(files, choices=CHOICES):
    start=time.perf_counter()
    response=client.post(base+"/analyse",files=[
        ("draft",(name,data,"text/plain")) for name,data in files
    ],data={"show":choices},timeout=120)
    response.raise_for_status()
    data=response.json()
    polls=0
    while not data["done"]:
        if time.perf_counter()-start>90:
            raise RuntimeError("Worker did not complete the trial")
        time.sleep(.15 if polls < 10 else .6)
        polls+=1
        response=client.get(base+"/jobs/"+data["ticket"],timeout=45)
        response.raise_for_status()
        data=response.json()
    elapsed=round((time.perf_counter()-start)*1000,2)
    modes=[d["mode"] for d in data["drafts"]]
    for d in data["drafts"]:
        assert set(d["metrics"]).intersection(CHOICES)==set(choices)
    log.append(dict(elapsed_ms=elapsed,modes=modes,polls=polls,
                    bytes=sum(len(row[1]) for row in files),analyses=choices))
    return elapsed,modes


def sample(n):
    block="A blue glaze covers the bowl. Look at the marks inside. "
    return (f"Trial {tag} number {n}. "+block*1350).encode()


def main():
    data=sample(0)
    for n in range(1,4):
        for c in itertools.combinations(CHOICES,n):
            compare([("options.txt",data)],c)
    cold,repeat,serial,batch=[],[],[],[]
    for n in range(args.pairs):
        raw=sample(n+1)
        elapsed,modes=compare([("first.txt",raw)])
        assert modes==["new"]
        cold.append(elapsed)
        elapsed,modes=compare([("renamed.txt",raw)])
        assert modes==["cached"]
        repeat.append(elapsed)
        def run_serial():
            serial.append(round(sum(compare([("single.txt",sample(f"s{n}-{k}"))])[0]
                                    for k in range(3)),2))
        def run_batch():
            files=[(f"draft{k}.txt",sample(f"b{n}-{k}")) for k in range(3)]
            elapsed,modes=compare(files)
            assert modes==["new"]*3
            batch.append(elapsed)
        for run in ([run_batch,run_serial] if n%2 else [run_serial,run_batch]):
            run()
    elapsed,modes=compare([("a.txt",data),("b.txt",sample("last")),("c.txt",sample("last"))])
    assert modes==["cached","new","duplicate"]
    summary={k:round(median(row),2) for k,row in zip(
        ("first","repeat","serial_three","batch_three"),(cold,repeat,serial,batch))}
    print(json.dumps(dict(test_time=datetime.now(timezone.utc).isoformat(),
                          site=base,pairs=args.pairs,medians_ms=summary,requests=log),indent=2))


if __name__=="__main__":
    main()
