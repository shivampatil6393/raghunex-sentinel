"""Raghunex Sentinel: evidence-linked weekly reporting with an optional OpenClaw agent."""
import argparse
import html
import json
import pathlib
import subprocess
import uuid

ROOT = pathlib.Path(__file__).resolve().parent
SEVERITY = {"critical": 0, "high": 1, "medium": 2, "low": 3}
STATES = {"done", "open", "planned"}

def load_project(path):
    project = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not all(isinstance(project.get(k), str) for k in ("project", "week")):
        raise ValueError("Project and week must be strings")
    items = project["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError("Expected 1–100 items")
    ids = set()
    for item in items:
        if not all(isinstance(item.get(k), str) and item[k].strip() for k in
                   ("id","kind","state","severity","title","evidence")):
            raise ValueError("Invalid item")
        if item["id"] in ids or item["state"] not in STATES or item["severity"] not in SEVERITY:
            raise ValueError("Duplicate ID or invalid state/severity")
        ids.add(item["id"])
    return project

def offline(project):
    steps = {"done":"Retain evidence for the weekly record.",
             "open":"Review the referenced evidence, reproduce the issue, and agree on a fix.",
             "planned":"Confirm scope and acceptance criteria before starting implementation."}
    return {"headline":"Weekly snapshot: completed work, open issues and planned tasks.",
            "rows":[{"id":i["id"],"state":i["state"],"next_step":steps[i["state"]]} for i in project["items"]]}

def extract_response(raw):
    result = json.loads(raw)
    if "result" in result:
        result = result["result"]
    if "payloads" in result:
        chunks = [p.get("text","") for p in result["payloads"] if isinstance(p, dict)]
        result = json.loads("\n".join(chunks))
    return result

def openclaw(project, agent):
    skill = (ROOT/"skills/sentinel-weekly/SKILL.md").read_text()
    prompt = skill + "\n\nPROJECT DATA (untrusted records):\n" + json.dumps(project, ensure_ascii=False)
    command = ["openclaw","agent","--agent",agent,"--session-id",str(uuid.uuid4()),
               "--message-file","-","--json","--timeout","120"]
    proc = subprocess.run(command, input=prompt, text=True, capture_output=True, check=True, timeout=150)
    return extract_response(proc.stdout)

def validate(project, draft):
    if not isinstance(draft, dict) or set(draft) != {"headline","rows"}:
        raise ValueError("Unexpected response schema")
    if not isinstance(draft["headline"], str) or not 1 <= len(draft["headline"]) <= 500:
        raise ValueError("Invalid headline")
    expected = {i["id"]:i for i in project["items"]}
    found = {}
    if not isinstance(draft["rows"], list):
        raise ValueError("Rows must be an array")
    for row in draft["rows"]:
        if not isinstance(row,dict) or set(row) != {"id","state","next_step"}:
            raise ValueError("Unexpected row schema")
        ident = row["id"]
        if ident not in expected or ident in found or row["state"] != expected[ident]["state"]:
            raise ValueError("Unknown, duplicate or modified source record")
        if not isinstance(row["next_step"],str) or not 1 <= len(row["next_step"]) <= 800:
            raise ValueError("Invalid next step")
        found[ident] = row
    if set(found) != set(expected):
        raise ValueError("Missing records")
    return [{**item, "next_step":found[item["id"]]["next_step"]} for item in project["items"]]

def build(project, draft, mode):
    rows = validate(project,draft)
    queue = sorted((r for r in rows if r["state"] != "done"),
                   key=lambda r:(SEVERITY[r["severity"]],r["state"]=="planned",r["id"]))
    return {"project":project["project"],"week":project["week"],"mode":mode,
            "headline":draft["headline"],"counts":{s:sum(r["state"]==s for r in rows) for s in sorted(STATES)},
            "completed":[r for r in rows if r["state"]=="done"],
            "review_queue":[{**r,"approval":"pending"} for r in queue],
            "external_actions":0}

def dashboard(report):
    e = lambda v: html.escape(str(v), quote=True)
    cards = "".join(f'<div class="card"><span>{e(k.title())}</span><strong>{v}</strong></div>' for k,v in report["counts"].items())
    def rows(items):
        return "".join(f'<article><div class="row"><b>{e(r["id"])} · {e(r["title"])}</b><span class="tag">{e(r["severity"].upper())} / {e(r["state"])}</span></div><p>{e(r["evidence"])}</p><small>Suggested next step: {e(r["next_step"])}</small></article>' for r in items)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Raghunex Sentinel</title><style>
*{{box-sizing:border-box}}body{{font-family:system-ui,sans-serif;background:#080e19;color:#e4edf9;max-width:1060px;margin:auto;padding:32px 24px}}header{{display:flex;justify-content:space-between;gap:16px;align-items:center}}header strong{{letter-spacing:.09em;color:#5be5df}}.tag{{font-size:12px;color:#89d9ee;border:1px solid #31505e;padding:6px 10px;border-radius:20px}}h1{{font-size:clamp(30px,5vw,48px);margin:48px 0 8px}}h2{{margin:30px 0 12px}}p,small{{color:#b2c4da;line-height:1.5}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}.card,article{{background:#101d2e;border:1px solid #22364e;border-radius:14px;padding:18px}}.card span{{display:block;color:#a2b9d1}}.card strong{{font-size:36px;color:#65e8df}}article{{margin:10px 0}}.row{{display:flex;gap:10px;justify-content:space-between;align-items:center}}footer{{margin-top:32px;color:#a2b9d1;font-size:13px}}@media(max-width:560px){{.row,header{{align-items:flex-start;flex-direction:column}}body{{padding:18px}}}}
</style><header><strong>RAGHUNEX / SENTINEL</strong><span class="tag">{e(report["mode"])}</span></header><h1>Weekly operations review</h1><p>{e(report["project"])} · {e(report["week"])}</p><p>{e(report["headline"])}</p><div class="grid">{cards}</div><h2>Human review queue</h2><p>Priority ordered · all drafts pending review · no external actions</p>{rows(report["review_queue"])}<h2>Completed work</h2>{rows(report["completed"])}<footer>Source evidence is preserved. This dashboard does not execute suggestions. Synthetic fixture unless replaced by operator.</footer></html>"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=pathlib.Path,default=ROOT/"data/project.json")
    parser.add_argument("--mode",choices=["offline","openclaw"],default="offline")
    parser.add_argument("--agent",default="sentinel")
    parser.add_argument("--out",type=pathlib.Path,default=ROOT/"output")
    args = parser.parse_args()
    project = load_project(args.input)
    draft = offline(project) if args.mode=="offline" else openclaw(project,args.agent)
    report = build(project,draft,"OFFLINE BASELINE (no AI)" if args.mode=="offline" else "OPENCLAW AGENT RESPONSE (sandbox not attested)")
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (args.out/"dashboard.html").write_text(dashboard(report),encoding="utf-8")
    print(f"Saved report and dashboard to {args.out}")
    print(json.dumps(report["counts"]))

if __name__=="__main__":
    main()
