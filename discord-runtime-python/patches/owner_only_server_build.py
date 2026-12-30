import ast
from pathlib import Path

path = Path("/app/aqaar/cogs/setup.py")
source = path.read_text(encoding="utf-8")
tree = ast.parse(source)
lines = source.splitlines(keepends=True)

targets = []
for class_node in (node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)):
    for node in class_node.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        args = {arg.arg for arg in node.args.args}
        if "interaction" not in args:
            continue
        segment = ast.get_source_segment(source, node) or ""
        if class_node.name == "SetupConfirmView" and (
            node.name in {"confirm", "confirm_build", "execute"}
            or "build_template" in segment
        ):
            targets.append(node)
            continue
        if "build_template" in segment or "SetupConfirmView" in segment or "SetupTemplate" in segment:
            targets.append(node)
            continue

        is_app_command = any(
            isinstance(decorator, ast.Call)
            and ast.unparse(decorator.func).endswith("app_commands.command")
            for decorator in node.decorator_list
        )
        if is_app_command:
            command_names = []
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call) and ast.unparse(decorator.func).endswith("app_commands.command"):
                    for keyword in decorator.keywords:
                        if keyword.arg == "name" and isinstance(keyword.value, ast.Constant):
                            command_names.append(str(keyword.value.value).casefold())
            effective_names = command_names or [node.name.casefold()]
            if any(
                token in name
                for name in effective_names
                for token in ("setup", "server_build", "create_server", "rex", "template", "build")
            ):
                targets.append(node)

# A button callback is the final security boundary: a non-owner must not be
# able to click a previously posted build-confirmation message.
insertions = []
marker = "# AQAR_OWNER_ONLY_SERVER_BUILD_GUARD"
for node in targets:
    segment = ast.get_source_segment(source, node) or ""
    if marker in segment:
        continue
    body = list(node.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, (ast.Str, ast.Constant)):
        body = body[1:]
    if not body:
        continue
    first = body[0]
    indent = " " * first.col_offset
    guard = [
        f"{indent}{marker}\n",
        f"{indent}if interaction.guild is None or interaction.user.id != interaction.guild.owner_id:\n",
        f"{indent}    await interaction.response.send_message(\n",
        f'{indent}        "هذا الأمر محجوز لمالك السيرفر الأصلي فقط. الإدارة والمشرفون لا يستطيعون إنشاء السيرفر.",\n',
        f"{indent}        ephemeral=True,\n",
        f"{indent}    )\n",
        f"{indent}    return\n",
    ]
    insertions.append((first.lineno - 1, guard))

for index, block in sorted(insertions, key=lambda item: item[0], reverse=True):
    lines[index:index] = block

updated = "".join(lines)
if not insertions:
    raise RuntimeError("No /setup or SetupConfirmView build callbacks were found for owner-only protection")
path.write_text(updated, encoding="utf-8")
print(f"Applied owner-only protection to {len(insertions)} server-build callbacks.")
