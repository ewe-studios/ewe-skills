# Check virtualization on GitHub runners

Use this repository guide when a continuous integration job cannot start a virtual machine or create a network interface.
Supply the workflow, runner image, processor type, container settings and failing step output.
This guide lives outside the packaged plugin.

> Review the skipped Firecracker test on ubuntu-latest. Check whether the runner can open the device and create the network interface.

## Diagnose the job

1. Identify whether GitHub starts the job directly on the runner or inside a container.
2. Inspect the device list and access rules for `/dev/kvm` and `/dev/net/tun`.
3. On a supported host, follow the [device setup steps](SKILL.md) before starting the virtual machine.
4. Check permission to create the network interface separately. Device file access alone does not grant that permission.
5. Rerun the job and verify that the test actually executes. Report missing devices explicitly.

Expect a runner diagnosis and evidence from the affected job.
A container cannot configure the host by changing its own device rules.
Runner images can change. Treat the observed device availability as specific to the run.

See the [runner limits and references](SKILL.md) and the [repository guide](../../README.md).
