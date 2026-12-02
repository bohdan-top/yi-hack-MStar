#!/bin/sh

CONF_FILE="etc/system.conf"

YI_HACK_PREFIX="/home/yi-hack"

START_STOP_SCRIPT=$YI_HACK_PREFIX/script/service.sh

#LOG_FILE="/tmp/sd/wd.log"
LOG_FILE="/dev/null"

COUNTER_H=0
COUNTER_L=0
COUNTER_LIMIT=10
INTERVAL=10

get_config()
{
    key=$1
    awk -v key="$1" 'index($0, key "=") == 1 { n++; value=substr($0, length(key)+2) } END { if (n == 1) print value }' "$YI_HACK_PREFIX/$CONF_FILE"
}

restart_rtsp()
{
    $START_STOP_SCRIPT rtsp start
}

check_rtsp()
{
    #  echo "$(date +'%Y-%m-%d %H:%M:%S') - Checking RTSP process..." >> $LOG_FILE
    LISTEN=`netstat -an 2>&1 | grep ":$RTSP_PORT_NUMBER " | grep LISTEN | grep -c ^`
    SOCKET=`netstat -an 2>&1 | grep ":$RTSP_PORT_NUMBER " | grep ESTABLISHED | grep -c ^`
    CPU_1_L=`top -b -n 2 -d 1 | grep h264grabber_l | grep -v grep | tail -n 1 | awk '{print $8}'`
    CPU_1_H=`top -b -n 2 -d 1 | grep h264grabber_h | grep -v grep | tail -n 1 | awk '{print $8}'`
    CPU_2=`top -b -n 2 -d 1 | grep rRTSPServer | grep -v grep | tail -n 1 | awk '{print $8}'`

    if [ $LISTEN -eq 0 ]; then
        echo "$(date +'%Y-%m-%d %H:%M:%S') - Restarting rtsp process" >> $LOG_FILE
        killall -q rRTSPServer h264grabber_l h264grabber_h
        sleep 1
        restart_rtsp
        return
    fi
    if [[ $(get_config RTSP_STREAM) == "low" ]] || [[ $(get_config RTSP_STREAM) == "both" ]]; then
        if [ "$CPU_1_L" == "" ] || [ "$CPU_2" == "" ]; then
            echo "$(date +'%Y-%m-%d %H:%M:%S') - No running processes for low res, restarting..." >> $LOG_FILE
            killall -q rRTSPServer h264grabber_l h264grabber_h
            sleep 1
            restart_rtsp
        fi
        COUNTER_L=0
    fi
    if [[ $(get_config RTSP_STREAM) == "high" ]] || [[ $(get_config RTSP_STREAM) == "both" ]]; then
        if [ "$CPU_1_H" == "" ] || [ "$CPU_2" == "" ]; then
            echo "$(date +'%Y-%m-%d %H:%M:%S') - No running processes for high res, restarting..." >> $LOG_FILE
            killall -q rRTSPServer h264grabber_l h264grabber_h
            sleep 1
            restart_rtsp
        fi
        COUNTER_H=0
    fi
    if [ $SOCKET -gt 0 ]; then
        if [ "$CPU_1_L" == "0.0" ] && [ "$CPU_2" == "0.0" ]; then
            COUNTER_L=$((COUNTER_L+1))
            echo "$(date +'%Y-%m-%d %H:%M:%S') - Detected possible locked process for low res ($COUNTER_L)" >> $LOG_FILE
            if [ $COUNTER_L -ge $COUNTER_LIMIT ]; then
                echo "$(date +'%Y-%m-%d %H:%M:%S') - Restarting processes" >> $LOG_FILE
                killall -q rRTSPServer h264grabber_l h264grabber_h
                sleep 1
                restart_rtsp
                COUNTER_L=0
            fi
        else
            COUNTER_L=0
        fi

        if [ "$CPU_1_H" == "0.0" ] && [ "$CPU_2" == "0.0" ]; then
            COUNTER_H=$((COUNTER_H+1))
            echo "$(date +'%Y-%m-%d %H:%M:%S') - Detected possible locked process for high res ($COUNTER_H)" >> $LOG_FILE
            if [ $COUNTER_H -ge $COUNTER_LIMIT ]; then
                echo "$(date +'%Y-%m-%d %H:%M:%S') - Restarting processes" >> $LOG_FILE
                killall -q rRTSPServer h264grabber_l h264grabber_h
                sleep 1
                restart_rtsp
                COUNTER_H=0
            fi
        else
            COUNTER_H=0
        fi
    fi
}

if [ "$(get_config RTSP)" != yes ] || [ "$(get_config RTSP_ALT)" != standard ]; then
    exit 1
fi

case $(get_config RTSP_PORT) in
    ''|*[!0-9]*) RTSP_PORT=554 ;;
    *) RTSP_PORT=$(get_config RTSP_PORT) ;;
esac

if [ ! -z $RTSP_PORT ]; then
    RTSP_PORT_NUMBER=$RTSP_PORT
fi

echo "$(date +'%Y-%m-%d %H:%M:%S') - Starting RTSP watchdog..." >> $LOG_FILE

while true
do
    if [ "$(get_config RTSP)" != yes ] || [ "$(get_config RTSP_ALT)" != standard ]; then
        exit
    fi
    check_rtsp

    sleep "$INTERVAL"
done
