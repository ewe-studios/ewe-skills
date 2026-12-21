"""Inspect Python executable specifications with the standard library AST."""

from __future__ import annotations

import ast
from evidence import Call, EvidenceError, Function, Program, StepEvidence


def path(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = path(node.value)
        return f"{base}.{node.attr}" if base else ""
    return ""


def call_path(node: ast.Call) -> tuple[str, str]:
    receiver, _, name = path(node.func).rpartition(".")
    return receiver, name


def executable(statements: list[ast.stmt]) -> list[ast.stmt]:
    return [
        node for node in statements
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                 and isinstance(node.value.value, str))
    ]


def driver_body_has_evidence(body: list[ast.stmt]) -> bool:
    statements = executable(body)
    if not statements or any(isinstance(statement, ast.Raise) for statement in statements):
        return False
    return any(
        isinstance(part, ast.Attribute)
        for statement in statements for part in ast.walk(statement)
    )


def read_program(sources: list[str]) -> Program:
    program = Program()
    wrappers = []
    scenario_members = set()

    def collect(nodes, owner="", parent="", source=None):
        for node in nodes:
            if isinstance(node, ast.ClassDef):
                if ("driver" in node.name.lower() or "protocol" in node.name.lower()
                        or any(path(base).endswith("Protocol") for base in node.bases)):
                    program.driver_owners.add(node.name)
                program.bases[node.name] = {path(base) for base in node.bases}
                collect(node.body, node.name, parent, source)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                scenario = node.name.startswith("test_")
                if node.name == "scenarios":
                    for statement in executable(node.body):
                        if isinstance(statement, ast.Return) and isinstance(statement.value, (ast.List, ast.Tuple)):
                            for item in statement.value.elts:
                                name = path(item)
                                if name.startswith("self."):
                                    scenario_members.add((owner, name[5:]))
                types = {argument.arg: path(argument.annotation)
                         for argument in node.args.args if argument.annotation}
                function = Function(
                    node.name, owner, node, scenario, parent,
                    node.lineno + getattr(source, "line", 1) - 1,
                    getattr(source, "path", ""), driver_types=types,
                    implementation=driver_body_has_evidence(node.body),
                    asynchronous=isinstance(node, ast.AsyncFunctionDef),
                )
                if node.name == "__init__":
                    for statement in node.body:
                        if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
                            field = path(statement.targets[0])
                            value = path(statement.value)
                            if field.startswith("self.") and value in types:
                                program.fields[(owner, field[5:])] = types[value]
                program.functions.append(function)
                if scenario:
                    wrappers.append(function)
                collect(node.body, "", node.name, source)

    for source in sources:
        collect(ast.parse(source).body, source=source)

    for wrapper in wrappers:
        node = wrapper.body
        decorators = [decorator for decorator in node.decorator_list if isinstance(decorator, ast.Call)]
        registered = any(
            path(decorator.func).endswith(".parametrize")
            and len(decorator.args) >= 2
            and isinstance(decorator.args[0], ast.Constant)
            and decorator.args[0].value == "scenario"
            and isinstance(decorator.args[1], ast.Call)
            and path(decorator.args[1].func).endswith(".scenarios")
            for decorator in decorators
        )
        if not registered:
            continue
        statements = executable(node.body)
        if len(statements) != 1 or not isinstance(statements[0], ast.Expr):
            raise EvidenceError("unsupported parametrized scenario wrapper")
        outer = statements[0].value
        if not isinstance(outer, ast.Call) or path(outer.func) != "scenario":
            raise EvidenceError("parametrized wrapper does not call the scenario")
        if len(outer.args) != 1 or not isinstance(outer.args[0], ast.Call) or path(outer.args[0].func) != "make_driver":
            raise EvidenceError("parametrized wrapper does not create the driver")
        if not scenario_members:
            raise EvidenceError("parametrized wrapper has no resolved scenarios")
        wrapper.scenario = False
        for f in program.functions:
            if (f.owner, f.name) in scenario_members:
                f.scenario = True
    return program


