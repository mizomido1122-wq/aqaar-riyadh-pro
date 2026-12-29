from pathlib import Path
import ast

ROOT = Path("/app/aqaar")
needles = ("ticket", "close", "delete", "claim")
budget = 28000
print("=== AQAR TICKET SOURCE DIAGNOSTIC START ===", flush=True)
for path in sorted(ROOT.rglob("*.py")):
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except Exception as exc:
        print("SKIP", path, repr(exc), flush=True)
        continue
    functions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            name = node.name.lower()
            if any(term in name for term in needles):
                functions.append(node)
    related = "ticket" in path.name.lower() or "ticket" in source.lower()
    if not related and not functions:
        continue
    print("\\n### FILE", path, "bytes", len(source), flush=True)
    for node in sorted(functions, key=lambda n: (n.lineno, n.name)):
        start = max(1, node.lineno - 5)
        end = min(len(source.splitlines()), getattr(node, "end_lineno", node.lineno) + 3)
        lines = source.splitlines()
        snippet = "\\n".join(f"{i}: {lines[i-1]}" for i in range(start, end+1))
        print(f"--- {node.name} lines {start}-{end} ---\\n{snippet}", flush=True)
        budget -= len(snippet)
        if budget <= 0:
            print("=== DIAGNOSTIC OUTPUT CAPPED ===", flush=True)
            raise SystemExit(0)
print("=== AQAR TICKET SOURCE DIAGNOSTIC END ===", flush=True)
