#!/bin/sh

set +x
YI_HACK_PREFIX=/home/yi-hack
MODEL_SUFFIX=$(cat "$YI_HACK_PREFIX/model_suffix")
export PATH=/sbin:/bin:/usr/sbin:/usr/bin:/home/base/tools:$YI_HACK_PREFIX/bin
export LD_LIBRARY_PATH=/home/lib:$YI_HACK_PREFIX/lib
ulimit -c 0

get_config()
{
    awk -v key="$1" 'index($0, key "=") == 1 { n++; value=substr($0, length(key)+2) }
        END { if (n == 1) print value }' "$YI_HACK_PREFIX/etc/system.conf"
}

start_rtsp()
{
    # FW-002: use only the standard shipped daemon and explicit provisioning.
    [ "$(get_config RTSP)" = yes ] || return 1
    [ "$(get_config RTSP_ALT)" = standard ] || return 1
    LC_ALL=C
    export LC_ALL
    local user password stream audio port nr
    user=$(get_config USERNAME)
    password=$(get_config PASSWORD)
    stream=$(get_config RTSP_STREAM)
    audio=$(get_config RTSP_AUDIO)
    port=$(get_config RTSP_PORT)
    nr=$(get_config RTSP_AUDIO_NR_LEVEL)

    # The server uses 65-byte credential buffers. Reject empty, oversized and
    # nonportable credentials rather than allowing anonymous fallback.
    case "$user" in ''|*[!A-Za-z0-9._~-]*) return 1 ;; esac
    case "$password" in ''|*[!A-Za-z0-9._~-]*) return 1 ;; esac
    [ "${#user}" -le 64 ] && [ "${#password}" -le 64 ] || return 1
    case "$stream" in high|low|both) ;; *) return 1 ;; esac
    case "$audio" in no|aac|alaw|ulaw|pcm|yes) ;; *) return 1 ;; esac
    case "$port" in ''|0*|*[!0-9]*) return 1 ;; esac
    [ "${#port}" -le 5 ] && [ "$port" -le 65535 ] || return 1
    case "$nr" in ''|*[!0-9]*) return 1 ;; esac
    [ "${#nr}" -le 2 ] && [ "$nr" -le 30 ] || return 1

    # Environment variables override the daemon's command line upstream.
    unset RRTSP_RES RRTSP_CODEC_LOW RRTSP_CODEC_HIGH RRTSP_AUDIO RRTSP_AUDIO_BC \
        RRTSP_PORT RRTSP_DEBUG RRTSP_USER RRTSP_PWD NR_LEVEL

    case "$stream" in
        low|both) "$YI_HACK_PREFIX/bin/h264grabber_l" -m "$MODEL_SUFFIX" -r low -f & ;;
    esac
    case "$stream" in
        high|both) "$YI_HACK_PREFIX/bin/h264grabber_h" -m "$MODEL_SUFFIX" -r high -f & ;;
    esac
    # Send credentials on stdin to keep them out of process arguments.
    printf '%s\n' "$user" "$password" |
        "$YI_HACK_PREFIX/bin/rRTSPServer" -r "$stream" -c h264 -C h264 \
        -a "$audio" -p "$port" -n "$nr" --auth-stdin >/dev/null &
}

case "$1:$2" in
    rtsp:start)
        start_rtsp || exit 1
        ;;
    mp4record:start)
        cd /home/app || exit 1
        # Apply the motion setting here because the Web UI is disabled.
        ipc_cmd -t on || exit 1
        ipc_cmd -v detect || exit 1
        ./mp4record >/dev/null &
        ;;
    rtsp:stop)
        killall -q wd.sh rRTSPServer h264grabber_l h264grabber_h
        ;;
    mp4record:stop)
        killall -q mp4record
        ;;
    rtsp:status)
        if pidof rRTSPServer >/dev/null; then echo started; else echo stopped; fi
        ;;
    mp4record:status)
        if pidof mp4record >/dev/null; then echo started; else echo stopped; fi
        ;;
    *)
        echo "Service outside FW-002 local-only profile" >&2
        exit 1
        ;;
esac
