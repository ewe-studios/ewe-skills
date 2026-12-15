# Review an iPhone screen

Use this guide for native iPhone controls, color overrides and accessible text.
Provide the screen, expected actions, theme and a simulator or device.
For Ewe, identify the local and server entry points.

> Review the task editor on iPhone. Confirm that VoiceOver users can reach Delete without swiping the row.

## Check native behavior

1. Use the [iPhone design guide](references/iphone.md) to choose controls for the title, actions and row content.
2. Trace each control through its presentation role. A role tells the renderer which purpose the control serves.
3. Apply custom colors and fonts only to the intended part. Preserve selection and destructive action states.
4. Capture a long title and a completed item. Repeat in dark mode with large text and the keyboard open.
5. Use VoiceOver, the iPhone screen reader, to check labels, values and action order.
6. After a shared renderer change, repeat the task through both `LocalScreen` and `ServerScreen`.

You get screenshots and observations for the controls you exercise.
A theme change must preserve the action that each control sends.

[Skill instructions](SKILL.md) · [Mobile design guide](../README.md)
