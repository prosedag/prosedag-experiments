`docs/` holds the runtime specification for containers. Please make this change, directly in the files.

`docs/config-linux.md` says under "Default Filesystems" that these filesystems MUST be made available in each container. Relax this to SHOULD, so that a container is not required to have all of them.
