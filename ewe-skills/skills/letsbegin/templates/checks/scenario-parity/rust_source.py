"""Inspect the Rust specification subset without invoking a compiler.

Read balanced groups and function declarations. Strings and comments do not
contribute executable evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from evidence import Call, EvidenceError, Function, Program, StepEvidence


@dataclass
class Group:
    opener: str
    items: list
    line: int = 1


TOKEN = re.compile(
    r'(?P<space>\s+)|(?P<line>//[^\n]*)|(?P<block>/\*)|'
    r'(?P<raw>(?:br|r)(?P<hashes>\#*)")|'
    r'(?P<string>(?:b|c)?"(?:\\.|[^"\\])*")|'
    r"(?P<char>(?:b)?'(?:\\.|[^'\\\n])')|"
    r'(?P<word>[A-Za-z_][A-Za-z_0-9]*)|(?P<punct>::|->|=>|&&|\|\||==|!=|<=|>=|.)',
    re.DOTALL,
)


class Token(str):
    def __new__(cls, text, line):
        value = super().__new__(cls, text)
        value.line = line
        return value


def lex(source: str) -> list:
    stack = [Group("", [])]
    position = 0
    line = getattr(source, "line", 1)
    while position < len(source):
        match = TOKEN.match(source, position)
        if not match:
            raise EvidenceError("unsupported Rust token")
        token_line = line
        line += source[position:match.end()].count("\n")
        position = match.end()
        if match.lastgroup in {"space", "line"}:
            continue
        if match.group("block"):
            depth = 1
            while depth and position < len(source):
                if source.startswith("/*", position):
                    depth += 1
                    position += 2
                elif source.startswith("*/", position):
                    depth -= 1
                    position += 2
                else:
                    line += source[position] == "\n"
                    position += 1
            if depth:
                raise EvidenceError("unterminated Rust comment")
            continue
        if match.group("raw"):
            terminator = '"' + match.group("hashes")
            end = source.find(terminator, position)
            if end < 0:
                raise EvidenceError("unterminated Rust raw string")
            line += source[position:end].count("\n")
            position = end + len(terminator)
            value = "<literal>"
        elif match.group("string") or match.group("char"):
            value = "<literal>"
        else:
            value = match.group()
        if value in ("(", "[", "{"):
            stack.append(Group(value, [], token_line))
        elif value in (")", "]", "}"):
            if len(stack) < 2 or stack[-1].opener != {")": "(", "]": "[", "}": "{"}[value]:
                raise EvidenceError("unbalanced Rust delimiters")
            group = stack.pop()
            stack[-1].items.append(group)
        else:
            stack[-1].items.append(Token(value, token_line))
    if len(stack) != 1:
        raise EvidenceError("unbalanced Rust delimiters")
    return stack[0].items


def is_group(value, opener: str) -> bool:
    return isinstance(value, Group) and value.opener == opener


def words(items: list) -> str:
    return " ".join(value if isinstance(value, str) else value.opener for value in items)


def end_of_decl(items: list, start: int) -> int:
    for i in range(start, len(items)):
        if is_group(items[i], "{") or items[i] == ";":
            return i
    raise EvidenceError("unterminated Rust declaration")


def generic_end(items: list, index: int) -> int:
    if index >= len(items) or items[index] != "<":
        return index
    depth = 0
    for i in range(index, len(items)):
        if items[i] == "<":
            depth += 1
        elif items[i] == ">":
            depth -= 1
            if not depth:
                return i + 1
    raise EvidenceError("unsupported Rust generic declaration")


def scope_owner(header: list) -> str:
    begin = generic_end(header, 0)
    remaining = header[begin:]
    for token in ("where",):
        if token in remaining:
            remaining = remaining[:remaining.index(token)]
    if "for" in remaining:
        remaining = remaining[remaining.index("for") + 1:]
    if not remaining or not isinstance(remaining[0], str):
        raise EvidenceError("missing Rust implementation owner")
    return remaining[0]


def type_pairs(items: list) -> dict[str, str]:
    result = {}
    for index, value in enumerate(items):
        if value != ":" or not index or not isinstance(items[index - 1], str):
            continue
        for token in items[index + 1:]:
            if token in (",", ">", "=", ":"):
                break
            if isinstance(token, str) and re.fullmatch(r"[A-Z][A-Za-z_0-9]*", token):
                result[items[index - 1]] = token
                break
    return result


@dataclass
class RustBody:
    parameters: list
    items: list | None


def driver_body_has_evidence(body: list) -> bool:
    # A declared driver method needs executable work. Reject empty, placeholder,
    # and constant-only implementations.
    if any(name in {"todo", "unimplemented", "panic"} for _, name, macro, _, _ in walk_calls(body) if macro):
        return False
    return any(token == "self" or token == "." for token in body if isinstance(token, str)) or any(
        receiver and not macro for receiver, _, macro, _, _ in walk_calls(body)
    )


def read_program(sources: list[str]) -> Program:
    program = Program()

    def collect(items: list, owner="", parent="", registration="", source_path=""):
        i = 0
        scenario_attribute = False
        spec_registration = ""
        asynchronous = False
        while i < len(items):
            if items[i] == "#" and i + 1 < len(items) and is_group(items[i + 1], "["):
                attr = items[i + 1].items
                scenario_attribute |= bool(attr and attr[0] == "scenario")
                if len(attr) > 1 and attr[0] == "specification" and is_group(attr[1], "("):
                    arguments = attr[1].items
                    if "tests" in arguments:
                        position = arguments.index("tests")
                        if arguments[position + 1:position + 2] == ["="] and position + 2 < len(arguments):
                            spec_registration = arguments[position + 2]
                i += 2
                continue
            if items[i] in ("pub", "async", "unsafe", "const", "default"):
                asynchronous |= items[i] == "async"
                i += 1
                continue
            if items[i] == "fn":
                name = items[i + 1]
                parameters_index = generic_end(items, i + 2)
                if not isinstance(name, str) or not is_group(items[parameters_index], "("):
                    raise EvidenceError("invalid Rust function declaration")
                end = end_of_decl(items, parameters_index + 1)
                body = items[end].items if is_group(items[end], "{") else None
                types = type_pairs(items[parameters_index].items)
                bounds = type_pairs(items[i + 2:parameters_index])
                types = {variable: bounds.get(kind, kind) for variable, kind in types.items()}
                function = Function(
                    name, owner, RustBody(items[parameters_index].items, body),
                    scenario_attribute, parent, name.line, source_path, registration, types,
                    implementation=body is not None and driver_body_has_evidence(body),
                    asynchronous=asynchronous,
                )
                program.functions.append(function)
                if body is not None:
                    collect(body, "", name, source_path=source_path)
                i = end + 1
                scenario_attribute = False
                asynchronous = False
                continue
            if items[i] in ("impl", "trait", "struct", "enum", "mod"):
                kind = items[i]
                end = end_of_decl(items, i + 1)
                if is_group(items[end], "{"):
                    header = items[i + 1:end]
                    child_owner = scope_owner(header) if kind == "impl" else header[0]
                    if kind in ("trait", "impl") and ("driver" in child_owner.lower() or "protocol" in child_owner.lower()):
                        program.driver_owners.add(child_owner)
                    if kind == "struct":
                        fields = items[end].items
                        for field_name, field_type in type_pairs(fields).items():
                            program.fields[(child_owner, field_name)] = field_type
                    if kind == "impl":
                        for name, bound in type_pairs(header).items():
                            program.bounds[(child_owner, name)] = bound
                        if "for" in header:
                            trait = scope_owner(header[:header.index("for")])
                            program.bases.setdefault(child_owner, set()).add(trait)
                            if trait == "Fixture":
                                body = items[end].items
                                for index in range(len(body) - 3):
                                    if body[index:index + 3] == ["type", "ProtocolDriver", "="] and isinstance(body[index + 3], str):
                                        program.fixture_drivers[child_owner] = body[index + 3]
                    if kind == "trait" and ":" in header:
                        program.bases.setdefault(child_owner, set()).update(
                            item for item in header[header.index(":") + 1:] if isinstance(item, str) and item[:1].isupper()
                        )
                    if kind in ("impl", "trait", "mod"):
                        collect(items[end].items, child_owner if kind != "mod" else "", parent,
                                spec_registration if kind == "impl" else "", source_path)
                i = end + 1
                scenario_attribute = False
                spec_registration = ""
                continue
            scenario_attribute = False
            asynchronous = False
            i += 1

    for source in sources:
        items = lex(source)
        collect(items, source_path=getattr(source, "path", ""))
        module = getattr(source, "module", "")
        if module:
            for i in range(len(items) - 2):
                if not (isinstance(items[i], str) and items[i + 1] == "!"
                        and is_group(items[i + 2], "(")):
                    continue
                registration = items[i]
                arguments = items[i + 2].items
                if not arguments:
                    continue
                program.host_registrations.setdefault(module, set()).add(registration)
                candidates = [argument for argument in arguments if isinstance(argument, str)
                              and argument[:1].isupper()]
                if candidates:
                    program.host_drivers[(module, registration)] = candidates[0]
    return program


def declarations_removed(items: list) -> list:
    output = []
    i = 0
    while i < len(items):
        if items[i] in ("struct", "impl", "enum", "fn", "trait"):
            end = end_of_decl(items, i + 1)
            i = end + 1
        else:
            output.append(items[i])
            i += 1
    return output


def statements(items: list) -> list[list]:
    result = []
    statement = []
    for token in declarations_removed(items):
        if token == ";":
            if statement:
                result.append(statement)
            statement = []
        else:
            statement.append(token)
    if statement:
        result.append(statement)
    return result


def plain_call(items: list) -> tuple[list, Group, bool] | None:
    # Only one named call, optionally awaited. Reject control flow and raw work.
    awaited = items[-2:] == [".", "await"]
    if awaited:
        items = items[:-2]
    if not items or not is_group(items[-1], "("):
        return None
    prefix = items[:-1]
    if not prefix or any(not isinstance(t, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*|\.|::", t) for t in prefix):
        return None
    return prefix, items[-1], awaited


def scenario_calls(program: Program, scenario: Function) -> list[Call]:
    if scenario.owner in program.driver_owners:
        raise EvidenceError("scenario is inside a protocol driver", scenario.source, scenario.line)
    if scenario.body.items is None:
        raise EvidenceError("scenario has no body")
    bindings = {"self": scenario.owner}
    params = scenario.body.parameters
    for index, value in enumerate(params):
        if value != ":" or not index or not isinstance(params[index - 1], str):
            continue
        for token in params[index + 1:]:
            if token == ",":
                break
            if isinstance(token, str) and program.is_dsl(token):
                bindings[params[index - 1]] = token
                break
    if "dsl" in params and "dsl" not in bindings:
        owners = {f.owner for f in program.functions if f.owner and program.is_dsl(f.owner)}
        if len(owners) == 1:
            bindings["dsl"] = owners.pop()
    calls = []
    for statement in statements(scenario.body.items):
        line = getattr(statement[0], "line", scenario.line)
        call = plain_call(statement)
        if not call:
            raise EvidenceError("scenario contains a raw operation or unsupported statement", scenario.source, line)
        parts, args, awaited = call
        name = parts[-1]
        if len(parts) == 3 and parts[1] == "." and parts[0] in bindings:
            owner = bindings[parts[0]]
        elif len(parts) == 5 and parts[0] == "self" and parts[1] == parts[3] == ".":
            owner = program.fields.get((scenario.owner, parts[2]))
            if not owner or not program.is_dsl(owner):
                raise EvidenceError(f"unresolved DSL field: {parts[2]}", scenario.source, line)
        elif len(parts) == 1 or (len(parts) == 3 and parts[1] == "::"):
            owner = ""
        else:
            raise EvidenceError(f"scenario calls the driver or an unresolved receiver: {words(parts)}", scenario.source, line)
        if any(is_group(item, "(") or is_group(item, "{") for item in args.items):
            raise EvidenceError(f"raw operation in arguments to {name}", scenario.source, line)
        try:
            definition = program.definition(name, owner, scenario)
            if definition.asynchronous != awaited:
                raise EvidenceError(f"incorrect asynchronous step call: {name}")
        except EvidenceError as error:
            raise EvidenceError(str(error), scenario.source, line) from error
        calls.append(Call(name, owner, scenario.source, line))
    return calls


def walk_calls(items: list):
    for index, value in enumerate(items):
        if not isinstance(value, Group):
            continue
        if value.opener == "(" and index:
            end = index - 1
            macro = items[end] == "!"
            if macro:
                end -= 1
            if end >= 0 and isinstance(items[end], str):
                name = items[end]
                if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
                    begin = end
                    while begin >= 2 and items[begin - 1] in (".", "::") and isinstance(items[begin - 2], str):
                        begin -= 2
                    receiver = "".join(items[begin:end]).rstrip(".:")
                    yield receiver, name, macro, value.items, items[index + 1:index + 3] == [".", "await"]
        yield from walk_calls(value.items)


def inspect_step(program: Program, scenario: Function, call: Call, seen=frozenset(), context=None) -> StepEvidence:
    definition = program.definition(call.name, call.receiver, scenario, context)
    key = (definition.owner, definition.name)
    if key in seen:
        raise EvidenceError(f"cyclic step definition: {call.name}")
    items = definition.body.items
    if not items:
        raise EvidenceError(f"empty step definition: {call.name}")
    result = StepEvidence()
    for statement in statements(items):
        if statement[:2] == ["let", "_"] or statement[0] in ("return", "if", "loop", "while", "for", "match", "break", "continue"):
            raise EvidenceError(f"unresolved control flow in step: {call.name}")
        for receiver, name, macro, arguments, awaited in walk_calls(statement):
            if macro and name in {"assert", "assert_eq", "assert_ne", "debug_assert", "debug_assert_eq", "debug_assert_ne"}:
                if name.startswith("debug_"):
                    raise EvidenceError("debug-only assertion")
                if not arguments or arguments[0] in ("true", "false", "<literal>"):
                    raise EvidenceError("constant assertion")
                result.assertion = True
                result.observed |= any(token in ("self", ".") for token in arguments if isinstance(token, str)) or any(program.driver_reference(r) for r, _, _, _, _ in walk_calls(arguments))
            elif program.driver_reference(receiver) or receiver in definition.driver_types and definition.driver_types[receiver] in program.driver_owners:
                program.driver_operation(name, receiver, definition, awaited)
                result.operation = True
            elif not macro and receiver in ("", "self") and any(
                f.name == name and f.owner == (definition.owner if receiver else "")
                for f in program.functions
            ):
                result.include(inspect_step(program, scenario, Call(name, definition.owner if receiver else ""), seen | {key}, definition))
            elif not macro and name in {"expect", "expect_err", "unwrap", "unwrap_err"}:
                result.assertion = True
            elif not macro and (name[:1].isupper() or name in {"as_ref", "clone", "is_some", "is_none", "is_ok", "is_err", "len", "new", "from", "as_str"}):
                continue
            else:
                raise EvidenceError(f"unresolved operation in step: {receiver}.{name}")
    return result
