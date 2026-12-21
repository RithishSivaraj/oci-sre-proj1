# OCI SRE Project - Scenario 1: Deploy a Containerized Web Service

### Brief Overview:
In this project, I built a minimal Python web service, which sits in a Docker container within an Oracle Linux 9 VM in OCI. 
The service will return a "Hello World" greeting along with a version at / and responds with HTTP 200 ok at /health if the 
process is still responsive. Incoming traffic will pass through two firewall layers, restricted by the OCI security list as 
well the VM's host firewall(firewalld), while the SSH access is limited to my IP. The service recovers on its own from a 
process crash or a VM reboot, without any manual intervention.

### Architecture Diagram:
![Architecture diagram](docs/sreArch.drawio.svg) <br>
solid lines -> app req path <br>
dotted lines -> ssh path

### Prerequisites:
#### Accounts:
1. OCI Account - Used the free trial, with home region set to us-chicago-1
2. GitHub Account - Hosting the project repo to pull from VM

#### Local Tools:
1. SSH Client and Ed25519 SSH key pair (command: `ssh-keygen -t ed25519 -f ~/.ssh/oci_sre`)
2. git - clone and push project repository
3. curl - Testing web service from outside of the VM
4. Python 3.8+ - To run app.py locally prior to the containerization process
5. Coding IDE - I used PyCharm

#### OCI Resources:
1. VCN (Virtual Cloud Network) - My VCN is named sre-proj1-vcn (10.0.0.0/16), created with a VCN Wizard and Internet Connectivity. Has public subnet, internet gateway, route table, and default security list.
2. Compute Instance (VM) - My VM is sre-proj1-vm, running Oracle Linux 9(x86_64). Shape is an Ampere AMD VM.Standard.E5.flex with 1 OCPU and 12GB memory.
3. Networking - A public IPv4 address assigned to the instance.
4. Access - An SSH public key added during instance creation, with an opc login user.

#### VM Tools:
1. Docker CE - from Docker's RHEL repo, enabled at boot.
2. git - Cloning the repo
3. firewalld - Comes pre-installed on Oracle Linux 9
4. sudo access for opc - needed for installing packages and to change the firewall rules.

*Note: Python does not need to be installed onto the VM as it comes included within the docker container image (Dockerfile includes python:3.12-slim)
### Setup and run commands:

#### Connecting to the VM:
```console
ssh -i ~/.ssh/oci_sre opc@<VM_PUBLIC_IP>
```
#### Install Docker and set to start at Boot:
```console
sudo dnf install -y dnf-plugins-core
sudo dnf config-manager --add-repo https://download.docker.com/linux/rhel/docker-ce.repo
sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin --allowerasing
sudo systemctl enable --now docker
sudo usermod -aG docker opc   
```
#### Verify Docker:
```console
docker --version
systemctl is-enabled docker  
docker run hello-world        
```
#### Get the code:
```console
sudo dnf install -y git
git clone https://github.com/RithishSivaraj/oci-sre-proj1.git
cd oci-sre-proj1
```
#### Open the Network:
- Open port 8080 in firwalld on the OCI console security list, and restrict SSH to the IP of your personal device.
#### Build:
```console
docker build --build-arg APP_VERSION=v1.0.0 -t hello-sre:v1.0.0 .
```
#### Run:
```console
docker run -d --name hello-sre --restart unless-stopped -p 8080:8080 hello-sre:v1.0.0
```
* `--restart unless-stopped`: restarts docker after a crash or when rebooting the VM. However, it will not restart if intentionally stopped.
* `-p 8080:8080`: VM port 8080 published to containers port 8080.
#### Verify:
On VM:
```console
docker ps                                  
curl -i localhost:8080/                    
curl -i localhost:8080/health              
docker logs --tail 10 hello-sre            
```

On Local Machine:
```console
curl -i http://<VM_PUBLIC_IP>:8080/
curl -i http://<VM_PUBLIC_IP>:8080/health
```
#### Stop:
```console
docker stop hello-sre      # app logs "Received signal 15" and exits; stays stopped
docker start hello-sre   # start it again (restart policy applies again)
```
### Network Access set up:
Only the app port is open to the public, while SSH is only open to my IP. These rules are enforced in two places.

| Port | Who can connect | OCI security list | Host firewall (firewalld) |
|---|---|---|---|
| 8080 (app) | Anyone | TCP 8080 from `0.0.0.0/0` | `8080/tcp` allowed |
| 22 (SSH) | My IP only | TCP 22 from `<MY_IP>/32` | `ssh` allowed |

#### Cloud Rules - From OCI Security List
- Added the two rules mentioned above to the VCN's default security list
- Ensured to remove the default rule which allows SSH to access from anywhere - 0.0.0.0/0.
- Kept all the default ICMP rules and default "allow" all rule in order to allow downloading packages and images.

