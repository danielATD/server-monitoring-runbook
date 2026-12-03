# A small Linux "server": Zabbix agent 2 plus nginx as the service we watch.
FROM zabbix/zabbix-agent2:alpine-7.0-latest
USER root
RUN apk add --no-cache nginx
COPY start.sh /usr/local/bin/start.sh
RUN chmod +x /usr/local/bin/start.sh
ENTRYPOINT ["/sbin/tini", "--", "/usr/local/bin/start.sh"]
