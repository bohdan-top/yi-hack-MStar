#!/bin/sh

CONF_FILE="etc/system.conf"

YI_HACK_PREFIX="/home/yi-hack"

YI_HACK_VER=$(cat /home/yi-hack/version)
MODEL_SUFFIX=$(cat /home/yi-hack/model_suffix)
if [[ $MODEL_SUFFIX == "y23" ]]; then
    SERIAL_NUMBER=$(dd status=none bs=1 count=20 skip=592 if=/tmp/mmap.info | tr '\0' '0' | cut -c1-20)
else
    SERIAL_NUMBER=$(dd status=none bs=1 count=20 skip=661 if=/tmp/mmap.info | tr '\0' '0' | cut -c1-20)
fi
HW_ID=$(dd status=none bs=1 count=4 skip=661 if=/tmp/mmap.info | tr '\0' '0' | cut -c1-4)

get_config()
{
    key=$1
    awk -v key="$1" 'index($0, key "=") == 1 { n++; value=substr($0, length(key)+2) } END { if (n == 1) print value }' "$YI_HACK_PREFIX/$CONF_FILE"
}

init_config()
{
    if [ -f $YI_HACK_PREFIX/etc/TZ ]; then
        TZ_TMP=`cat $YI_HACK_PREFIX/etc/TZ`
    fi

    if [[ x$(get_config USERNAME) != "x" ]] ; then
        USERNAME=$(get_config USERNAME)
        PASSWORD=$(get_config PASSWORD)
        ONVIF_USERPWD="user=$USERNAME\npassword=$PASSWORD"
        RTSP_USERPWD=$USERNAME:$PASSWORD@
    fi

    case $(get_config RTSP_PORT) in
        ''|*[!0-9]*) RTSP_PORT=554 ;;
        *) RTSP_PORT=$(get_config RTSP_PORT) ;;
    esac
    case $(get_config HTTPD_PORT) in
        ''|*[!0-9]*) HTTPD_PORT=80 ;;
        *) HTTPD_PORT=$(get_config HTTPD_PORT) ;;
    esac

    if [[ $RTSP_PORT != "554" ]] ; then
        D_RTSP_PORT=:$RTSP_PORT
    fi

    if [[ $HTTPD_PORT != "80" ]] ; then
        D_HTTPD_PORT=:$HTTPD_PORT
    fi

    if [[ $(get_config RTSP) == "yes" ]] ; then
        if [[ $(get_config RTSP_ALT) == "alternative" ]] ; then
            RTSP_DAEMON="rtsp_server_yi"
        elif [[ $(get_config RTSP_ALT) == "go2rtc" ]] ; then
            RTSP_DAEMON="go2rtc"
            if [ ! -f /tmp/sd/yi-hack/bin/go2rtc ]; then
                RTSP_DAEMON="rRTSPServer"
            fi
        else
            RTSP_DAEMON="rRTSPServer"
        fi

        RTSP_AUDIO=$(get_config RTSP_AUDIO)
        NR_LEVEL=$(get_config RTSP_AUDIO_NR_LEVEL)
        if [ "$RTSP_AUDIO" == "aac" ]; then
            if [[ $(get_config RTSP_ALT) == "alternative" ]] ; then
                # alternative is not able to convert PCM to AAC
                RTSP_AUDIO="alaw"
                ONVIF_AUDIO_ENCODER="audio_encoder=alaw"
                NR_LEVEL=""
            else
                ONVIF_AUDIO_ENCODER="audio_encoder=aac"
            fi
            HG2_AUDIO="-a"
        elif [ "$RTSP_AUDIO" == "pcm" ]; then
            ONVIF_AUDIO_ENCODER="audio_encoder=none"
        elif [ "$RTSP_AUDIO" == "none" ] || [ "$RTSP_AUDIO" == "no" ] ; then
            RTSP_AUDIO="no"
            ONVIF_AUDIO_ENCODER="audio_encoder=none"
        else
            ONVIF_AUDIO_ENCODER="audio_encoder=$RTSP_AUDIO"
        fi
        if [ ! -z $RTSP_AUDIO ]; then
            RTSP_AUDIO_OPTION="-a "$RTSP_AUDIO
        fi
        if [ ! -z $RTSP_PORT ]; then
            P_RTSP_PORT="-p "$RTSP_PORT
        fi
        if [ ! -z $USERNAME ]; then
            RTSP_USER="-u "$USERNAME
        fi
        if [ ! -z $PASSWORD ]; then
            RTSP_PASSWORD="-w "$PASSWORD
        fi
        if [ ! -z $NR_LEVEL ]; then
            NR_LEVEL="-n "$NR_LEVEL
        fi

        RTSP_RES=$(get_config RTSP_STREAM)
        RTSP_ALT=$(get_config RTSP_ALT)
    fi

    ONVIF_AUDIO_BC=$(get_config ONVIF_AUDIO_BC)
    if [ ! -z $ONVIF_AUDIO_BC ]; then
        ONVIF_AUDIO_DECODER="audio_decoder=$ONVIF_AUDIO_BC"
        if [ "$ONVIF_AUDIO_BC" != "NONE" ] && [ "$ONVIF_AUDIO_BC" != "none" ]; then
            if [ "$ONVIF_AUDIO_BC" == "G711" ]; then
                RTSP_AUDIO_BC="-b ulaw"
            else
                RTSP_AUDIO_BC="-b $ONVIF_AUDIO_BC"
            fi
        fi
    else
        ONVIF_AUDIO_BC="none"
        ONVIF_AUDIO_DECODER="audio_decoder=$ONVIF_AUDIO_BC"
    fi
    if [[ $(get_config ONVIF_ENABLE_MEDIA2) == "yes" ]] ; then
        ONVIF_ENABLE_MEDIA2=1
    else
        ONVIF_ENABLE_MEDIA2=0
    fi
    if [[ $(get_config ONVIF_FAULT_IF_UNKNOWN) == "yes" ]] ; then
        ONVIF_FAULT_IF_UNKNOWN=1
    else
        ONVIF_FAULT_IF_UNKNOWN=0
    fi
    if [[ $(get_config ONVIF_FAULT_IF_SET) == "yes" ]] ; then
        ONVIF_FAULT_IF_SET=1
    else
        ONVIF_FAULT_IF_SET=0
    fi
    if [[ $(get_config ONVIF_SYNOLOGY_NVR) == "yes" ]] ; then
        ONVIF_SYNOLOGY_NVR=1
    else
        ONVIF_SYNOLOGY_NVR=0
    fi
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
    # Pass each argument independently; never concatenate a command line.
    "$YI_HACK_PREFIX/bin/rRTSPServer" -r "$stream" -c h264 -C h264 \
        -a "$audio" -p "$port" -n "$nr" -u "$user" -w "$password" >/dev/null &
    WD_COUNT=$(ps | grep wd.sh | grep -v grep | grep -c ^)
    if [ "$WD_COUNT" -eq 0 ]; then
        (sleep 30; "$YI_HACK_PREFIX/script/wd.sh" >/dev/null) &
    fi
}

