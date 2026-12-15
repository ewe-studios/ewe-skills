# Review an Android screen with Material 3

Use this guide to choose Jetpack Compose controls or investigate an Android theme change.
Provide the screen, the active theme, the expected actions and an Android device or emulator.

> Review the Open and Done filters with TalkBack. Confirm that a long task title never covers Delete.

## Exercise the screen

1. Give the primary action a clear position. Use a single selection control for related filters.
2. Read colors and type from `MaterialTheme`. Pair each background with its matching text color.
3. Allow at least 48 by 48 density-independent pixels for each touch target.
4. Use TalkBack, the Android screen reader, to check labels, focus order and selected states.
5. Check light and dark themes, large text and the open keyboard. Save screenshots.
6. For Ewe applications, repeat each action on the local and remote hosts. Check that each tap sends one action.

Expect a list of control choices, visual evidence and action counts.
Keep default pressed and disabled states when the application supplies no override.
A screenshot cannot prove what TalkBack announces.

[Skill instructions and Android references](SKILL.md) · [Mobile design guide](../README.md)
