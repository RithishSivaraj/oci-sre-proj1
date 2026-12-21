# Verification Evidence
All IPs are redacted as <IP> or <VM_IP>.
## 1. app.py running on the VM:
```console
[opc@sre-proj1-vnic ~]$ docker images hello-sre
                                                                                                                             i Info →   U  In Use
IMAGE              ID             DISK USAGE   CONTENT SIZE   EXTRA
hello-sre:v1.0.0   cde04c5e5a72        174MB         43.3MB    U   
```
```console
[opc@sre-proj1-vnic ~]$ docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' hello-sre
unless-stopped
```
```console
[opc@sre-proj1-vnic ~]$ curl -i localhost:8080/
HTTP/1.0 200 OK
Server: BaseHTTP/0.6 Python/3.12.16
Date: Sat, 19 Dec 2026 17:17:19 GMT
Content-type: text/plain
Content-length: 36

Hello World! This is version v1.0.0
```

```console
[opc@sre-proj1-vnic ~]$ curl -i localhost:8080/health
HTTP/1.0 200 OK
Server: BaseHTTP/0.6 Python/3.12.16
Date: Sat, 19 Dec 2026 17:17:23 GMT
Content-type: text/plain
Content-length: 3

ok
```
## 2. Host firewall before:
```console
[opc@sre-proj1-vnic oci-sre-proj1]$ sudo firewall-cmd --state
running
```
```console
[opc@sre-proj1-vnic oci-sre-proj1]$ sudo firewall-cmd --get-active-zones
docker
  interfaces: docker0
public
  interfaces: enp0s5
```

```console
[opc@sre-proj1-vnic oci-sre-proj1]$ sudo firewall-cmd --list-all
public (active)
  target: default
  icmp-block-inversion: no
  interfaces: enp0s5
  sources: 
  services: dhcpv6-client ssh
  ports: 
  protocols: 
  forward: yes
  masquerade: no
  forward-ports: 
  source-ports: 
  icmp-blocks: 
  rich rules:
```
## 3. Host firewall after:
```console
[opc@sre-proj1-vnic oci-sre-proj1]$ sudo firewall-cmd --permanent --add-port=8080/tcp
success
```
```console
[opc@sre-proj1-vnic oci-sre-proj1]$ sudo firewall-cmd --reload
success
```
```console
[opc@sre-proj1-vnic oci-sre-proj1]$ sudo firewall-cmd --list-all
public (active)
  target: default
  icmp-block-inversion: no
  interfaces: enp0s5
  sources: 
  services: dhcpv6-client ssh
  ports: 8080/tcp
  protocols: 
  forward: yes
  masquerade: no
  forward-ports: 
  source-ports: 
  icmp-blocks: 
  rich rules:
```
## 4. Security list and external access from Mac:
| Source | Protocol | Destination port | Purpose |
|---|---|---|---|
| `0.0.0.0/0` | ICMP type 3, code 4 | — | Path MTU discovery (default, kept) |
| `10.0.0.0/16` | ICMP type 3 | — | Internal unreachable messages (default, kept) |
| `0.0.0.0/0` | TCP | 8080 | hello-sre app |
| `<MY_IP>/32` | TCP | 22 | SSH from candidate IP only |

```console
(base) rithishsivaraj@Rithishs-MacBook-Pro oci-sre-proj1 % curl -i http://<VM_IP>:8080/
HTTP/1.0 200 OK
Server: BaseHTTP/0.6 Python/3.12.16
Date: Sat, 19 Dec 2026 17:24:31 GMT
Content-type: text/plain
Content-length: 36

Hello World! This is version v1.0.0
```

```console
(base) rithishsivaraj@Rithishs-MacBook-Pro oci-sre-proj1 % curl -i http://<VM_IP>:8080/health
HTTP/1.0 200 OK
Server: BaseHTTP/0.6 Python/3.12.16
Date: Sat, 19 Dec 2026 17:24:53 GMT
Content-type: text/plain
Content-length: 3

ok

```
## 5. Deployed image tag and logs:
```console
[opc@sre-proj1-vnic ~]$ docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
NAMES       IMAGE              STATUS        PORTS
hello-sre   hello-sre:v1.0.0   Up 22 hours   0.0.0.0:8080->8080/tcp, [::]:8080->8080/tcp
```
```console
[opc@sre-proj1-vnic ~]$ docker inspect -f '{{.Config.Image}} {{.Image}}' hello-sre
hello-sre:v1.0.0 sha256:cde04c5e5a720a52f52bd9f51c7f7ff0d94a92361d7d49f6a8ae8af22292a0cb
```