stop_rtsp()
{
    killall wd.sh
    killall rRTSPServer
}

start_onvif()
{
    # If "null" use default

    if [[ "$2" == "null" ]]; then
        ONVIF_WM_SNAPSHOT=$(get_config ONVIF_WM_SNAPSHOT)
        WATERMARK="&watermark="$ONVIF_WM_SNAPSHOT
    elif [[ "$2" == "yes" ]]; then
        WATERMARK="&watermark=yes"
    fi
    if [[ "$1" == "null" ]]; then
        ONVIF_PROFILE=$(get_config ONVIF_PROFILE)
    elif [[ "$1" == "low" ]] || [[ "$1" == "high" ]] || [[ "$1" == "both" ]]; then
        ONVIF_PROFILE=$1
    fi
    if [[ $ONVIF_PROFILE == "high" ]]; then
        ONVIF_PROFILE_0="name=Profile_0\nwidth=1920\nheight=1080\nurl=rtsp://$RTSP_USERPWD%s$D_RTSP_PORT/ch0_0.h264\nsnapurl=http://$RTSP_USERPWD%s$D_HTTPD_PORT/cgi-bin/snapshot.sh?res=high$WATERMARK\ntype=H264\n$ONVIF_AUDIO_ENCODER\n$ONVIF_AUDIO_DECODER"
    fi
    if [[ $ONVIF_PROFILE == "low" ]]; then
        ONVIF_PROFILE_1="name=Profile_1\nwidth=640\nheight=360\nurl=rtsp://$RTSP_USERPWD%s$D_RTSP_PORT/ch0_1.h264\nsnapurl=http://$RTSP_USERPWD%s$D_HTTPD_PORT/cgi-bin/snapshot.sh?res=low$WATERMARK\ntype=H264\n$ONVIF_AUDIO_ENCODER\n$ONVIF_AUDIO_DECODER"
    fi
    if [[ $ONVIF_PROFILE == "both" ]]; then
        ONVIF_PROFILE_0="name=Profile_0\nwidth=1920\nheight=1080\nurl=rtsp://$RTSP_USERPWD%s$D_RTSP_PORT/ch0_0.h264\nsnapurl=http://$RTSP_USERPWD%s$D_HTTPD_PORT/cgi-bin/snapshot.sh?res=high$WATERMARK\ntype=H264\n$ONVIF_AUDIO_ENCODER\n$ONVIF_AUDIO_DECODER"
        ONVIF_PROFILE_1="name=Profile_1\nwidth=640\nheight=360\nurl=rtsp://$RTSP_USERPWD%s$D_RTSP_PORT/ch0_1.h264\nsnapurl=http://$RTSP_USERPWD%s$D_HTTPD_PORT/cgi-bin/snapshot.sh?res=low$WATERMARK\ntype=H264\n$ONVIF_AUDIO_ENCODER\n$ONVIF_AUDIO_DECODER"
    fi

    ONVIF_SRVD_CONF="/tmp/onvif_simple_server.conf"

    echo "model=Yi Hack" > $ONVIF_SRVD_CONF
    echo "manufacturer=Yi" >> $ONVIF_SRVD_CONF
    echo "firmware_ver=$YI_HACK_VER" >> $ONVIF_SRVD_CONF
    echo "hardware_id=$HW_ID" >> $ONVIF_SRVD_CONF
    echo "serial_num=$SERIAL_NUMBER" >> $ONVIF_SRVD_CONF
    echo "ifs=wlan0" >> $ONVIF_SRVD_CONF
    echo "port=$HTTPD_PORT" >> $ONVIF_SRVD_CONF
    echo "scope=onvif://www.onvif.org/Profile/Streaming" >> $ONVIF_SRVD_CONF
    echo "scope=onvif://www.onvif.org/Profile/T" >> $ONVIF_SRVD_CONF
    echo "scope=onvif://www.onvif.org/hardware" >> $ONVIF_SRVD_CONF
    echo "scope=onvif://www.onvif.org/name" >> $ONVIF_SRVD_CONF
    echo "adv_enable_media2=$ONVIF_ENABLE_MEDIA2" >> $ONVIF_SRVD_CONF
    echo "adv_fault_if_unknown=$ONVIF_FAULT_IF_UNKNOWN" >> $ONVIF_SRVD_CONF
    echo "adv_fault_if_set=$ONVIF_FAULT_IF_SET" >> $ONVIF_SRVD_CONF
    echo "adv_synology_nvr=$ONVIF_SYNOLOGY_NVR" >> $ONVIF_SRVD_CONF
    echo "" >> $ONVIF_SRVD_CONF
    if [ ! -z $ONVIF_USERPWD ]; then
        echo -e $ONVIF_USERPWD >> $ONVIF_SRVD_CONF
        echo "" >> $ONVIF_SRVD_CONF
    fi
    if [ ! -z $ONVIF_PROFILE_0 ]; then
        echo "#Profile 0" >> $ONVIF_SRVD_CONF
        echo -e $ONVIF_PROFILE_0 >> $ONVIF_SRVD_CONF
        echo "" >> $ONVIF_SRVD_CONF
    fi
    if [ ! -z $ONVIF_PROFILE_1 ]; then
        echo "#Profile 1" >> $ONVIF_SRVD_CONF
        echo -e $ONVIF_PROFILE_1 >> $ONVIF_SRVD_CONF
        echo "" >> $ONVIF_SRVD_CONF
    fi

    if [[ $MODEL_SUFFIX == "h201c" ]] || [[ $MODEL_SUFFIX == "h305r" ]] || [[ $MODEL_SUFFIX == "y30" ]] || [[ $MODEL_SUFFIX == "h307" ]] ; then
        echo "#PTZ" >> $ONVIF_SRVD_CONF
        echo "ptz=1" >> $ONVIF_SRVD_CONF
        echo "zoom=0" >> $ONVIF_SRVD_CONF
        echo "max_step_x=360" >> $ONVIF_SRVD_CONF
        echo "max_step_y=180" >> $ONVIF_SRVD_CONF
        echo "get_position=/home/yi-hack/bin/ipc_cmd -g" >> $ONVIF_SRVD_CONF
        echo "is_moving=/home/yi-hack/bin/ipc_cmd -u" >> $ONVIF_SRVD_CONF
        echo "move_left=/home/yi-hack/bin/ipc_cmd -m left" >> $ONVIF_SRVD_CONF
        echo "move_right=/home/yi-hack/bin/ipc_cmd -m right" >> $ONVIF_SRVD_CONF
        echo "move_up=/home/yi-hack/bin/ipc_cmd -m up" >> $ONVIF_SRVD_CONF
        echo "move_down=/home/yi-hack/bin/ipc_cmd -m down" >> $ONVIF_SRVD_CONF
        echo "move_stop=/home/yi-hack/bin/ipc_cmd -m stop" >> $ONVIF_SRVD_CONF
        echo "move_preset=/home/yi-hack/bin/ipc_cmd -p %d" >> $ONVIF_SRVD_CONF
        echo "goto_home_position=/home/yi-hack/bin/ipc_cmd -p 0" >> $ONVIF_SRVD_CONF
        echo "set_preset=/home/yi-hack/script/ptz_presets.sh -a add_preset -n %d -m %s" >> $ONVIF_SRVD_CONF
        echo "set_home_position=/home/yi-hack/script/ptz_presets.sh -a set_home_position" >> $ONVIF_SRVD_CONF
        echo "remove_preset=/home/yi-hack/script/ptz_presets.sh -a del_preset -n %d" >> $ONVIF_SRVD_CONF
        echo "jump_to_abs=/home/yi-hack/bin/ipc_cmd -j %f,%f" >> $ONVIF_SRVD_CONF
        echo "jump_to_rel=/home/yi-hack/bin/ipc_cmd -J %f,%f" >> $ONVIF_SRVD_CONF
        echo "get_presets=/home/yi-hack/script/ptz_presets.sh -a get_presets" >> $ONVIF_SRVD_CONF
        echo "" >> $ONVIF_SRVD_CONF
    fi

    echo "#EVENT" >> $ONVIF_SRVD_CONF
    echo "events=3" >> $ONVIF_SRVD_CONF
    echo "#Event 0" >> $ONVIF_SRVD_CONF
    echo "topic=tns1:VideoSource/MotionAlarm" >> $ONVIF_SRVD_CONF
    echo "source_name=Source" >> $ONVIF_SRVD_CONF
    echo "source_type=tt:ReferenceToken" >> $ONVIF_SRVD_CONF
    echo "source_value=VideoSourceToken" >> $ONVIF_SRVD_CONF
    echo "input_file=/tmp/onvif_notify_server/motion_alarm" >> $ONVIF_SRVD_CONF
    echo "#Event 1" >> $ONVIF_SRVD_CONF
    echo "topic=tns1:RuleEngine/MyRuleDetector/PeopleDetect" >> $ONVIF_SRVD_CONF
    echo "source_name=VideoSourceConfigurationToken" >> $ONVIF_SRVD_CONF
    echo "source_type=xsd:string" >> $ONVIF_SRVD_CONF
    echo "source_value=VideoSourceToken" >> $ONVIF_SRVD_CONF
    echo "input_file=/tmp/onvif_notify_server/human_detection" >> $ONVIF_SRVD_CONF
    echo "#Event 2" >> $ONVIF_SRVD_CONF
    echo "topic=tns1:RuleEngine/MyRuleDetector/VehicleDetect" >> $ONVIF_SRVD_CONF
    echo "source_name=VideoSourceConfigurationToken" >> $ONVIF_SRVD_CONF
    echo "source_type=xsd:string" >> $ONVIF_SRVD_CONF
    echo "source_value=VideoSourceToken" >> $ONVIF_SRVD_CONF
    echo "input_file=/tmp/onvif_notify_server/vehicle_detection" >> $ONVIF_SRVD_CONF
    echo "#Event 3" >> $ONVIF_SRVD_CONF
    echo "topic=tns1:RuleEngine/MyRuleDetector/DogCatDetect" >> $ONVIF_SRVD_CONF
    echo "source_name=VideoSourceConfigurationToken" >> $ONVIF_SRVD_CONF
    echo "source_type=xsd:string" >> $ONVIF_SRVD_CONF
    echo "source_value=VideoSourceToken" >> $ONVIF_SRVD_CONF
    echo "input_file=/tmp/onvif_notify_server/animal_detection" >> $ONVIF_SRVD_CONF
    echo "#Event 4" >> $ONVIF_SRVD_CONF
    echo "topic=tns1:RuleEngine/MyRuleDetector/BabyCryingDetect" >> $ONVIF_SRVD_CONF
    echo "source_name=VideoSourceConfigurationToken" >> $ONVIF_SRVD_CONF
    echo "source_type=xsd:string" >> $ONVIF_SRVD_CONF
    echo "source_value=VideoSourceToken" >> $ONVIF_SRVD_CONF
    echo "input_file=/tmp/onvif_notify_server/baby_crying" >> $ONVIF_SRVD_CONF
    echo "#Event 5" >> $ONVIF_SRVD_CONF
    echo "topic=tns1:AudioAnalytics/Audio/DetectedSound" >> $ONVIF_SRVD_CONF
    echo "source_name=AudioSourceConfigurationToken" >> $ONVIF_SRVD_CONF
    echo "source_type=tt:ReferenceToken" >> $ONVIF_SRVD_CONF
    echo "source_value=AudioSourceToken" >> $ONVIF_SRVD_CONF
    echo "input_file=/tmp/onvif_notify_server/sound_detection" >> $ONVIF_SRVD_CONF

    chmod 0600 $ONVIF_SRVD_CONF
    ipc2file
    mkdir -p /tmp/onvif_notify_server
    onvif_notify_server --conf_file $ONVIF_SRVD_CONF
}