#### Host firewall (firewalld):
```bash
sudo firewall-cmd --permanent --add-port=8080/tcp   # ensures a reboot survival
sudo firewall-cmd --reload
sudo firewall-cmd --list-all      # 8080/tcp ports shown.
```
#### Verifying the Network Access works:
- Curling `curl http://<VM_PUBLIC_IP:8080/health` from my laptop returns the 200 status code.
- Interesting point: I established these rules and set up the SSH rule on a different network. When I came back home, I forgot that my IP had changed, and was unable to SSH, but the app was still reachable, which allowed me to see that ssh restriction worked.
- Evidence in logs in EVIDENCE.md

### Docker Recovery:
There are two settings I set up during downloading Docker to the VM, which allow the service to recover on its own:
1. `sudo systemctl enable --now docker` - This ensures that Docker will start up during the VM boot up.
2. `docker run --restart unless-stopped ...` - This command ensures that the container always restarts automatically, unless it is intentionally stopped.

#### Observations:
| Failure | What happens | Measured recovery |
|---|---|---|
| App process crashes (`kill -9`) | Docker sees the container exit (code 137) and restarts it | Container restarted in 0.34 s; app serving again in ~0.55 s |
| VM reboots (`sudo reboot`) | App shuts down cleanly on SIGTERM; after boot, Docker starts and restarts the container | ~48 s total; app back ~18 s after the OS finished booting |
| Intentional stop (`docker stop`) | Container stays stopped, by design | n/a |

### Logs:
The app writes timestamped logs into stdout. Docker then captures these logs. All the timestamps are in UTC. <br>
See EVIDENCE.md for detailed logs.

### Cleanup:
I learned that it was always important to follow a well-defined clean-up process to ensure that costs are being reserved and not wasted on an unused service. Follow these commands to start the clean-up process:

```bash
docker rm -f hello-sre    # stops and removes the container
docker rmi hello-sre:v1.0.0     # removes the image
```

Then on the OCI console:
1. Terminate the sre-proj1-vm instance and choose to delete the boot volume.
2. Delete the sre-proj1-vcn. This will also delete the subnets, route tables, gateways and security lists.
3. I did set a budget just to monitor money usage. I set a budget of $5.00 and set a 20% threshold for alerts. The app is currently running on a free tier, so this is not actually charged. Delete the sre-proj1-budget as well.

### Key Decisions
- **Region:** `us-chicago-1`. I chose this as it is closest to my region. Also less demand than the larger US East Region.
- **Shape:** `VM.Standard.E5.flex` on trial credits. I initially tried using the always free option, VM.Standard.A1.flex, but I kept running into "out of capacity" errors on all Availability Domains. I was recommended by the console to use VM.Standard.E2.1.Micro, but I could not find it as a shape on my account. Went ahead with my shape option to continue the project, since it was still free.
- **OS:** `Oracle Linux 9`. I started with Ubuntu, as I was more familiar. But while working through the capacity error, I wanted to use Oracle Linux 9 to get a better feel for Oracle's own distro, since I'd never used it before. I learned about its tooling (dnf, firewalld, etc)
- **No external Python packages:** The app only uses the Python standard lib. Image has noting extra to install, update or patch.
- **Image built on VM:** Building there, I guaranteed that the image matched the VM's CPU architecture of x86_64.
- **Restart policy `unless-stopped` and not `always`:** As mentioned by the project brief, the container only recovered from a simulated crash or a reboot, and would stay stopped should the docker container be intentionally stopped.
- **Running App as a non-root user (appuser):** Running as root user, would mean an app compromiser would have more privileges, which is risky. This limits their abilities.

### Known Limitation
In this project, a process restart occurs, along with a partial health check. However, there are some limitations when it comes to VM failure, or a hung process:

- **Process Restart:** The Docker process restarts after a crash (simulated) or a VM reboot. Established by the restart unless stopped rule.
- **Health Check:** A check for whether or not an app is responding. The app does it partially through `/health` but no actions are taken beyond the response.
- **High Availability:** This is when a service is kept up through running on a different VM when one VM fails. However, in this project, there is only one VM, so there is no High Availability.

#### For a Hung Process:
The app will freeze, but doesn't exit or shutdown. However, `/health` will stop responding. <br>
**Potential Fix:** Check `/health` on a schedule and restart app during a failure.

#### For lack of High Availability:
Since this project only uses one VM on one AD, a failure means a total failure until rebooted.
**Potential Fix:** Add a few more instances in different ADs and make use of a load balancer.

#### Other Limitation:
- **SSH only allowed form my single Home IP:** During the build, I noticed that I couldn't SSH when my network connection changed. In production, I would use a VPN, or perhaps another tool?
- **No extra protection on public ports:** I noticed that internet scanners probed port 8080 within just a few hours of deployment, may need to add better security features.

### AI-Assistance Disclosure
AI tools were utilized for project planning, clarification on OCI concepts and tool usage, documentation organization, and as a research tool.