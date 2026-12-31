# Implement a Python remote procedure call

Use the [Python service skill](SKILL.md) to add or change a remote procedure call.
The framework lets a client call a method on another process.

## What to provide

Provide the service definition, method name, generated message types and access rules.
Describe the result for a valid request, a missing record and a caller without permission.

## Example request

> Add a method that returns an invoice to its owner. Verify that a different user cannot read the invoice.

## What to expect

1. The agent checks the generated method signature and the project's authentication mechanism.
2. It validates the request, checks access and converts the invoice to the response type.
3. It maps failures to service errors and checks registration in `SERVICES_TO_REGISTER`.
4. It tests the registered service with allowed and denied callers.

The examples assume project authentication helpers. Confirm which helpers the service provides before applying them.
A method test alone cannot show that the server registers the service.

See [authentication](examples/authentication-patterns.md), [service tests](examples/testing-grpc-services.md) and [message generation](../protobuf/README.md).
