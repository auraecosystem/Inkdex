from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Iterable

DB_DIR = ".inkdex"
DEFAULT_IGNORES = {".git", ".inkdex", ".venv", "venv", "__pycache__", "node_modules", "dist", "build", "vendor", ".next", "target"}
EXTENSIONS = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".ts": "typescript", ".tsx": "typescript", ".go": "go", ".rs": "rust", ".java": "java", ".kt": "kotlin", ".php": "php", ".cs": "csharp", ".sol": "solidity", ".vy": "vyper"}
MAX_FILE_SIZE = 5 * 1024 * 1024

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, digest TEXT NOT NULL, language TEXT NOT NULL, size INTEGER NOT NULL, indexed_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS symbols(id INTEGER PRIMARY KEY, path TEXT NOT NULL, name TEXT NOT NULL, qualified TEXT NOT NULL, kind TEXT NOT NULL, line INTEGER NOT NULL, end_line INTEGER NOT NULL, signature TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS symbols_name ON symbols(name);
CREATE INDEX IF NOT EXISTS symbols_qualified ON symbols(qualified);
CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, path TEXT NOT NULL, caller TEXT NOT NULL, callee TEXT NOT NULL, line INTEGER NOT NULL, resolved TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS calls_callee ON calls(callee);
CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY, path TEXT NOT NULL, module TEXT NOT NULL, line INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS dependencies(id INTEGER PRIMARY KEY, path TEXT NOT NULL, name TEXT NOT NULL, version TEXT DEFAULT '', scope TEXT DEFAULT 'runtime');
CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY, path TEXT NOT NULL, category TEXT NOT NULL, rule TEXT NOT NULL, line INTEGER NOT NULL, evidence TEXT NOT NULL, confidence REAL DEFAULT 0.5);
"""

def connect(root: Path) -> sqlite3.Connection:
    directory = root / DB_DIR
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(directory / "index.sqlite3")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db

def ignored(path: Path, root: Path, patterns: list[str]) -> bool:
    rel = path.relative_to(root).as_posix()
    if any(part in DEFAULT_IGNORES for part in path.relative_to(root).parts):
        return True
    return any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(path.name, p) for p in patterns)

def read_ignore(root: Path) -> list[str]:
    result = []
    for name in (".gitignore", ".inkdexignore"):
        p = root / name
        if p.exists():
            result.extend(x.strip() for x in p.read_text(errors="ignore").splitlines() if x.strip() and not x.lstrip().startswith("#"))
    return result

def walk(root: Path) -> Iterable[Path]:
    patterns = read_ignore(root)
    for base, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if not ignored(Path(base) / d, root, patterns) and not (Path(base) / d).is_symlink()]
        for name in names:
            p = Path(base) / name
            if p.is_symlink() or p.suffix.lower() not in EXTENSIONS or ignored(p, root, patterns):
                continue
            try:
                if p.stat().st_size <= MAX_FILE_SIZE:
                    yield p
            except OSError:
                continue

def python_extract(path: str, source: str) -> tuple[list[dict], list[dict], list[dict]]:
    tree = ast.parse(source)
    symbols, calls, imports = [], [], []
    class_stack: list[str] = []
    function_stack: list[str] = []
    class Visitor(ast.NodeVisitor):
        def visit_ClassDef(self, node):
            q = ".".join(class_stack + [node.name])
            symbols.append(dict(name=node.name, qualified=q, kind="class", line=node.lineno, end_line=getattr(node, "end_lineno", node.lineno), signature=""))
            class_stack.append(node.name); self.generic_visit(node); class_stack.pop()
        def visit_FunctionDef(self, node):
            q = ".".join(class_stack + function_stack + [node.name])
            args = [a.arg for a in node.args.args]
            signature = f"({', '.join(args)})"
            symbols.append(dict(name=node.name, qualified=q, kind="function", line=node.lineno, end_line=getattr(node, "end_lineno", node.lineno), signature=signature))
            function_stack.append(node.name); self.generic_visit(node); function_stack.pop()
        visit_AsyncFunctionDef = visit_FunctionDef
        def visit_Import(self, node):
            for alias in node.names: imports.append(dict(module=alias.name, line=node.lineno))
        def visit_ImportFrom(self, node):
            imports.append(dict(module=node.module or "", line=node.lineno))
        def visit_Call(self, node):
            if isinstance(node.func, ast.Name): name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                bits=[]; cur=node.func
                while isinstance(cur, ast.Attribute): bits.append(cur.attr); cur=cur.value
                if isinstance(cur, ast.Name): bits.append(cur.id)
                name=".".join(reversed(bits))
            else: name=""
            if name: calls.append(dict(caller=".".join(class_stack+function_stack) or "<module>", callee=name, line=node.lineno))
            self.generic_visit(node)
    Visitor().visit(tree)
    return symbols, calls, imports

def generic_extract(source: str) -> tuple[list[dict], list[dict], list[dict]]:
    symbols, calls, imports = [], [], []
    patterns = [
        (r"\b(?:function|def|fn|func)\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)", "function"),
        (r"\bclass\s+([A-Za-z_$][\w$]*)", "class"),
        (r"\b(?:contract|interface|library)\s+([A-Za-z_$][\w$]*)", "contract"),
    ]
    for pat, kind in patterns:
        for m in re.finditer(pat, source):
            line=source.count("\n",0,m.start())+1
            symbols.append(dict(name=m.group(1), qualified=m.group(1), kind=kind, line=line, end_line=line, signature=(m.group(2) if m.lastindex and m.lastindex>1 else "")))
    for m in re.finditer(r"\b(?:import|from)\s+['\"]?([@\w./-]+)", source):
        imports.append(dict(module=m.group(1), line=source.count("\n",0,m.start())+1))
    for m in re.finditer(r"\b([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)\s*\(", source):
        name=m.group(1)
        if name not in {"if","for","while","switch","catch","function","return","require","import"}:
            calls.append(dict(caller="<unknown>", callee=name, line=source.count("\n",0,m.start())+1))
    return symbols, calls, imports

def security_facts(path: str, source: str, language: str) -> list[dict]:
    rules = [
        ("secret.hardcoded", r"(?i)(?:api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]", "Potential hard-coded credential"),
        ("crypto.weak_hash", r"\b(?:md5|sha1)\s*\(", "Weak hash primitive"),
        ("tls.verify_disabled", r"(?i)(?:verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true)", "TLS certificate verification disabled"),
        ("sql.dynamic", r"(?i)(?:execute|query)\s*\([^)\n]*(?:\+|%s|\.format\s*\()", "Potential dynamically constructed SQL"),
        ("exec.dynamic", r"\b(?:eval|exec|system|popen)\s*\(", "Dynamic code or command execution"),
        ("path.user_input", r"(?i)(?:send_file|readFile|open)\s*\([^)\n]*(?:request|params|query|input)", "Potential user-controlled file path"),
        ("web3.tx_origin", r"\btx\.origin\b", "Use of tx.origin for authorization"),
        ("web3.delegatecall", r"\.delegatecall\s*\(", "Low-level delegatecall requires review"),
        ("web3.selfdestruct", r"\bselfdestruct\s*\(", "Contract destruction primitive requires review"),
    ]
    facts=[]
    for rule, pat, evidence in rules:
        for m in re.finditer(pat, source):
            facts.append(dict(category=rule.split(".")[0], rule=rule, line=source.count("\n",0,m.start())+1, evidence=evidence, confidence=0.55))
    return facts

def dependencies(path: str, source: str) -> list[dict]:
    found=[]
    name=Path(path).name.lower()
    if name == "requirements.txt":
        for line in source.splitlines():
            m=re.match(r"\s*([A-Za-z0-9_.-]+)\s*(?:==|>=|~=|<=|!=)?\s*([A-Za-z0-9.*_-]*)", line)
            if m and m.group(1) and not line.lstrip().startswith("#"): found.append(dict(name=m.group(1),version=m.group(2),scope="runtime"))
    elif name == "package.json":
        try:
            data=json.loads(source)
            for scope,key in (("runtime","dependencies"),("dev","devDependencies"),("optional","optionalDependencies")):
                for dep,ver in data.get(key,{}).items(): found.append(dict(name=dep,version=str(ver),scope=scope))
        except (ValueError, AttributeError): pass
    elif name == "pyproject.toml":
        for m in re.finditer(r"""['"]?([A-Za-z0-9_.-]+)\s*(?:>=|==|~=)\s*([0-9][A-Za-z0-9.*+-]*)""",source):
            found.append(dict(name=m.group(1),version=m.group(2),scope="runtime"))
    elif name in {"go.mod","cargo.toml"}:
        for m in re.finditer(r"(?m)^\s*([\w./-]+)\s+v?([0-9][\w.+-]*)",source):
            found.append(dict(name=m.group(1),version=m.group(2),scope="runtime"))
    return found

def index_repository(root: str | Path, full: bool=False) -> dict[str, Any]:
    root=Path(root).resolve()
    if not root.is_dir(): raise ValueError(f"Not a directory: {root}")
    db=connect(root); seen=set(); changed=0; unchanged=0; errors=[]
    try:
        for file in walk(root):
            rel=file.relative_to(root).as_posix(); seen.add(rel)
            try:
                raw=file.read_bytes(); digest=hashlib.sha256(raw).hexdigest()
                old=db.execute("SELECT digest FROM files WHERE path=?",(rel,)).fetchone()
                if old and old["digest"]==digest and not full:
                    unchanged+=1; continue
                source=raw.decode("utf-8",errors="replace"); lang=EXTENSIONS[file.suffix.lower()]
                try:
                    extracted=python_extract(rel,source) if lang=="python" else generic_extract(source)
                except (SyntaxError, ValueError, RecursionError) as e:
                    errors.append({"path":rel,"error":str(e)})
                    extracted=generic_extract(source)
                symbols,calls,imports=extracted
                with db:
                    for table in ("symbols","calls","imports","dependencies","facts"):
                        db.execute(f"DELETE FROM {table} WHERE path=?",(rel,))
                    db.execute("INSERT OR REPLACE INTO files(path,digest,language,size,indexed_at) VALUES(?,?,?,?,CURRENT_TIMESTAMP)",(rel,digest,lang,len(raw)))
                    db.executemany("INSERT INTO symbols(path,name,qualified,kind,line,end_line,signature) VALUES(?,?,?,?,?,?,?)",[(rel,s["name"],s["qualified"],s["kind"],s["line"],s["end_line"],s["signature"]) for s in symbols])
                    db.executemany("INSERT INTO calls(path,caller,callee,line) VALUES(?,?,?,?)",[(rel,c["caller"],c["callee"],c["line"]) for c in calls])
                    db.executemany("INSERT INTO imports(path,module,line) VALUES(?,?,?)",[(rel,i["module"],i["line"]) for i in imports])
                    db.executemany("INSERT INTO dependencies(path,name,version,scope) VALUES(?,?,?,?)",[(rel,d["name"],d["version"],d["scope"]) for d in dependencies(rel,source)])
                    db.executemany("INSERT INTO facts(path,category,rule,line,evidence,confidence) VALUES(?,?,?,?,?,?)",[(rel,f["category"],f["rule"],f["line"],f["evidence"],f["confidence"]) for f in security_facts(rel,source,lang)])
                changed+=1
            except (OSError, sqlite3.Error) as e: errors.append({"path":rel,"error":str(e)})
        with db:
            stale=[r[0] for r in db.execute("SELECT path FROM files") if r[0] not in seen]
            for rel in stale:
                for table in ("symbols","calls","imports","dependencies","facts","files"): db.execute(f"DELETE FROM {table} WHERE path=?",(rel,))
        return {"root":str(root),"changed":changed,"unchanged":unchanged,"removed":len(stale),"errors":errors,"files":len(seen)}
    finally: db.close()

def query(root: str | Path, sql: str, args=()) -> list[dict]:
    db=connect(Path(root).resolve())
    try: return [dict(r) for r in db.execute(sql,args).fetchall()]
    finally: db.close()

def resolve_calls(root: str | Path) -> int:
    db=connect(Path(root).resolve()); count=0
    try:
        with db:
            for call in db.execute("SELECT id,callee FROM calls"):
                name=call["callee"].split(".")[-1]
                row=db.execute("SELECT qualified FROM symbols WHERE name=? ORDER BY path LIMIT 1",(name,)).fetchone()
                resolved=row["qualified"] if row else ""
                db.execute("UPDATE calls SET resolved=? WHERE id=?",(resolved,call["id"]))
                count += bool(resolved)
        return count
    finally: db.close()
