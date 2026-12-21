"""Inspect the Rust specification subset without invoking a compiler.

Read balanced groups and function declarations. Strings and comments do not
contribute executable evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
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
    def __new__(cls, text, line, literal=None):
        value = super().__new__(cls, text)
        value.line = line
        value.literal = literal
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
        token_start = position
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
            stack[-1].items.append(Token(value, token_line, source[token_start:position] if value == "<literal>" else None))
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


def type_pairs(items: list, primitive=False) -> dict[str, str]:
    result = {}
    for index, value in enumerate(items):
        if value != ":" or not index or not isinstance(items[index - 1], str):
            continue
        for token in items[index + 1:]:
            if token in (",", ">", "=", ":"):
                break
            if isinstance(token, str) and (re.fullmatch(r"[A-Z][A-Za-z_0-9]*", token)
                    or primitive and re.fullmatch(r"bool|str|[ui](8|16|32|64|128|size)|f(32|64)", token)):
                result[items[index - 1]] = token
                break
    return result


@dataclass
class RustBody:
    parameters: list
    items: list | None
    attributes: list[list] = field(default_factory=list)
    options: list = field(default_factory=list)
    signature_error: str = ""


RUNTIME_TESTS = {
    "tokio::test", "valtron::test", "async_std::test", "actix_rt::test",
    "actix_web::test", "monoio::test", "glommio::test", "smol_potat::test",
}


def attribute_path(items):
    return "".join(token for token in items if isinstance(token, str))


def receiver_only(parameters):
    tokens = list(parameters)
    if tokens[-1:] == [","]:
        tokens.pop()
    if tokens[:1] != ["&"]:
        return False
    tokens.pop(0)
    if tokens[:1] == ["'"] and len(tokens) > 1:
        tokens = tokens[2:]
    return tokens in (["self"], ["mut", "self"])


def generic_parameters(items):
    parameters = []
    current = []
    depth = 0
    for token in [*items, ","]:
        if token == "," and not depth:
            if current:
                parameters.append(current)
            current = []
            continue
        if token == "<":
            depth += 1
        elif token == ">":
            depth -= 1
        current.append(token)
    return parameters


def specification_error(parameters, options, asynchronous, attributes, modifiers, generic, registration):
    if not registration:
        return "scenario must be in a specification impl"
    if not receiver_only(parameters):
        return "scenario must take &self or &mut self as its only argument"
    if generic or any(item in modifiers for item in ("unsafe", "const", "extern", "default")):
        return "scenario cannot have generic, unsafe, const or ABI modifiers"
    runtime_count = sum(attribute_path(attr) in RUNTIME_TESTS for attr in attributes)
    if asynchronous and runtime_count != 1:
        return "async scenario needs exactly one runtime test attribute"
    if not asynchronous and runtime_count:
        return "runtime test attribute is only supported on an async scenario"
    if "fixture" in options and "async_fixture" in options:
        return "fixture and async_fixture are mutually exclusive"
    if "async_fixture" in options and not asynchronous:
        return "async_fixture requires every scenario to be async"
    return ""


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

    def collect(items: list, owner="", parent="", registration="", source_path="", options=()):
        i = 0
        scenario_attribute = False
        spec_registration = ""
        asynchronous = False
        attributes = []
        modifiers = []
        spec_options = []
        while i < len(items):
            if items[i] == "#" and i + 1 < len(items) and is_group(items[i + 1], "["):
                attr = items[i + 1].items
                attributes.append(attr)
                scenario_attribute |= bool(attr and attr[0] == "scenario")
                if len(attr) > 1 and attr[0] == "specification" and is_group(attr[1], "("):
                    arguments = attr[1].items
                    spec_options = arguments
                    if "tests" in arguments:
                        position = arguments.index("tests")
                        if arguments[position + 1:position + 2] == ["="] and position + 2 < len(arguments):
                            spec_registration = arguments[position + 2]
                i += 2
                continue
            if items[i] in ("pub", "async", "unsafe", "const", "default", "extern"):
                modifiers.append(items[i])
                asynchronous |= items[i] == "async"
                i += 1
                if modifiers[-1] == "pub" and i < len(items) and is_group(items[i], "("):
                    i += 1
                if modifiers[-1] == "extern" and i < len(items) and items[i] == "<literal>":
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
                signature_error = ""
                if scenario_attribute:
                    signature_error = specification_error(
                        items[parameters_index].items, options, asynchronous, attributes,
                        modifiers, parameters_index != i + 2 or "where" in items[parameters_index + 1:end],
                        registration,
                    )
                    if name == "run":
                        signature_error = "scenario cannot be named run"
                function = Function(
                    name, owner, RustBody(items[parameters_index].items, body, attributes, list(options), signature_error),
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
                attributes = []
                modifiers = []
                continue
            if items[i] in ("impl", "trait", "struct", "enum", "mod"):
                kind = items[i]
                end = end_of_decl(items, i + 1)
                if is_group(items[end], "{"):
                    header = items[i + 1:end]
                    child_owner = scope_owner(header) if kind == "impl" else header[0]
                    if parent and kind in ("struct", "impl", "enum"):
                        child_owner = parent + "::" + child_owner
                    base_name = child_owner.rsplit("::", 1)[-1].lower()
                    if kind in ("trait", "impl") and ("driver" in base_name or "protocol" in base_name):
                        program.driver_owners.add(child_owner)
                    if kind == "struct":
                        fields = items[end].items
                        for field_name, field_type in type_pairs(fields, primitive=True).items():
                            program.fields[(child_owner, field_name)] = field_type
                    if kind == "impl":
                        for name, bound in type_pairs(header).items():
                            program.bounds[(child_owner, name)] = bound
                        if "for" in header:
                            trait = scope_owner(header[:header.index("for")])
                            program.bases.setdefault(child_owner, set()).add(trait)
                            if trait in ("Fixture", "AsyncFixture"):
                                body = items[end].items
                                for index in range(len(body) - 3):
                                    if body[index:index + 3] == ["type", "ProtocolDriver", "="] and isinstance(body[index + 3], str):
                                        program.fixture_drivers[child_owner] = body[index + 3]
                    if kind == "trait" and ":" in header:
                        program.bases.setdefault(child_owner, set()).update(
                            item for item in header[header.index(":") + 1:] if isinstance(item, str) and item[:1].isupper()
                        )
                    if kind in ("impl", "trait", "mod"):
                        if spec_registration and kind == "impl":
                            if "for" in header:
                                raise EvidenceError("specification applies to an inherent impl", source_path, getattr(header[0], "line", None))
                            if "fixture" not in spec_options and "async_fixture" not in spec_options:
                                generic_tokens = header[1:generic_end(header, 0) - 1] if header[:1] == ["<"] else []
                                parameters = generic_parameters(generic_tokens)
                                if any(parameter[0] in ("'", "const") for parameter in parameters):
                                    raise EvidenceError("plain specification cannot have lifetime or const parameters", source_path, getattr(header[0], "line", None))
                                if len(parameters) > 1:
                                    raise EvidenceError("plain specification accepts at most one type parameter", source_path, getattr(header[0], "line", None))
                        collect(items[end].items, child_owner if kind != "mod" else "", parent,
                                spec_registration if kind == "impl" else "", source_path, spec_options)
                i = end + 1
                scenario_attribute = False
                spec_registration = ""
                spec_options = []
                asynchronous = False
                attributes = []
                modifiers = []
                continue
            scenario_attribute = False
            asynchronous = False
            attributes = []
            modifiers = []
            i += 1

    for source in sources:
        items = lex(source)
        collect(items, source_path=getattr(source, "path", ""))
        module = getattr(source, "module", "")
        for i in range(len(items) - 2):
            if not (isinstance(items[i], str) and items[i + 1] == "!"
                    and is_group(items[i + 2], "(")):
                continue
            registration = items[i]
            arguments = items[i + 2].items
            if len(arguments) < 3 or arguments[1] != "," or not isinstance(arguments[0], str):
                continue
            generated = arguments[0]
            host = module + "::" + generated if module else generated
            program.host_registrations.setdefault(host, set()).add(registration)
            candidates = [argument for argument in arguments[2:] if isinstance(argument, str)
                          and argument[:1].isupper()]
            if candidates:
                program.host_drivers[(host, registration)] = candidates[0]
    return program


def declarations_removed(items: list) -> list:
    output = []
    i = 0
    while i < len(items):
        start = i + 1 if items[i] == "async" and items[i + 1:i + 2] == ["fn"] else i
        if items[start] in ("struct", "impl", "enum", "fn", "trait"):
            end = end_of_decl(items, start + 1)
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


def resolved_field(program, owner, name):
    kind = program.fields.get((owner, name))
    return program.bounds.get((owner, kind), kind)


def cached_alias_lookup(program, owner, receiver, name):
    if not receiver.startswith("self.") or name not in {"alias", "identity", "email", "secret", "wrong_secret"}:
        return False
    for field in receiver[5:].split("."):
        owner = resolved_field(program, owner, field)
        if not owner:
            return False
    return owner == "CachedAlias"


def borrowed_field(program, scenario, tokens):
    if len(tokens) != 5 or tokens[:4] != ["&", "mut", "self", "."]:
        return None
    if "mut" not in scenario.body.parameters:
        raise EvidenceError("local DSL requires a mutable scenario receiver")
    kind = resolved_field(program, scenario.owner, tokens[4])
    if kind and (program.is_dsl(kind) or program.ancestry(kind).intersection(program.driver_owners)):
        return kind
    return None


def same_borrow_type(program, expected, actual):
    return expected == actual or expected in program.ancestry(actual)


def initializer_fields(items):
    fields = []
    current = []
    for token in [*items, ","]:
        if token == ",":
            if current:
                if len(current) == 1 and isinstance(current[0], str):
                    fields.append((current[0], current))
                elif len(current) > 2 and current[1] == ":" and isinstance(current[0], str):
                    fields.append((current[0], current[2:]))
                else:
                    raise EvidenceError("unsupported local DSL initializer")
            current = []
        else:
            current.append(token)
    return fields


def inert_value(tokens):
    return (tokens in (["None"], ["true"], ["false"], ["<literal>"])
            or bool(tokens) and all(isinstance(token, str) and token.isdecimal() for token in tokens)
            or len(tokens) == 1 and is_group(tokens[0], "(") and not tokens[0].items)


def validate_initializer(program, scenario, owner, fields, constructor_parameter=None, borrowed_kind=None):
    borrowed = False
    names = set()
    for name, value in fields:
        if name in names or (owner, name) not in program.fields:
            raise EvidenceError("unknown or duplicate local DSL field: " + name)
        names.add(name)
        expected = resolved_field(program, owner, name)
        actual = borrowed_kind if constructor_parameter and value == [constructor_parameter] else (
            borrowed_field(program, scenario, value) if constructor_parameter is None else None
        )
        if actual and same_borrow_type(program, expected, actual):
            if borrowed:
                raise EvidenceError("local DSL initialization must borrow only one existing field")
            borrowed = True
        elif not inert_value(value):
            raise EvidenceError("local DSL initializer contains an operation or an unrelated value")
    if not borrowed:
        raise EvidenceError("local DSL initializer must borrow an existing shared DSL or protocol driver")
    declared = {name for (kind, name) in program.fields if kind == owner}
    if declared != names:
        raise EvidenceError("local DSL initializer must initialize every declared field")


def local_binding(program, scenario, statement):
    if len(statement) < 5 or statement[0] != "let":
        return None
    index = 2 if statement[1] == "mut" else 1
    variable = statement[index]
    if not isinstance(variable, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", variable):
        raise EvidenceError("unsupported local DSL binding")
    if statement[index + 1] != "=":
        raise EvidenceError("unsupported local DSL binding")
    value = statement[index + 2:]
    if not value or not isinstance(value[0], str):
        raise EvidenceError("unsupported local DSL initializer")
    owner = value[0]
    local = scenario.name + "::" + owner
    if program.is_dsl(local):
        owner = local
    if not program.is_dsl(owner):
        raise EvidenceError("local binding must construct a declared DSL")
    if len(value) == 2 and is_group(value[1], "{"):
        validate_initializer(program, scenario, owner, initializer_fields(value[1].items))
    elif len(value) == 4 and value[1:3] == ["::", "new"] and is_group(value[3], "("):
        arguments = value[3].items
        if arguments[-1:] == [","]:
            arguments = arguments[:-1]
        borrowed = borrowed_field(program, scenario, arguments)
        if not borrowed:
            raise EvidenceError("local DSL constructor must borrow an existing shared DSL or protocol driver")
        constructor = program.definition("new", owner, scenario)
        parameters = constructor.body.parameters
        names = type_pairs(parameters)
        if len(names) != 1 or len(generic_parameters(parameters)) != 1 or constructor.asynchronous:
            raise EvidenceError("local DSL constructor must take one borrowed value")
        parameter, expected = next(iter(names.items()))
        expected = program.bounds.get((owner, expected), expected)
        if "&" not in parameters or "mut" not in parameters or not same_borrow_type(program, expected, borrowed):
            raise EvidenceError("local DSL constructor has an incompatible borrow")
        body = constructor.body.items or []
        if len(body) != 2 or body[0] != "Self" or not is_group(body[1], "{"):
            raise EvidenceError("local DSL constructor must only initialize its fields")
        validate_initializer(program, scenario, owner, initializer_fields(body[1].items), parameter, borrowed)
    else:
        raise EvidenceError("local binding must borrow through a DSL constructor or struct initializer")
    return variable, owner


def scenario_calls(program: Program, scenario: Function) -> list[Call]:
    if program.ancestry(scenario.owner).intersection(program.driver_owners):
        raise EvidenceError("scenario is inside a protocol driver", scenario.source, scenario.line)
    if scenario.body.items is None:
        raise EvidenceError("scenario has no body")
    if scenario.body.signature_error:
        raise EvidenceError(scenario.body.signature_error, scenario.source, scenario.line)
    bindings = {"self": scenario.owner}
    calls = []
    for statement in statements(scenario.body.items):
        line = getattr(statement[0], "line", scenario.line)
        if statement[0] == "let":
            if calls:
                raise EvidenceError("local DSL binding must precede the first named step", scenario.source, line)
            try:
                binding = local_binding(program, scenario, statement)
                if not binding or binding[0] in bindings:
                    raise EvidenceError("invalid or duplicate local DSL binding")
                bindings[binding[0]] = binding[1]
            except EvidenceError as error:
                raise EvidenceError(str(error), scenario.source, line) from error
            continue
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
            if definition.asynchronous != awaited or (awaited and not scenario.asynchronous):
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


HOST_OPERATIONS = {
    "selector", "query_selector", "query_selector_all", "get_element_by_id", "find_element",
    "find_elements", "locator", "get_by_role", "get_by_text", "get_by_test_id",
    "focus", "blur", "reveal", "key", "tap", "bounds", "raw_bounds", "scroll", "scroll_to", "scroll_by",
    "scroll_into_view", "scroll_into_view_if_needed", "press_key", "send_keys",
    "key_down", "key_up", "dispatch_key", "dispatch_event", "dispatch_key_event", "keyboard_press",
    "keyboard_type", "get_bounding_client_rect", "bounding_box", "measure",
    "measure_text", "get_computed_style", "wait_for_selector", "wait_for_timeout",
}


def normalized_name(name):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name).lower()


def comparable_tokens(items):
    return tuple((item.opener, comparable_tokens(item.items)) if isinstance(item, Group)
                 else (str(item), getattr(item, "literal", None)) for item in items)


def repeated_assertion_operand(name, arguments):
    if name == "assert":
        operators = {"==", "!="}
    else:
        operators = {","}
    for index, token in enumerate(arguments):
        if isinstance(token, str) and token in operators:
            right = arguments[index + 1:]
            if "," in right:
                right = right[:right.index(",")]
            return bool(right) and comparable_tokens(arguments[:index]) == comparable_tokens(right)
    return False


def protocol_action(name, root_step, result_used):
    normalized = normalized_name(name)
    if normalized.startswith(("current_", "get_", "observe_", "snapshot_", "is_", "has_")):
        return False
    if normalized.startswith("read_"):
        # An explicit read can be a user action, such as reading setup mail.
        words = normalized_name(root_step).split("_")
        return result_used and words[0] in ("when", "and", "but") and bool({"read", "reading"}.intersection(words))
    return True


def inspect_step(program: Program, scenario: Function, call: Call, seen=frozenset(), context=None, root_step=None, result_used=False) -> StepEvidence:
    root_step = root_step or call.name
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
        uses_result = result_used or "=" in statement
        for receiver, name, macro, arguments, awaited in walk_calls(statement):
            if not macro and normalized_name(name) in HOST_OPERATIONS:
                raise EvidenceError(
                    f"host operation in step {root_step}: {receiver}.{name}; move host mechanics into the protocol driver",
                    definition.source, name.line,
                )
            if awaited and not definition.asynchronous:
                raise EvidenceError(f"await outside an asynchronous step: {name}")
            if macro and name in {"assert", "assert_eq", "assert_ne", "debug_assert", "debug_assert_eq", "debug_assert_ne"}:
                if name.startswith("debug_"):
                    raise EvidenceError("debug-only assertion")
                if not arguments or arguments[0] in ("true", "false", "<literal>"):
                    raise EvidenceError("constant assertion")
                if repeated_assertion_operand(name, arguments):
                    raise EvidenceError(f"self-comparison in step {root_step}; compare an observation with the expected result", definition.source, name.line)
                result.assertion = True
                result.observed |= any(token in ("self", ".") for token in arguments if isinstance(token, str)) or any(program.driver_reference(r) for r, _, _, _, _ in walk_calls(arguments))
            elif (program.driver_reference(receiver) and not (
                    receiver.startswith("self.") and program.is_dsl(resolved_field(program, definition.owner, receiver[5:]) or "")
                )) or receiver in definition.driver_types and definition.driver_types[receiver] in program.driver_owners:
                program.driver_operation(name, receiver, definition, awaited)
                result.operation |= protocol_action(name, root_step, uses_result)
            elif not macro and (receiver in ("", "self") or receiver.startswith("self.")):
                owner = definition.owner if receiver == "self" else ""
                if receiver.startswith("self."):
                    owner = resolved_field(program, definition.owner, receiver[5:])
                if owner is not None and any(f.name == name and f.owner == owner for f in program.functions):
                    helper = program.definition(name, owner, scenario, definition)
                    if helper.asynchronous != awaited:
                        raise EvidenceError(f"incorrect asynchronous helper call: {name}")
                    result.include(inspect_step(program, scenario, Call(name, owner), seen | {key}, definition, root_step, uses_result))
                elif not awaited and cached_alias_lookup(program, definition.owner, receiver, name):
                    # A role lookup supplies test data. It cannot prove a protocol action.
                    continue
                elif name in {"expect", "expect_err", "unwrap", "unwrap_err"}:
                    result.assertion = True
                elif name[:1].isupper() or name in {"as_ref", "clone", "is_some", "is_none", "is_ok", "is_err", "len", "new", "from", "as_str"}:
                    continue
                else:
                    raise EvidenceError(f"unresolved operation in step: {receiver}.{name}")
            elif not macro and name in {"expect", "expect_err", "unwrap", "unwrap_err"}:
                result.assertion = True
            elif not macro and (name[:1].isupper() or name in {"as_ref", "clone", "is_some", "is_none", "is_ok", "is_err", "len", "new", "from", "as_str"}):
                continue
            else:
                raise EvidenceError(f"unresolved operation in step: {receiver}.{name}")
    return result
