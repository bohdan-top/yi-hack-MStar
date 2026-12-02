#!/bin/sh

set +x
umask 077

SYSTEM_CONF_FILE="/home/yi-hack/etc/system.conf"
CAMERA_CONF_FILE="/home/yi-hack/etc/camera.conf"
MQTTV4_CONF_FILE="/home/yi-hack/etc/mqttv4.conf"

PARMS1="
HTTPD=no
TELNETD=no
SSHD=no
FTPD=no
BUSYBOX_FTPD=no
MDNSD=no
DISABLE_CLOUD=yes
REC_WITHOUT_CLOUD=yes
MQTT=no
RTSP=no
RTSP_ALT=standard
RTSP_STREAM=high
RTSP_AUDIO=no
RTSP_AUDIO_NR_LEVEL=0
SPEAKER_AUDIO=no
SNAPSHOT=no
SNAPSHOT_VIDEO=no
SNAPSHOT_LOW=no
TIMELAPSE=no
TIMELAPSE_FTP=no
TIMELAPSE_FTP_SAME_NAME=no
TIMELAPSE_DT=60
TIMELAPSE_VDT=
ONVIF=no
ONVIF_WSDD=no
ONVIF_PROFILE=high
ONVIF_WM_SNAPSHOT=yes
ONVIF_AUDIO_BC=NONE
ONVIF_ENABLE_MEDIA2=no
ONVIF_FAULT_IF_UNKNOWN=no
ONVIF_FAULT_IF_SET=no
ONVIF_SYNOLOGY_NVR=no
TIME_OSD=no
NTPD=no
NTP_SERVER=
PROXYCHAINSNG=no
RTSP_PORT=554
HTTPD_PORT=80
USERNAME=
PASSWORD=
EVENTS_TIME=autodetect
FREE_SPACE=0
FTP_UPLOAD=no
FTP_HOST=
FTP_DIR=
FTP_DIR_TREE=no
FTP_USERNAME=
FTP_PASSWORD=
FTP_FILE_DELETE_AFTER_UPLOAD=yes
SSH_PASSWORD=
CRONTAB=
DEBUG_LOG=no
STATIC_IP=
STATIC_MASK=
STATIC_GW=
STATIC_DNS1=
STATIC_DNS2="

PARMS2="
SWITCH_ON=yes
SAVE_VIDEO_ON_MOTION=yes
SENSITIVITY=low
BABY_CRYING_DETECT=no
SOUND_DETECTION=no
SOUND_SENSITIVITY=80
LED=no
ROTATE=no
IR=yes
CRUISE=no"

PARMS3="
MQTT_IP=0.0.0.0
MQTT_PORT=1883
MQTT_CLIENT_ID=yi-cam
MQTT_USER=
MQTT_PASSWORD=
MQTT_PREFIX=yicam
TOPIC_BIRTH_WILL=status
TOPIC_MOTION=motion_detection
TOPIC_MOTION_IMAGE=motion_detection_image
MOTION_IMAGE_DELAY=0.5
TOPIC_MOTION_FILES=motion_files
TOPIC_SOUND_DETECTION=sound_detection
BIRTH_MSG=online
WILL_MSG=offline
MOTION_START_MSG=motion_start
MOTION_STOP_MSG=motion_stop
BABY_CRYING_MSG=crying
SOUND_DETECTION_MSG=sound_detected
MQTT_KEEPALIVE=120
MQTT_QOS=1
MQTT_RETAIN_BIRTH_WILL=1
MQTT_RETAIN_MOTION=0
MQTT_RETAIN_MOTION_IMAGE=0
MQTT_RETAIN_MOTION_FILES=0
MQTT_RETAIN_SOUND_DETECTION=0"

if [ ! -f $SYSTEM_CONF_FILE ]; then
    touch $SYSTEM_CONF_FILE
fi
for i in $PARMS1
do
    if [ ! -z "$i" ]; then
        PAR=$(echo "$i" | cut -d= -f1)
        MATCH=$(cat $SYSTEM_CONF_FILE | grep ^$PAR=)
        if [ -z "$MATCH" ]; then
            echo "$i" >> $SYSTEM_CONF_FILE
        fi
    fi
done

if [ ! -f $CAMERA_CONF_FILE ]; then
    touch $CAMERA_CONF_FILE
fi
for i in $PARMS2
do
    if [ ! -z "$i" ]; then
        PAR=$(echo "$i" | cut -d= -f1)
        MATCH=$(cat $CAMERA_CONF_FILE | grep ^$PAR=)
        if [ -z "$MATCH" ]; then
            echo "$i" >> $CAMERA_CONF_FILE
        fi
    fi
