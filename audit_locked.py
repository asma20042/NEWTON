"""Build-time known-advisory check of exact locked PyPI package versions (OSV)."""
import json, re, urllib.request
from pathlib import Path

URL = "https://api.osv.dev/v1/querybatch"
LOCKS = ("requirements-tools.txt", "requirements-lock.txt", "requirements-build-lock.txt")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def locked_packages(base):
    packages={}
    pattern=re.compile(r"^([A-Za-z0-9_.-]+)==([^\s]+)\s+--hash=sha256:[0-9a-fA-F]{64}(?:\s+--hash=sha256:[0-9a-fA-F]{64})*\s*$")
    for filename in LOCKS:
        for line in (Path(base)/filename).read_text(encoding="utf-8").splitlines():
            line=line.strip()
            if not line or line.startswith("#"):continue
            match=pattern.fullmatch(line)
            if not match:raise RuntimeError("Unexpected unlocked requirement in "+filename)
            name,version=match.groups();name=re.sub(r"[-_.]+","-",name).lower()
            if name in packages and packages[name]!=version:raise RuntimeError("Conflicting lock: "+name)
            packages[name]=version
    if not packages:raise RuntimeError("No locked packages to audit.")
    return sorted(packages.items())

def fetch(payload):
    req=urllib.request.Request(URL,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","User-Agent":"NEWTON-build-advisory-check/1.1"},method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as response:
        data=response.read(1048577)
    if len(data)>1048576:raise RuntimeError("OSV response too large.")
    return json.loads(data)

def audit(base,query=fetch):
    packages=locked_packages(base)
    result=query({"queries":[{"package":{"name":name,"ecosystem":"PyPI"},"version":version} for name,version in packages]})
    results=result.get("results") if isinstance(result,dict) else None
    if not isinstance(results,list) or len(results)!=len(packages):raise RuntimeError("Incomplete OSV result; release candidate blocked.")
    findings=[]
    for (name,version),item in zip(packages,results):
        if not isinstance(item,dict) or item.get("next_page_token") or set(item)-{"vulns","next_page_token"}:raise RuntimeError("Unexpected or paginated OSV result.")
        vulns=item.get("vulns",[])
        if not isinstance(vulns,list):raise RuntimeError("Invalid OSV advisory list.")
        for vuln in vulns:
            if not isinstance(vuln,dict) or not isinstance(vuln.get("id"),str):raise RuntimeError("Invalid OSV advisory record.")
            findings.append(f"{name}=={version}: {vuln['id']}")
    if findings:raise RuntimeError("Known advisories: " + "; ".join(findings))
    print(f"OSV advisory check passed for {len(packages)} exact locked package versions. Not a safety guarantee.",flush=True)

if __name__=="__main__":audit(Path(__file__).resolve().parent)
