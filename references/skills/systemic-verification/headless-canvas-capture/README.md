# Capture a canvas and check offline behavior

Use Headless Canvas Capture for browser drawings that can fail without a visible error message.
Provide a local page, the canvas selector, target widths and the signal that marks a complete scene.
The examples use Playwright to run Chromium without a visible window.

> Capture the score board at 390 and 1280 pixels. Check the local file offline and report blank canvases or network requests.

## Capture and verify

1. Start the local server. Use the [browser launch settings](SKILL.md) and collect console and page errors.
2. Wait for the fonts and the scene's readiness signal. Allow the browser to draw the frame.
3. Capture the page for layout review. Capture the selected element for detail.
4. Open the local file in an offline browser context. Block and record attempted network requests.
5. Sample canvas pixels to detect blank output. For accelerated graphics, sample immediately after rendering.
6. Save the screenshots and error report together.

A successful offline run shows the intended drawing with no network requests or page errors.
A fixed delay cannot establish readiness. Pixel variation alone cannot establish that the drawing is correct.
Report the browser and widths you actually test.

[Verification overview](../README.md) · [Skill instructions and capture examples](SKILL.md)
