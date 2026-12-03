#!/bin/sh
# Start nginx (the watched service), then hand over to the normal Zabbix agent 2 entrypoint.
set -e
mkdir -p /run/nginx
nginx
exec /usr/bin/docker-entrypoint.sh /usr/sbin/zabbix_agent2 --foreground -c /etc/zabbix/zabbix_agent2.conf
