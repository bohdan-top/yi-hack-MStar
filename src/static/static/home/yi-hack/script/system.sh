#!/bin/sh

YI_HACK_PREFIX=/home/yi-hack
YI_PREFIX=/home/app
export PATH=/sbin:/bin:/usr/sbin:/usr/bin:/home/base/tools:$YI_HACK_PREFIX/bin:$YI_HACK_PREFIX/sbin
export LD_LIBRARY_PATH=/home/lib:$YI_HACK_PREFIX/lib
umask 077
ulimit -c 0
ulimit -s 1024

"$YI_HACK_PREFIX/script/check_conf.sh" || exit 1
touch /tmp/snapshot.disabled
hostname -F "$YI_HACK_PREFIX/etc/hostname"

mount --bind "$YI_HACK_PREFIX/script/wifidhcp.sh" "$YI_PREFIX/script/wifidhcp.sh" || exit 1
mount --bind "$YI_HACK_PREFIX/script/ethdhcp.sh" "$YI_PREFIX/script/ethdhcp.sh" || exit 1

cd "$YI_PREFIX" || exit 1
RTSP_AUDIO=$(awk -F= '$1 == "RTSP_AUDIO" { count++; value=$2 } END { if (count == 1) print value }' "$YI_HACK_PREFIX/etc/system.conf")
case "$RTSP_AUDIO" in
    aac|alaw|ulaw|pcm|yes)
        touch /tmp/audio_fifo.requested /tmp/audio_fifo_mono_8khz.requested
        ;;
esac
LD_PRELOAD="$YI_HACK_PREFIX/lib/ipc_multiplex.so" ./dispatch &
sleep 3
LD_LIBRARY_PATH="$YI_HACK_PREFIX/lib:/lib:/home/lib:/home/ms:/home/app/locallib" ./rmm &
sleep 4

# The stock cloud process starts the encoder's shared buffer. Stop only
# this instance after initialization and never start a persistent cloud service.
./cloud &
buffer_pid=$!
for i in $(seq 1 60); do
    index=$(hexdump -n 16 /dev/fshare_frame_buf | awk 'NR == 1 { print $8 }')
    case "$index" in
        ''|0000) sleep 0.2 ;;
        *) break ;;
    esac
done
kill -KILL "$buffer_pid" 2>/dev/null
wait "$buffer_pid" 2>/dev/null

ipc_cmd -x
"$YI_HACK_PREFIX/script/service.sh" mp4record start || exit 1
if "$YI_HACK_PREFIX/script/service.sh" rtsp start; then
    "$YI_HACK_PREFIX/script/wd.sh" >/dev/null &
fi
exit 0
