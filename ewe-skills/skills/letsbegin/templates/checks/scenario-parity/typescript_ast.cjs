"use strict";

// Read source syntax only. Never load or run a submitted test module.
const fs = require("node:fs");

function loadCompiler() {
    try {
        const compiler = require(require.resolve("typescript", { paths: [process.cwd(), __dirname] }));
        if (typeof compiler.createSourceFile === "function") return compiler;
    } catch {
        // Report the dependency with the supported installation command.
    }
    throw new Error("Install the TypeScript 6 compiler API with npm install --save-dev typescript@^6.");
}

function fail(message) {
    throw new Error(message);
}

function run(input, ts) {
    const files = input.sources.map((source, index) => {
        const file = ts.createSourceFile(
            source.path.endsWith(".ts") ? source.path : "inline-" + index + ".ts",
            source.text, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS,
        );
        if (file.parseDiagnostics.length) {
            const diagnostic = file.parseDiagnostics[0];
            const line = file.getLineAndCharacterOfPosition(diagnostic.start || 0).line + source.line;
            fail(source.path + ":" + line + ": " + ts.flattenDiagnosticMessageText(diagnostic.messageText, " "));
        }
        return { file, source };
    });
    function imports(file) {
        return file.statements.flatMap(statement => {
            if (!(ts.isImportDeclaration(statement) || ts.isExportDeclaration(statement))) return [];
            const reference = statement.moduleSpecifier;
            return reference && ts.isStringLiteral(reference) && reference.text.startsWith(".")
                ? [reference.text] : [];
        });
    }
    if (input.mode === "imports") return files.flatMap(entry => imports(entry.file));

    const functions = new Map();
    const types = new Map();
    const globals = new Map();
    const tests = [];
    const stepName = /^(given|when|then|and|but)(?:_|[A-Z])/;
    const driverName = /driver|protocol/i;
    function add(map, name, value) {
        if (map.has(name)) map.set(name, null);
        else map.set(name, value);
    }
    function nameOf(node) {
        return node && (ts.isIdentifier(node) || ts.isStringLiteral(node)) ? node.text : "";
    }
    function typeOf(node) {
        return node && ts.isTypeReferenceNode(node) ? nameOf(node.typeName) : "";
    }
    function bindingType(node) {
        return typeOf(node.type) || (node.initializer && ts.isNewExpression(node.initializer)
            ? nameOf(node.initializer.expression) : "");
    }
    function recordBindings(parameters, bindings) {
        for (const parameter of parameters) {
            const name = nameOf(parameter.name);
            if (name) bindings.set(name, bindingType(parameter));
            else if (ts.isObjectBindingPattern(parameter.name) && parameter.type && ts.isTypeLiteralNode(parameter.type)) {
                for (const element of parameter.name.elements) {
                    const property = parameter.type.members.find(member => nameOf(member.name) === nameOf(element.propertyName || element.name));
                    if (property) bindings.set(nameOf(element.name), bindingType(property));
                }
            }
        }
    }
    function visitDeclarations(statements) {
        for (const statement of statements) {
            if (ts.isClassDeclaration(statement) || ts.isInterfaceDeclaration(statement)) {
                const name = nameOf(statement.name);
                const fields = new Map();
                const methods = new Map();
                for (const member of statement.members) {
                    const memberName = nameOf(member.name);
                    if (ts.isPropertyDeclaration(member) || ts.isPropertySignature(member)) {
                        fields.set(memberName, bindingType(member));
                    } else if (ts.isMethodDeclaration(member) || ts.isMethodSignature(member)) {
                        add(methods, memberName, member);
                    } else if (ts.isConstructorDeclaration(member)) {
                        for (const parameter of member.parameters) {
                            if (parameter.modifiers && parameter.modifiers.some(modifier =>
                                [ts.SyntaxKind.PublicKeyword, ts.SyntaxKind.PrivateKeyword, ts.SyntaxKind.ProtectedKeyword, ts.SyntaxKind.ReadonlyKeyword].includes(modifier.kind))) {
                                fields.set(nameOf(parameter.name), bindingType(parameter));
                            }
                        }
                    }
                }
                const bases = (statement.heritageClauses || []).flatMap(clause => clause.types.map(type => nameOf(type.expression)));
                add(types, name, { fields, methods, bases, concrete: ts.isClassDeclaration(statement) });
            } else if (ts.isFunctionDeclaration(statement)) {
                add(functions, nameOf(statement.name), statement);
            } else if (ts.isVariableStatement(statement)) {
                for (const declaration of statement.declarationList.declarations) {
                    const name = nameOf(declaration.name);
                    if (!name) continue;
                    if (declaration.initializer && (ts.isArrowFunction(declaration.initializer) || ts.isFunctionExpression(declaration.initializer))) {
                        add(functions, name, declaration.initializer);
                    } else add(globals, name, bindingType(declaration));
                }
            }
        }
    }
    for (const entry of files) visitDeclarations(entry.file.statements);
    function typeMember(owner, group, name, seen = new Set()) {
        const definition = types.get(owner);
        if (!definition || seen.has(owner)) return undefined;
        seen.add(owner);
        if (definition[group].has(name)) return definition[group].get(name);
        for (const base of definition.bases) {
            const member = typeMember(base, group, name, seen);
            if (member) return member;
        }
        return undefined;
    }
    function isDriver(owner, seen = new Set()) {
        const definition = types.get(owner);
        if (!definition || seen.has(owner)) return false;
        seen.add(owner);
        return driverName.test(owner) || definition.bases.some(base => isDriver(base, seen));
    }
    function implementsType(candidate, owner, seen = new Set()) {
        if (candidate === owner) return true;
        const definition = types.get(candidate);
        if (!definition || seen.has(candidate)) return false;
        seen.add(candidate);
        return definition.bases.some(base => implementsType(base, owner, seen));
    }
    function concreteOperation(owner, name) {
        for (const [candidate, definition] of types) {
            if (!definition || !definition.concrete || !implementsType(candidate, owner)) continue;
            const method = typeMember(candidate, "methods", name);
            if (!method || !method.body) continue;
            let observedOperation = false;
            function inspectImplementation(node) {
                if (ts.isCallExpression(node) || ts.isPropertyAccessExpression(node)
                    || ts.isElementAccessExpression(node)) observedOperation = true;
                if (!ts.isThrowStatement(node)) ts.forEachChild(node, inspectImplementation);
            }
            inspectImplementation(method.body);
            if (observedOperation) return true;
        }
        return false;
    }
    function unwrap(node) {
        while (node && (ts.isAwaitExpression(node) || ts.isParenthesizedExpression(node))) node = node.expression;
        return node;
    }
    function expressionType(node, context) {
        node = unwrap(node);
        if (ts.isIdentifier(node)) return context.bindings.get(node.text) || "";
        if (node.kind === ts.SyntaxKind.ThisKeyword) return context.owner;
        if (ts.isPropertyAccessExpression(node)) {
            return typeMember(expressionType(node.expression, context), "fields", node.name.text) || "";
        }
        return "";
    }
    function functionFor(expression, context) {
        if (ts.isIdentifier(expression)) {
            const node = context.local.get(expression.text) || functions.get(expression.text);
            return node ? { node, owner: "", name: expression.text } : null;
        }
        if (ts.isPropertyAccessExpression(expression)) {
            const owner = expressionType(expression.expression, context);
            const node = typeMember(owner, "methods", expression.name.text);
            return node ? { owner, node, name: expression.name.text } : null;
        }
        return null;
    }
    function contextFor(node, owner, outer) {
        const bindings = new Map(outer ? outer.bindings : globals);
        const local = new Map(outer ? outer.local : []);
        recordBindings(node.parameters, bindings);
        if (!node.body || !ts.isBlock(node.body)) fail("step or scenario needs a block body");
        for (const statement of node.body.statements) {
            if (ts.isFunctionDeclaration(statement)) add(local, nameOf(statement.name), statement);
        }
        return {
            owner, bindings, local,
            observedFields: outer ? outer.observedFields : new Set(),
            observedBindings: new Set(),
        };
    }
    function location(node, entry) {
        return entry.file.getLineAndCharacterOfPosition(node.getStart()).line + entry.source.line;
    }
    function nestedCall(argument) {
        let illegal = false;
        function walk(node) {
            if (ts.isCallExpression(node) || ts.isNewExpression(node) || ts.isFunctionExpression(node)
                || ts.isArrowFunction(node) || ts.isBinaryExpression(node) || ts.isElementAccessExpression(node)
                || ts.isPostfixUnaryExpression(node) || ts.isPrefixUnaryExpression(node)) illegal = true;
            ts.forEachChild(node, walk);
        }
        walk(argument);
        return illegal;
    }
    function observedExpression(node, context) {
        node = unwrap(node);
        if (!node) return false;
        if (ts.isIdentifier(node)) return context.observedBindings.has(node.text);
        if (ts.isPropertyAccessExpression(node)) {
            if (node.expression.kind === ts.SyntaxKind.ThisKeyword) {
                return context.observedFields.has(context.owner + "." + node.name.text);
            }
            return observedExpression(node.expression, context);
        }
        if (ts.isElementAccessExpression(node)) return observedExpression(node.expression, context);
        if (ts.isCallExpression(node) && ts.isPropertyAccessExpression(node.expression)) {
            const owner = expressionType(node.expression.expression, context);
            return isDriver(owner) && concreteOperation(owner, node.expression.name.text);
        }
        if (ts.isBinaryExpression(node)) {
            return observedExpression(node.left, context) || observedExpression(node.right, context);
        }
        return false;
    }
    function rememberObservation(target, value, context) {
        let bindings;
        let name;
        if (ts.isIdentifier(target)) {
            bindings = context.observedBindings;
            name = target.text;
        } else if (ts.isPropertyAccessExpression(target) && target.expression.kind === ts.SyntaxKind.ThisKeyword) {
            bindings = context.observedFields;
            name = context.owner + "." + target.name.text;
        } else return;
        if (observedExpression(value, context)) bindings.add(name);
        else bindings.delete(name);
    }
    function expectTarget(expression) {
        // Match expect(value).matcher(...) and expect(value).not.matcher(...).
        if (!ts.isPropertyAccessExpression(expression)) return null;
        const matchers = /^(toBe|toEqual|toStrictEqual|toMatch|toContain|toHaveLength|toThrow|toBeTruthy|toBeFalsy|toBeDefined|toBeUndefined|toBeNull|toBeGreaterThan|toBeLessThan|toHaveProperty)(?:OrEqual)?$/;
        if (!matchers.test(expression.name.text)) return null;
        let receiver = expression.expression;
        while (ts.isPropertyAccessExpression(receiver) && ["not", "resolves", "rejects"].includes(receiver.name.text)) receiver = receiver.expression;
        return ts.isCallExpression(receiver) && nameOf(receiver.expression) === "expect" ? receiver : null;
    }
    function stepEvidence(target, outer, seen = new Set()) {
        if (seen.has(target.node)) fail("cyclic step definition: " + target.name);
        const context = contextFor(target.node, target.owner, outer);
        const evidence = { assertion: false, operation: false, observed: false };
        const merge = result => {
            for (const key of Object.keys(evidence)) evidence[key] ||= result[key];
        };
        function inspectExpression(node) {
            if (ts.isNewExpression(node) || ts.isArrowFunction(node) || ts.isFunctionExpression(node)
                || ts.isConditionalExpression(node) || (ts.isBinaryExpression(node)
                    && [ts.SyntaxKind.AmpersandAmpersandToken, ts.SyntaxKind.BarBarToken, ts.SyntaxKind.QuestionQuestionToken].includes(node.operatorToken.kind))) fail("unsupported operation inside step: " + node.getText());
            if (!ts.isCallExpression(node)) {
                ts.forEachChild(node, inspectExpression);
                if (ts.isBinaryExpression(node) && node.operatorToken.kind === ts.SyntaxKind.EqualsToken) {
                    rememberObservation(node.left, node.right, context);
                }
                return;
            }
            const expression = node.expression;
            const assertion = nameOf(expression) === "assert"
                || (ts.isPropertyAccessExpression(expression) && nameOf(expression.expression) === "assert"
                    && ["ok", "equal", "strictEqual", "deepEqual", "deepStrictEqual", "notEqual", "notStrictEqual"].includes(expression.name.text));
            const expect = expectTarget(expression);
            if (assertion || expect) {
                const argument = (expect || node).arguments[0];
                if (!observedExpression(argument, context)) fail("constant or missing observation assertion");
                evidence.assertion = true;
                evidence.observed = true;
                if (expect) for (const value of expect.arguments) inspectExpression(value);
                for (const value of node.arguments) inspectExpression(value);
                return;
            }
            if (ts.isPropertyAccessExpression(expression)) {
                const owner = expressionType(expression.expression, context);
                if (isDriver(owner)) {
                    if (!typeMember(owner, "methods", expression.name.text)
                        || !concreteOperation(owner, expression.name.text)) {
                        fail("unresolved protocol driver implementation: " + expression.getText());
                    }
                    evidence.operation = true;
                    evidence.observed = true;
                    for (const argument of node.arguments) inspectExpression(argument);
                    return;
                }
            }
            const next = functionFor(expression, context);
            if (next) {
                merge(stepEvidence(next, context, new Set([...seen, target.node])));
                for (const argument of node.arguments) inspectExpression(argument);
                return;
            }
            fail("unresolved operation in step: " + expression.getText());
        }
        let executed = false;
        for (const statement of target.node.body.statements) {
            if (ts.isFunctionDeclaration(statement)) continue;
            executed = true;
            if (ts.isExpressionStatement(statement)) inspectExpression(statement.expression);
            else if (ts.isVariableStatement(statement)) {
                for (const declaration of statement.declarationList.declarations) {
                    if (!ts.isIdentifier(declaration.name) || !declaration.initializer) fail("unresolved binding in step");
                    context.bindings.set(declaration.name.text, bindingType(declaration));
                    inspectExpression(declaration.initializer);
                    rememberObservation(declaration.name, declaration.initializer, context);
                }
            } else if (ts.isReturnStatement(statement) && statement.expression) inspectExpression(statement.expression);
            else fail("unsupported control flow inside step: " + statement.getText());
        }
        if (!executed) fail("empty step definition: " + target.name);
        return evidence;
    }
    function inspectScenario(callback, entry, title, registration) {
        const item = { name: title.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, ""), source: entry.source.path,
            line: location(registration, entry), steps: [] };
        try {
            const context = contextFor(callback, "", null);
            for (const statement of callback.body.statements) {
                if (ts.isFunctionDeclaration(statement)) continue;
                if (!ts.isExpressionStatement(statement)) fail("line " + location(statement, entry) + ": scenario contains a raw operation or unsupported statement");
                const call = unwrap(statement.expression);
                if (!ts.isCallExpression(call)) fail("line " + location(statement, entry) + ": scenario contains a raw operation");
                if (call.arguments.some(nestedCall)) fail("line " + location(statement, entry) + ": raw operation in step arguments");
                const target = functionFor(call.expression, context);
                if (!target || !stepName.test(target.name) || isDriver(target.owner)) {
                    fail("line " + location(statement, entry) + ": scenario calls the driver or an unresolved named step: " + call.expression.getText());
                }
                const step = { name: target.name };
                try {
                    step.evidence = stepEvidence(target, context);
                } catch (error) {
                    step.error = error.message;
                }
                item.steps.push(step);
            }
        } catch (error) {
            item.error = error.message;
        }
        tests.push(item);
    }
    function registrations(statements, entry) {
        for (const statement of statements) {
            if (!ts.isExpressionStatement(statement) || !ts.isCallExpression(statement.expression)) continue;
            const call = statement.expression;
            const kind = nameOf(call.expression);
            if (ts.isPropertyAccessExpression(call.expression) && ["test", "it", "describe"].includes(nameOf(call.expression.expression))) {
                fail("unsupported TypeScript test registration: " + call.expression.getText());
            }
            if (!["test", "it", "describe"].includes(kind)) continue;
            const [title, callback] = call.arguments;
            if (!title || !ts.isStringLiteral(title) || !callback
                || !(ts.isArrowFunction(callback) || ts.isFunctionExpression(callback)) || !ts.isBlock(callback.body)) {
                fail("unsupported TypeScript test registration: " + call.getText());
            }
            if (kind === "describe") {
                visitDeclarations(callback.body.statements);
                registrations(callback.body.statements, entry);
            } else inspectScenario(callback, entry, title.text, call);
        }
    }
    for (const entry of files) registrations(entry.file.statements, entry);
    return tests;
}

try {
    const input = JSON.parse(fs.readFileSync(0, "utf8"));
    process.stdout.write(JSON.stringify(run(input, loadCompiler())));
} catch (error) {
    process.stderr.write(error.message + "\n");
    process.exitCode = 1;
}