done

if [ ! -f $MQTTV4_CONF_FILE ]; then
    touch $MQTTV4_CONF_FILE
fi
for i in $PARMS3
do
    if [ ! -z "$i" ]; then
        PAR=$(echo "$i" | cut -d= -f1)
        MATCH=$(cat $MQTTV4_CONF_FILE | grep ^$PAR=)
        if [ -z "$MATCH" ]; then
            echo "$i" >> $MQTTV4_CONF_FILE
        fi
    fi
done

# FW-002: restored and legacy files must not override the local-only profile.
# Retain the provisioned RTSP switch, credentials and supported stream options.
FIXED_PROFILE="HTTPD=no TELNETD=no SSHD=no FTPD=no BUSYBOX_FTPD=no MDNSD=no DISABLE_CLOUD=yes REC_WITHOUT_CLOUD=yes MQTT=no RTSP_ALT=standard RTSP_PORT=554 SPEAKER_AUDIO=no SNAPSHOT=no SNAPSHOT_VIDEO=no SNAPSHOT_LOW=no TIMELAPSE=no TIMELAPSE_FTP=no TIMELAPSE_VDT= ONVIF=no ONVIF_WSDD=no ONVIF_AUDIO_BC=NONE TIME_OSD=no NTPD=no NTP_SERVER= PROXYCHAINSNG=no FTP_UPLOAD=no CRONTAB= DEBUG_LOG=no"
PROFILE_TMP=$(mktemp "$SYSTEM_CONF_FILE.fw002.XXXXXX") || exit 1
if ! awk -v profile="$FIXED_PROFILE" '
    BEGIN {
        n=split(profile, entries, " ")
        for (i=1; i<=n; i++) {
            p=index(entries[i], "=")
            fixed[substr(entries[i], 1, p-1)]=1
        }
    }
    { p=index($0, "="); if (!p || !(substr($0, 1, p-1) in fixed)) print }
    END { for (i=1; i<=n; i++) print entries[i] }
' "$SYSTEM_CONF_FILE" > "$PROFILE_TMP" || ! chmod 0600 "$PROFILE_TMP" || ! mv -f "$PROFILE_TMP" "$SYSTEM_CONF_FILE"; then
    rm -f "$PROFILE_TMP"
    exit 1
fi
chmod 0600 "$SYSTEM_CONF_FILE" "$CAMERA_CONF_FILE" "$MQTTV4_CONF_FILE" || exit 1

# A trusted maintenance card can provision RTSP as data. A recording card has
# no executable hook. Credentials are stored only in the private live config.
PROVISION_FILE=/tmp/sd/yi-rtsp.conf
if [ -f "$PROVISION_FILE" ] && [ ! -L "$PROVISION_FILE" ]; then
    PROFILE_TMP=$(mktemp "$SYSTEM_CONF_FILE.fw002.XXXXXX") || exit 1
    if [ "$(wc -c < "$PROVISION_FILE")" -le 256 ] &&
        LC_ALL=C awk '
            FILENAME == ARGV[1] {
                sub(/\r$/, "")
                key=substr($0, 1, index($0, "=")-1)
                value=substr($0, index($0, "=")+1)
                if (key !~ /^(USERNAME|PASSWORD|RTSP_AUDIO)$/ || key in settings) invalid=1
                else settings[key]=value
                next
            }
            !/^(RTSP|USERNAME|PASSWORD|RTSP_AUDIO)=/ { print }
            END {
                if (invalid || settings["RTSP_AUDIO"] !~ /^(no|aac)$/) exit 1
                for (i=1; i<=2; i++) {
                    key=(i == 1 ? "USERNAME" : "PASSWORD")
                    if (settings[key] !~ /^[A-Za-z0-9._~-]+$/ || length(settings[key]) > 64) exit 1
                    print key "=" settings[key]
                }
                print "RTSP_AUDIO=" settings["RTSP_AUDIO"]
                print "RTSP=yes"
            }
        ' "$PROVISION_FILE" "$SYSTEM_CONF_FILE" > "$PROFILE_TMP"; then
        if ! mv -f "$PROFILE_TMP" "$SYSTEM_CONF_FILE"; then
            rm -f "$PROFILE_TMP"
            exit 1
        fi
        rm -f "$PROVISION_FILE"
    else
        rm -f "$PROFILE_TMP"
        echo "RTSP provisioning rejected" >&2
    fi
fi
