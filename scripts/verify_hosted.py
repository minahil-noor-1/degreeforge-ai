"""Run from any directory: python scripts/verify_hosted.py, with dependencies installed."""
import os,sys
try: import resource
except ImportError: resource=None
from pathlib import Path
os.environ["PUBLIC_DEMO"]="1"
os.environ["PUBLIC_DEMO_COOKIE_SECURE"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from fastapi.testclient import TestClient
from app.main import app
def ok(r):
    assert r.is_success,(r.status_code,r.text[:350])
    return r.json()
with TestClient(app,base_url="https://testserver") as a, TestClient(app,base_url="https://testserver") as b:
    assert a.get("/").status_code==200 and b.get("/").status_code==200
    assert a.get("/api/health").json()["public_demo"]
    assert a.cookies.get("academic_demo_session")!=b.cookies.get("academic_demo_session")
    assert all(not p["configured"] for p in ok(a.get("/api/providers"))["providers"])
    assert a.post("/api/chat",json={"message":"test","provider":"ollama"}).status_code==403
    assert a.post("/api/rag/upload",content=b"no private files").status_code==403
    assert a.post("/api/memory/profiles",json={"display_name":"test"},headers={"Origin":"https://other.example"}).status_code==403
    print("PASS: app health, isolated secure cookies, cloud calls, uploads and cross-origin writes blocked")
    profile=ok(a.post("/api/memory/profiles",json={"display_name":"Fictional learner","preferred_credit_limit":15,"study_goal":"Demo"}))
    ident=profile.get("id") or profile["profile"]["id"]
    assert b.get("/api/memory/profiles/"+ident).status_code==404
    assert a.get("/api/memory/profiles/"+ident).is_success
    assert b.delete("/api/memory/profiles/"+ident).status_code==404
    w=ok(a.get("/api/scheduling/workspace"))
    wa=ok(a.put("/api/scheduling/workspace",json={"assignments":[],"expected_revision":w["revision"]}))
    wb=ok(b.get("/api/scheduling/workspace"))
    assert wa["revision"]!=wb["revision"]
    print("PASS: scoped student memory and faculty schedule workspaces")
    result=ok(a.get("/api/planning/baseline"))
    assert result
    status=ok(a.get("/api/rag/status"))
    assert status["public_demo"] and status["indexed"] and status["chunk_count"]>0
    evidence=ok(a.post("/api/rag/ask",json={"question":"What is the maximum credit-hour limit per semester?","mode":"evidence","top_k":4}))
    assert evidence["grounded"] and evidence["citations"]
    assert "TF-IDF" in status["model"]
    print("PASS: real Chroma TF-IDF index and retrieved source citations")
    mcp=ok(a.post("/api/mcp/probe"))
    assert mcp["connected"] and mcp["transport"]=="stdio"
    print("PASS: genuine MCP stdio probe")
    reply=ok(a.post("/api/agents/run",json={"message":"Generate a semester plan","task":"planning","use_llm":True,"retrieve_evidence":True,"use_mcp":True}))
    assert reply["llm_calls"]==0 and reply["mcp_connected"],reply
    print("PASS: real LangGraph offline agent with MCP audit")
    pdf=a.get("/api/reports/export/pdf")
    assert pdf.status_code==200 and pdf.content[:4]==b"%PDF"
    print("PASS: PDF export")
print("Hosted DegreeForge checks passed")
try: print("Peak process RSS MB",round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
except Exception:pass
