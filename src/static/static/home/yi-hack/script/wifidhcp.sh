#!/bin/sh

exec udhcpc -i wlan0 -b -s /home/app/script/default.script -x hostname:yi-hack
