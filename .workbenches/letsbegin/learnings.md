# Findings

The specification rule says a scenario calls only named steps.
The parity check compares names in Markdown. It does not inspect direct calls in executable files.
The placement check looks for test code in production files. The lock protects file contents.
None of these checks proves that a scenario follows the named steps.
