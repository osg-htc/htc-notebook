#!/bin/bash

# Upstream's entrypoint starts HTCondor and then runs its arguments.
# Pass it run-image-init.sh, which runs the scripts in /image-init.d/
# before the requested command.

exec /.entrypoint.sh /usr/local/bin/run-image-init.sh "$@"
