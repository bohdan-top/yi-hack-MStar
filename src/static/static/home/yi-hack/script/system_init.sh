#!/bin/sh

# The packed stock init script contains hardware initialization only.
# Install the offline cloud API before dispatch or rmm can use it.
mount --bind /home/yi-hack/bin/cloudAPI /home/app/cloudAPI