### Recent Logs:
```console
[opc@sre-proj1-vnic ~]$ docker logs --tail 10 hello-sre
2026-12-19 14:40:39,753 - INFO - 176.65.132.66 "GET /v1/models HTTP/1.1" 404 -
2026-12-19 15:14:18,409 - INFO - 172.239.71.239 "GET / HTTP/1.1" 200 -
2026-12-19 15:20:59,555 - INFO - 45.198.224.125 "GET / HTTP/1.1" 200 -
2026-12-19 15:30:42,045 - INFO - 185.12.59.118 code 400, message Bad request version ('À\x14À')
2026-12-19 15:30:42,045 - INFO - 185.12.59.118 "ÎÊMÃ'ôItF¹}Áø¯hÕxHÃU¡H9©^RKô æqä\Òú«ªâ¼í¨þhË§°,fð9 Ì¨Ì©À/À0À+À,ÀÀ	ÀÀ" 400 -
2026-12-19 15:39:10,920 - INFO - 45.79.207.110 "GET / HTTP/1.1" 200 -
2026-12-19 15:39:23,095 - INFO - 172.236.228.115 "GET / HTTP/1.1" 200 -
2026-12-19 16:00:41,258 - INFO - 109.105.210.104 "GET / HTTP/1.1" 200 -
2026-12-19 16:00:47,405 - INFO - 109.105.210.104 "GET /ext-js/app/common/zld_product_spec.js HTTP/1.1" 404 -
2026-12-19 16:05:34,083 - INFO - <IP> "GET /health HTTP/1.1" 200 -
```

### Live request from Mac:
Ran `docker logs -f hello-sre` on the VM, then curled `/` and `/health` from my Mac:
```console
2026-12-19 16:42:47,179 - INFO - <IP> "GET / HTTP/1.1" 200 -
2026-12-19 16:42:54,621 - INFO - <IP> "GET /health HTTP/1.1" 200 -
```
## 6. Recovery after process kill:
Simulated a crash by killing the App process from the VM with SIGKILL instead of docker stop or docker kill since docker will treat those as intentional stops. A loop on my local mac checked health every 0.65s.

Result:
Docker restarted the container automatically, leaving the service unavailable for 0.55 s. First request after the kill was answered 1.25 s after the last request before the kill, and did not take any manual action.

### Before:
```console
[opc@sre-proj1-vnic ~]$ docker inspect -f 'PID={{.State.Pid}} Restarts={{.RestartCount}} Started={{.State.StartedAt}}' hello-sre
PID=152328 Restarts=0 Started=2026-12-18T18:36:02.734929708Z
```

### Kill:
```console
[opc@sre-proj1-vnic ~]$ date -u +%T; sudo kill -9 $(docker inspect -f '{{.State.Pid}}' hello-sre)
18:11:30
```

### After:
```console
[opc@sre-proj1-vnic ~]$ docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
NAMES       IMAGE              STATUS
hello-sre   hello-sre:v1.0.0   Up 16 seconds
```
```console
[opc@sre-proj1-vnic ~]$ docker inspect -f 'PID={{.State.Pid}} Restarts={{.RestartCount}} Started={{.State.StartedAt}}' hello-sre
PID=201123 Restarts=1 Started=2026-12-19T18:11:30.498568262Z
```

### Docker event record:
```console
[opc@sre-proj1-vnic ~]$ docker events --since 5m --until "$(date +%s)" --filter container=hello-sre
2026-12-19T18:11:30.477639351Z container die 57341b30b2132c4f949b4cd129be77d14e89a9db8cee39f4e84d2d7e775ecf8e (execDuration=84927, exitCode=137, image=hello-sre:v1.0.0, name=hello-sre, restarting=true)
2026-12-19T18:11:30.818781168Z container start 57341b30b2132c4f949b4cd129be77d14e89a9db8cee39f4e84d2d7e775ecf8e (image=hello-sre:v1.0.0, name=hello-sre)
```

* exitCode=137 = 128 + 9 -> proces killed by SIGKILL (signal kill)
* restarting=true = restart policy (unless-stopped) applied, as I simulated a non-intentional stop
* execDuration=84927 = container running 23.6 hours prior to this kill.
* Old PID : 152328
* New PID : 201123

