#!/bin/sh

# Stock dispatch also invokes this installed mount path. Keep its known
# factory hook outside the visible card and use an ordinary recording mount.
if grep -qs ' /tmp/sd/Factory tmpfs ' /proc/mounts; then
    exit 0
fi
mount -t vfat -o noexec,nodev,nosuid,umask=077 /dev/block/mmcblk0p1 /tmp/sd || exit 1
if ! mkdir -p /tmp/sd/Factory ||
    ! mount -t tmpfs -o size=4k,nosuid,nodev,noexec tmpfs /tmp/sd/Factory; then
    umount /tmp/sd
    exit 1
fi
