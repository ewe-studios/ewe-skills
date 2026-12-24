# Generate Python messages from Protocol Buffers

Use the [Protocol Buffers skill](SKILL.md) when a message definition changes or generated imports fail.
A Protocol Buffers schema describes the fields that two programs exchange.

## What to provide

Identify the `.proto` source, the affected Python packages and the project's generation process.
Include an example message and any older consumers that must still read it.

## Example request

> Add an optional delivery note to the order message. Regenerate the Python modules. Check that an older message still loads.

## What to expect

1. The agent checks the schema, package names, field numbers and import paths.
2. It changes the source definition and runs the project's generator.
3. It keeps the `_pb2` suffix on generated message imports and aliases.
4. It checks that Python can import the modules and read example messages.

This skill expects the schema and generated files to travel together in Git.
If generation fails, the agent reports the missing tool or failing step. Manual edits can disappear during regeneration.

See [generation](examples/code-generation.md), [imports](examples/protobuf-imports.md) and [service implementation](../services/README.md).