def scenario_calls(program: Program, scenario: Function) -> list[Call]:
    node = scenario.body
    if scenario.owner in program.driver_owners:
        raise EvidenceError("scenario is inside a protocol driver", scenario.source, scenario.line)
    bindings = {"self": scenario.owner} if scenario.owner else {}
    for argument in node.args.args:
        owner = path(argument.annotation) if argument.annotation else ""
        if owner and program.is_dsl(owner):
            bindings[argument.arg] = owner
        elif argument.arg == "dsl":
            owners = {f.owner for f in program.functions if f.owner and program.is_dsl(f.owner)}
            if len(owners) == 1:
                bindings[argument.arg] = owners.pop()
    calls = []
    for stmt in executable(node.body):
        line = scenario.line + stmt.lineno - node.lineno
        value = stmt.value if isinstance(stmt, ast.Expr) else None
        awaited = isinstance(value, ast.Await)
        if awaited:
            value = value.value
        if not isinstance(value, ast.Call):
            raise EvidenceError("scenario contains a raw operation", scenario.source, line)
        receiver, name = call_path(value)
        if not name or (receiver and receiver not in bindings):
            raise EvidenceError(f"scenario calls the driver or an unresolved receiver: {path(value.func)}", scenario.source, line)
        for arg in [*value.args, *(item.value for item in value.keywords)]:
            if any(isinstance(child, ast.Call) for child in ast.walk(arg)):
                raise EvidenceError(f"raw operation in arguments to {name}", scenario.source, line)
        owner = bindings.get(receiver, "")
        try:
            definition = program.definition(name, owner, scenario)
            if definition.asynchronous != awaited:
                raise EvidenceError(f"incorrect asynchronous step call: {name}")
        except EvidenceError as error:
            raise EvidenceError(str(error), scenario.source, line) from error
        calls.append(Call(name, owner, scenario.source, line))
    return calls


def inspect_step(program: Program, scenario: Function, call: Call, seen=frozenset()) -> StepEvidence:
    definition = program.definition(call.name, call.receiver, scenario)
    key = (definition.owner, definition.name)
    if key in seen:
        raise EvidenceError(f"cyclic step definition: {call.name}")
    statements = executable(definition.body.body)
    if not statements:
        raise EvidenceError(f"empty step definition: {call.name}")
    result = StepEvidence()
    for statement in statements:
        if isinstance(statement, (ast.Pass, ast.Return)) and getattr(statement, "value", None) is None:
            raise EvidenceError(f"empty or premature step: {call.name}")
        # Do not count assertions in nested definitions, lambdas or dead branches.
        awaited_calls = {node.value for node in ast.walk(statement) if isinstance(node, ast.Await)}
        for child in ast.walk(statement):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                raise EvidenceError(f"unresolved nested executable evidence: {call.name}")
            if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Match, ast.IfExp, ast.Lambda)):
                raise EvidenceError(f"unresolved control flow in step: {call.name}")
            if isinstance(child, ast.Assert):
                if isinstance(child.test, ast.Constant):
                    raise EvidenceError(f"constant assertion in step: {call.name}")
                result.assertion = True
                result.observed |= any(isinstance(part, (ast.Attribute, ast.Call, ast.Subscript)) for part in ast.walk(child.test))
            if not isinstance(child, ast.Call):
                continue
            receiver, name = call_path(child)
            if program.driver_reference(receiver) or receiver in definition.driver_types and definition.driver_types[receiver] in program.driver_owners:
                program.driver_operation(name, receiver, definition, child in awaited_calls)
                result.operation = True
            elif (not receiver or receiver == "self") and any(
                f.name == name and f.owner == (definition.owner if receiver else "")
                for f in program.functions
            ):
                result.include(inspect_step(program, scenario, Call(name, definition.owner if receiver else ""), seen | {key}))
            elif not receiver and (name[:1].isupper() or name in {"isinstance", "len", "all", "any", "bool", "str", "int"}):
                # Typed value construction and ordinary assertion predicates.
                continue
            else:
                raise EvidenceError(f"unresolved operation in step: {path(child.func) or name}")
    return result
