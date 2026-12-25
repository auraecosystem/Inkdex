import tempfile
from pathlib import Path
from inkdex.core import index_repository, query, resolve_calls

def test_python_index_and_incremental(tmp_path):
    (tmp_path/"app.py").write_text("def target(x):\n    return x\n\ndef caller():\n    return target(1)\n")
    first=index_repository(tmp_path)
    assert first["changed"] == 1
    assert resolve_calls(tmp_path) >= 1
    symbols=query(tmp_path,"SELECT name FROM symbols")
    assert {x["name"] for x in symbols} >= {"target","caller"}
    second=index_repository(tmp_path)
    assert second["unchanged"] == 1 and second["changed"] == 0

def test_security_fact_detection(tmp_path):
    (tmp_path/"bad.py").write_text("import hashlib\nx = hashlib.md5(b'x').hexdigest()\n")
    index_repository(tmp_path)
    facts=query(tmp_path,"SELECT rule FROM facts")
    assert any(x["rule"]=="crypto.weak_hash" for x in facts)

def test_dependency_manifest(tmp_path):
    (tmp_path/"requirements.txt").write_text("requests==2.31.0\n")
    index_repository(tmp_path)
    deps=query(tmp_path,"SELECT name,version FROM dependencies")
    assert deps == [{"name":"requests","version":"2.31.0"}]
