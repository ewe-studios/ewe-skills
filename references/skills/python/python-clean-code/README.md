# Choose a Python skill

Use [Python Clean Code](SKILL.md) when a request covers several parts of a Python project.
This skill helps the agent select the instructions that apply to your change.

## What to provide

Name the project directory, the behavior you want and the checks that show success.
Mention any existing package manager, framework or service contract.

| Your task | Start here |
| --- | --- |
| Create a package or change project tools | [Directory and configuration](directory-and-configuration/README.md) |
| Change a function or its error handling | [Implementation](implementation/README.md) |
| Check valid, invalid and boundary cases | [Testing](testing/README.md) |
| Investigate delays in concurrent work | [Asynchronous Python](async/README.md) |
| Work with Django | [Settings](django/configuration/README.md), [models](django/models/README.md) or [tests](django/testing/README.md) |
| Change a remote procedure call | [Protocol Buffers](grpc/protobuf/README.md) or [services](grpc/services/README.md) |
| Share code between packages in one repository | [Multiple services](monorepo/README.md) |

## Example request

> Review the order importer. Choose the skills for rejecting invalid quantities and testing the error. Explain your choices before editing.

## What to expect

The agent inspects the importer and its tests. It selects the implementation and testing guides.
It identifies where the importer validates quantities and which cases need tests.

The index provides direction. Selecting guides alone leaves the project unchanged.
