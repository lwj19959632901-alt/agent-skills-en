# Full-Path Diagnosis Module (load on demand)

Load only when the triage gate places the bottleneck on "broadband egress / routing / DNS / proxy". Run all tests strictly sequentially. No parallelism.

## 1. Link latency and route hops (30 packets each)

```powershell
ping -n 30 <gateway IP>
ping -n 30 1.1.1.1
tracert -h 5 1.1.1.1
```

**Retest bypassing TUN** (mandatory when a proxy/TUN is detected):
- ping supports binding a source address: `ping -n 30 -S <physical NIC IPv4 address> 1.1.1.1`
- tracert does **not** support binding a source address; instead, temporarily disable the TUN virtual adapter and retest, or use `Test-NetConnection -InterfaceAlias <physical NIC name>` to verify the real egress path.

Compare the two sets: if bypassing TUN is clearly faster → the proxy node is the bottleneck, not the broadband/routing.

**Double/multi-NAT check**: if the first hops of tracert show multiple private subnets (ONT 192.168.1.x → router 192.168.0.x → …), that indicates multi-level NAT; recommend switching the ONT to bridge mode.

## 2. DNS resolution speed comparison (excluding cache)

Compare 1.1.1.1, 8.8.8.8, and the router's built-in DNS:
- Common domains (warm queries) + random subdomains (cold queries, to exclude cache):
```powershell
Measure-Command { Resolve-DnsName "www.baidu.com" -Server 1.1.1.1 }
Measure-Command { Resolve-DnsName ("rand" + (Get-Random) + ".baidu.com") -Server 1.1.1.1 }
# Repeat for 8.8.8.8 and the gateway DNS
```
- Check for Fake-IP hijacking of the LAN, manually hardcoded dead DNS servers, and proxy splitting slowing things down.

## 3. Throughput and bufferbloat detection

Windows has no networkQuality; use the "idle vs loaded" comparison method:
1. Ping the gateway/public network at idle, record avg/max;
2. Saturate the bandwidth (e.g. speedtest or a large file download) while pinging, record avg/max;
3. Latency inflating several-fold under load → bufferbloat (oversized router buffers); enable SQM/QoS on the router.

With a proxy/TUN active, additionally run a direct-connection test on the physical NIC to distinguish a proxy-node bottleneck from a genuine broadband bottleneck.

## 4. Module conclusion output

List the real bottlenecks in descending order of impact. **Do not blindly blame Wi-Fi.**
State separately what to change on the PC side and on the router side; when IPv6/static IP is involved, warn in advance about the impact on NAS/media services.
Hand back to the core layer's closing flow; make minimal changes after user confirmation, then retest with the same method.