stop_onvif()
{
    killall onvif_notify_server
    killall ipc2file
    killall onvif_simple_server
}

start_wsdd()
{
    wsd_simple_server --pid_file /var/run/wsd_simple_server.pid --if_name wlan0 --xaddr "http://%s$D_HTTPD_PORT/onvif/device_service" -m `hostname` -n Yi
}

stop_wsdd()
{
    killall wsd_simple_server
}

start_ftpd()
{
    if [[ "$1" == "null" ]] ; then
        if [[ $(get_config BUSYBOX_FTPD) == "yes" ]] ; then
            FTPD_DAEMON="busybox"
        else
            FTPD_DAEMON="pure-ftpd"
        fi
    else
        FTPD_DAEMON=$1
    fi

    if [[ $FTPD_DAEMON == "busybox" ]] ; then
        tcpsvd -vE 0.0.0.0 21 ftpd -w >/dev/null &
    elif [[ $FTPD_DAEMON == "pure-ftpd" ]] ; then
        pure-ftpd -B
    fi
}

stop_ftpd()
{
    if [[ "$1" == "null" ]] ; then
        if [[ $(get_config BUSYBOX_FTPD) == "yes" ]] ; then
            FTPD_DAEMON="busybox"
        else
            FTPD_DAEMON="pure-ftpd"
        fi
    else
        FTPD_DAEMON=$1
    fi

    if [[ $FTPD_DAEMON == "busybox" ]] ; then
        killall tcpsvd
    elif [[ $FTPD_DAEMON == "pure-ftpd" ]] ; then
        killall pure-ftpd
    fi
}

