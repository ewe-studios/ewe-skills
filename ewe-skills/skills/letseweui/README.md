# Build and verify a shared Ewe user interface

Use letseweui when the same application must start or update on several platforms.
Provide the approved story, source checkout, starter application and target hosts.
A host runs the application on a desktop, phone or browser.

> Use letseweui to show a local greeting above a server greeting. Confirm that the server updates only its own line.

## Build the shared view

1. Check the starter against the [native interface manual](https://github.com/ewe-studios/ewe_platform/blob/30ece70f75e5321ca8f8875533dd4dcfafa25f43/backends/foundation_ui_native/docs/index.md).
2. Return the complete initial view from the shared index action. Use each host's public startup path.
3. Name the region for later updates with `id`. Use `MountStream` for continuous updates to that region.
4. Launch the ordinary application on each requested host. Confirm the subscription before sending an update.
5. Check both greetings and their order in the same window. Capture the screen to prove visibility.

Expect one shared scenario and a result for each host. Use [specification by example](../letsbegin/story/spec-by-example/README.md) for the scenario.
Use framework writers for messages and responses. Never construct frames by hand.
Check that the mobile libraries match the checkout. An accessibility label alone cannot prove that text remains visible.

[Skill instructions and starter paths](SKILL.md)