### Application logs around the kill:
```console
[opc@sre-proj1-vnic ~]$ docker logs --since 2026-12-19T18:11:28 --until 2026-12-19T18:11:33 hello-sre
2026-12-19 18:11:28,059 - INFO - <MY_IP> "GET /health HTTP/1.1" 200 -
2026-12-19 18:11:28,694 - INFO - <MY_IP> "GET /health HTTP/1.1" 200 -
2026-12-19 18:11:29,340 - INFO - <MY_IP> "GET /health HTTP/1.1" 200 -
2026-12-19 18:11:30,054 - INFO - <MY_IP> "GET /health HTTP/1.1" 200 -
2026-12-19 18:11:31,025 - INFO - starting on 0.0.0.0:8080 version=v1.0.0
2026-12-19 18:11:31,300 - INFO - <MY_IP> "GET /health HTTP/1.1" 200 -
2026-12-19 18:11:31,940 - INFO - <MY_IP> "GET /health HTTP/1.1" 200 -
2026-12-19 18:11:32,671 - INFO - <MY_IP> "GET /health HTTP/1.1" 200 -
```

## 7. Recovery after VM Reboot:
Initiated a VM reboot with `sudo reboot`. Ran a loop similar to the one above, for checking `/health`, about every 0.65 s.

Result:
After the reboot, Docker started up again at boot and brought the container back on its own. App was unavailable for 47 s,
where most was the VM shutting down and booting back up. VM came back up after about 18 s, once the OS finished booting.

### Before:
```console
[opc@sre-proj1-vnic ~]$ uptime -s
2026-12-16 17:55:44
[opc@sre-proj1-vnic ~]$ docker inspect -f 'PID={{.State.Pid}} Restarts={{.RestartCount}} Started={{.State.StartedAt}}' hello-sre
PID=201123 Restarts=1 Started=2026-12-19T18:11:30.498568262Z
```
* VM had been up since creation on December 16th, and Restarts=1 from the prior process-kill test.

### Reboot:
```console
[opc@sre-proj1-vnic ~]$ date -u +%T; sudo reboot
18:52:58

Broadcast message from root@localhost.localdomain on pts/1 (Sat 2026-12-19 18:52:58 GMT):

The system will reboot now!

Read from remote host <VM_PUBLIC_IP>: Connection reset by peer
Connection to <VM_PUBLIC_IP> closed.
client_loop: send disconnect: Broken pipe
```
### Health Checks:
```console
12:53:26 000
12:53:28 000
12:53:30 000
12:53:30 000
12:53:31 000
12:53:31 000
12:53:32 000
12:53:33 000
12:53:33 000
12:53:34 000
12:53:34 000
12:53:35 000
12:53:36 000
12:53:36 000
12:53:37 000
12:53:38 000
12:53:38 000
12:53:39 000
12:53:39 000
12:53:40 000
12:53:41 000
12:53:41 000
12:53:42 000
12:53:42 000
12:53:43 000
12:53:44 000
12:53:44 000
12:53:45 200
12:53:46 200
12:53:46 200
12:53:47 200
12:53:48 200
12:53:48 200
12:53:49 200
12:53:50 200
```

### After:
```console
[opc@sre-proj1-vnic ~]$ uptime -s
2026-12-19 18:53:28
[opc@sre-proj1-vnic ~]$ systemctl is-active docker
active
[opc@sre-proj1-vnic ~]$ docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
NAMES       IMAGE              STATUS
hello-sre   hello-sre:v1.0.0   Up 39 seconds
[opc@sre-proj1-vnic ~]$ docker inspect -f 'PID={{.State.Pid}} Restarts={{.RestartCount}} Started={{.State.StartedAt}}' hello-sre
PID=4518 Restarts=0 Started=2026-12-19T18:53:44.896661776Z
[opc@sre-proj1-vnic ~]$ sudo firewall-cmd --list-ports
8080/tcp
```
* VM booted at 18:53:28
* Docker is active and started at boot by itself
* Container is back running the same image tag `v1.0.0`
* Restarts are back to 0 since docker resets the count when the daemon itself restarts
* Has a new PID and new started time -> i.e a fresh process.
* Firewalld rules survived the reboot.

### Application logs through the reboot:
```console
[opc@sre-proj1-vnic ~]$ docker logs --since 5m hello-sre | grep -E "signal|starting"
2026-12-19 18:52:58,327 - INFO - Received signal 15, shutting down
2026-12-19 18:53:45,682 - INFO - starting on 0.0.0.0:8080 version=v1.0.0
```