ps_program()
{
    PS_PROGRAM=$(ps | grep $1 | grep -v grep | grep -c ^)
    if [ $PS_PROGRAM -gt 0 ]; then
        echo "started"
    else
        echo "stopped"
    fi
}

NAME="null"
ACTION="null"
PARAM1="null"
PARAM2="null"
RES=""

if [ $# -lt 2 ]; then
    exit
fi

NAME=$1
ACTION=$2
if [ $# -eq 3 ]; then
    PARAM1=$3
fi
if [ $# -eq 4 ]; then
    PARAM2=$4
fi

# Do not initialize optional service settings on start paths.
if [ "$ACTION" = start ]; then
    case "$NAME" in
        rtsp)
            # Ignore legacy overrides: the provisioned configuration is authoritative.
            start_rtsp || { echo "RTSP provisioning rejected" >&2; exit 1; }
            ;;
        mp4record)
            [ "$(get_config REC_WITHOUT_CLOUD)" = yes ] || exit 1
            cd /home/app || exit 1
            ./mp4record >/dev/null &
            ;;
        *)
            echo "Service outside FW-002 local-only profile" >&2
            exit 1
            ;;
    esac
    exit 0
fi

init_config

if [ "$ACTION" == "stop" ] ; then
    if [ "$NAME" == "rtsp" ]; then
        stop_rtsp
    elif [ "$NAME" == "onvif" ]; then
        stop_onvif
    elif [ "$NAME" == "wsdd" ]; then
        stop_wsdd
    elif [ "$NAME" == "ftpd" ]; then
        stop_ftpd $PARAM1
    elif [ "$NAME" == "mqtt-config" ]; then
        killall mqtt-config
    elif [ "$NAME" == "mqtt" ]; then
        killall mqttv4
    elif [ "$NAME" == "mp4record" ]; then
        killall mp4record
    elif [ "$NAME" == "all" ]; then
        stop_rtsp
        stop_onvif
        stop_wsdd
        stop_ftpd
        killall mqtt-config
        killall mqttv4
        killall mp4record
    fi
elif [ "$ACTION" == "status" ] ; then
    if [ "$NAME" == "rtsp" ]; then
        RES=$(ps_program rRTSPServer)
    elif [ "$NAME" == "onvif" ]; then
        RES=$(ps_program onvif_notify_server)
    elif [ "$NAME" == "wsdd" ]; then
        RES=$(ps_program wsd_simple_server)
    elif [ "$NAME" == "ftpd" ]; then
        RES=$(ps_program ftpd)
    elif [ "$NAME" == "mqtt" ]; then
        RES=$(ps_program mqttv4)
    elif [ "$NAME" == "mqtt-config" ]; then
        RES=$(ps_program mqtt-config)
    elif [ "$NAME" == "mp4record" ]; then
        RES=$(ps_program mp4record)
    elif [ "$NAME" == "all" ]; then
        RES=$(ps_program rRTSPServer)
    fi
fi

if [ ! -z $RES ]; then
    echo $RES
fi
