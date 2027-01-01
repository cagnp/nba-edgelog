import os, ast, re

print("Files in cwd:", sorted(os.listdir(".")))
for fn in sorted(os.listdir(".")):
    sz = os.path.getsize(fn)
    print(f"  {fn}: {sz} bytes")

target = "app_3.py" if os.path.exists("app_3.py") else "app.py"
with open(target, "r", encoding="utf-8") as f:
    src = f.read()

lines = src.splitlines()
print(f"\nInspecting {target}: {len(lines)} lines, {len(src)} chars")
ast.parse(src, filename=target)
print("AST parse: OK")

# Check widget keys, button duplicates, deprecated APIs, suspicious patterns
tree = ast.parse(src, filename=target)

print("\n=== st.button / st.download_button / st.checkbox / st.selectbox / st.slider / st.number_input / st.text_input / st.multiselect / st.radio calls ===")
widgets = []
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "st":
        if node.func.attr in ("button", "download_button", "checkbox", "selectbox", "slider", "number_input", "text_input", "multiselect", "radio", "date_input", "file_uploader", "text_area"):
            lbl = ast.get_source_segment(src, node.args[0]) if node.args else ""
            has_key = any(kw.arg == "key" for kw in node.keywords)
            key_val = None
            for kw in node.keywords:
                if kw.arg == "key":
                    key_val = ast.get_source_segment(src, kw.value)
            widgets.append((node.lineno, node.func.attr, lbl, key_val))

for ln, attr, lbl, kv in sorted(widgets):
    print(f"L{ln:4d} {attr:16s} key={kv!s:38s} lbl={lbl}")

