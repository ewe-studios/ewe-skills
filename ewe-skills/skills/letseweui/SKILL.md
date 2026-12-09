---
name: letseweui
description: Build and verify shared Ewe UI applications on desktop, iOS, Android, and the browser. Use for starter wiring, full initial views, live mounts, or acceptance tests that drive real hosts.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Build Ewe user interface (UI) applications

Read the applicable starter and the approved story before changing startup or test boundaries.
Paths start at the platform repository root. The Story 01 examples currently live on the `feature/gpui-renderer` branch.

## Mandatory law: use framework writers for wire frames

Application and fixture code must use the public Ewe UI rendering, message, and response writers.
A fixture can declare its own view with `html!` or use a normal action.
Never construct wire frames by hand in an application or fixture.
Add missing operations to the framework and use its public API.

## Use public application hosts

| Host | Entry point and source |
| --- | --- |
| Desktop | Import from `foundation_ui_native::desktop`. Use the Valtron entry attribute on the desktop launcher. Use `run_action` for the embedded core and `run_remote_view` for a read-only service. See `backends/foundation_ui_native/tests/acceptance/hello/app/desktop/app.rs`. |
| iOS | Import `EweUI` and the generated application bindings. Return the core adapter and the first action frame from the `LocalScreen` loader. Use `ServerScreen` for remote startup. See `backends/foundation_ui_project/templates/ios-app/` and `examples/ui_todo/ios/todo_on_device/App/App.swift`. |
| Android | Import `LocalEweScreen` and `RemoteEweScreen` from `ewe.ui.compose`. Create the embedded core through generated bindings and pass the first-action function to the host. See `backends/foundation_ui_project/templates/android-app/`. |
| Browser | Import the public bootstrap and call `createApp` on the existing application mount. Boot the server-rendered document. See `backends/foundation_ui_native/tests/acceptance/hello/app/web/hello.js` and `backends/foundation_ui_project/templates/web-app/`. |

Keep application startup in the ordinary entry point. Give tests that entry point with test-owned inputs.
Register the embedded action once on the real Rust core. Let the public host create its node store and apply the first frame.
On iOS, `EweScreen` draws the populated store. The starter owns the bridge and applies the first frame.
A bundled test frame bypasses the embedded action. Launch the ordinary application and observe its output externally.
The Android and iOS application bindings can expose the same Rust core and first-action function.

Enable the `desktop` feature of `foundation_ui_native` for macOS, Windows, or Linux.
GPUI is the Rust desktop window framework. Keep the Valtron runtime alive throughout its event loop.
Keep surfaces in GPUI entities and stream tasks with their mounted surface.
Apply asynchronous results through the entity context. A closed or unmounted surface stops receiving updates.
See `backends/foundation_ui_native/{Cargo.toml,src/desktop/host.rs}`.

Use the normal `ewe_ui new` and `ewe_ui build --target` commands for generated applications.
Let the application `build.rs` bundle the launch assets and package resources for the selected target.
See `bin/ewe_ui/README.md` and `backends/foundation_ui_project/templates/ui-application/build.rs`.

## Use one index action

Follow this agreed startup contract when implementing the shared index entry point:

1. Implement `RenderPlatform` on `IndexView`. Put the complete initial application content in `web()`.
2. Use the default index action on every host. The intended defaults are `Scope::All` and `Origin::Host`.
   The existing `mobile` and `desktop` defaults delegate to `web` with the same context and interaction.
3. Let the rendered HTTP endpoint select the response. Return HTML for an HTML or missing `Accept` header.
   Return Ewe frames when the client explicitly requests the frame media type.
4. Put `MountStream` in the named region that receives later updates. The stream has its own transport protocol.
5. Declare application element names with `id` and use named targets for later updates.
   Use the receiving view for default placement. The framework allocates node handles and stream positions.

Check the current implementation before using this contract. `RenderPlatform` currently requires explicit origin and scope.
The existing Hello service uses separate document and frame handlers. The single rendered endpoint and its negotiation remain proposed.
For a read-only browser page, bootstrap the delivered document. It needs neither application WebAssembly nor manual view registration.

See `backends/foundation_ui_runtime/src/view/platform.rs`,
`backends/foundation_ui_native/tests/acceptance/hello/app/{application,server}.rs`, and
`backends/foundation_ui_http/src/{response,live_stream}.rs`.

## Keep execution origin out of rendering

A stream mount declares continuous updates to a named region.
Choose a server-only producer with `#[action(server)]`, a host-only producer, or both.
The host and its transport deliver updates to the declared mount.
The renderer never branches on execution origin.
On one platform, the same application state and presentation render identically from either producer.
Platform presentation can override the shared default.

For example, choose a server-only action when an update needs a service capability.
Keep the same named stream mount when a host producer can supply the same application state.

## Verify the behavior on real hosts

- Match each Gherkin step with one domain-specific language (DSL) call in the Rust scenario.
  The scenario calls the DSL. The DSL uses the protocol driver. Keep direct driver calls out of the scenario.
- Keep expected labels, order, and relationships in the DSL. Keep host startup, waiting, observations, and capture in drivers.
- Give one shared scenario a row for each host with the same outcome. Run each named case with `--nocapture` and record its result and host.
- Read the named elements and their bounds in one selected window. Check its identity before and after an update.
  In Hello, check both greetings, with the local greeting above the server greeting and unchanged by the push.
- Use the desktop observation helper, iOS XCTest support, Android Screen, and browser locators. Capture screenshots separately when testing paint or layout.
- A label can remain exposed through accessibility while another view covers its pixels. Inspect the framebuffer when the claim is that text is fully visible.
- Observe the live subscription before publishing. A push uses the existing stream and requires no click or reload.
  Hello expects one initial request and one stream request, with the method and route for that host.

See `backends/foundation_ui_native/tests/acceptance/hello/hello_tests.rs` and the feature record in `.workbenches/ewe_desktop_ui/stories/01-render-hello/`.

## Keep the scenario stub at the transport boundary

- Prepare responses per scenario. Serve actual requests through the normal router and response writer. Render a fixture view or run a normal action. Use the framework writers to encode each response.
- Use the Foundation router and typed requests, responses, and channels. Reserve `/app/` for prepared routes in the Hello stub. Keep expected greetings and application logic outside the stub.
- Keep the shared router guard only for route lookup or registration. Release it before a handler runs or a stream waits.
- Verify normal missing-route and wrong-method behavior. Exercise new route registration while the application stream stays open.

See `backends/foundation_ui_native/tests/acceptance/hello/infra/stubs/server_stub.rs`.

### Current follow-up design

Check the story plan before relying on exchange history or an explicit stub shutdown method.
The design pairs requests with sent responses, keeps updates on their original stream entry, and records write state.
It closes streams and waits for server shutdown before discarding scenario state.
The proof covers overlapping exchanges and an empty next scenario. Treat these as acceptance criteria until the source and tests prove them.

See `.workbenches/ewe_desktop_ui/stories/01-render-hello/server-demo-plan.md`, “Scenario exchange history and shutdown.”
