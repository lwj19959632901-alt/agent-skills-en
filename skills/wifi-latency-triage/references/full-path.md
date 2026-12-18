# Full-Path Diagnosis Module (load on demand)

Load only when the triage gate places the bottleneck on "broadband egress / routing / DNS / proxy". Run all tests strictly sequentially. No parallelism.

## 0. With a TUN-mode VPN, public traffic on the default route is fake

When a tunnel adapter holds the default route, public ping / tracert sent over the default route is **answered locally** by the proxy. The signature is `<1ms`, 1 hop, TTL 64. This is not real path data; do not conclude "public latency is excellent" from it.

Measured (2026-12-19, with a TUN-mode VPN present):

| Command | Result |
|---|---|
| `ping 1.1.1.1` | `<1ms`, TTL 64 (answered by the proxy) |
| `tracert 1.1.1.1` | 1 hop (answered by the proxy) |
| `ping -S <physical NIC IPv4> 1.1.1.1` | 212 ms, TTL 51 (real data) |

Two orders of magnitude apart. With a TUN present, run every public-network test below in the "bind the physical NIC" form.

## 1. Link latency and route hops (30 packets each)

```powershell
ping -n 30 <gateway IP>
ping -n 30 1.1.1.1
tracert -h 5 1.1.1.1
```

**Retest bypassing TUN** (mandatory when a proxy/TUN is detected). First get the physical NIC's IPv4 address and interface index:

```powershell
Get-NetAdapter | Where-Object Status -eq 'Up' | Select-Object ifIndex, Name, InterfaceDescription
Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias <physical NIC name>
```

- **ping with a bound source address** (real data): `ping -n 30 -S <physical NIC IPv4> 1.1.1.1`. Windows `ping -S` works for IPv4 and IPv6 and has been verified to bypass TUN.
- **tracert cannot bind a source address**: `tracert -S` is IPv6-only (see `tracert -?`); IPv4 has no equivalent. Two options:
  - Read-only check of the egress path (sends no real packets): `Test-NetConnection 1.1.1.1 -DiagnoseRouting -ConstrainInterface <physical NIC ifIndex> -ConstrainSourceAddress <physical NIC IPv4>`. By default the output is a property list: check that `OutgoingInterfaceIndex` is the physical NIC's index and that the next hop in `SelectedNetRoute` is the home gateway. Adding `-InformationLevel Detailed` brings in `RouteSelectionEvents`, which marks the TUN default route as `is blocked ... Reason: Interface Constraint`. The parameter is `-DiagnoseRouting`; `Test-NetConnection` has no `-InterfaceAlias` parameter.
  - For real hop counts: add a temporary host route as a bypass. `New-NetRoute -DestinationPrefix 1.1.1.1/32 -InterfaceAlias <physical NIC name> -NextHop <gateway IP> -RouteMetric 1`, which needs administrator rights. This changes the routing table, so get user confirmation first per the core principles; afterwards remove it with `Remove-NetRoute -DestinationPrefix 1.1.1.1/32 -Confirm:$false` and confirm the route is gone.

Compare the two sets: if bypassing TUN is clearly faster → the proxy node is the bottleneck, not the broadband/routing.

**Double/multi-NAT check**: if the first hops of tracert show multiple private subnets (ONT 192.168.1.x → router 192.168.0.x → …), that indicates multi-level NAT; recommend switching the ONT to bridge mode.

## 2. DNS resolution speed comparison (excluding cache)

`Resolve-DnsName` needs `-DnsOnly -QuickTimeout`, and a warm-up before timing. Both pitfalls were measured (2026-12-19, PS 7.6):

- **Module load on the first call**: the first `Resolve-DnsName` call in a session auto-loads the DnsClient module. The same command took anywhere from 600 ms to 1.2 s on its first run and 35–50 ms from the second run on. Without a warm-up, that load time gets booked as "slow DNS".
- **Fallback after a failed lookup**: without `-DnsOnly`, a name that cannot be resolved falls through to LLMNR / NetBIOS. A single-label name (no dots, e.g. `nas`, `router`) takes about 2.7 s without the flags and 66 ms with them; a dotted subdomain (e.g. `rand123.baidu.com`) barely differs (50 ms vs 43 ms).

Compare the router's DNS with public resolvers (for example 223.5.5.5 or 119.29.29.29 in mainland China, 1.1.1.1 or 8.8.8.8 elsewhere). Common domains (warm queries) + random subdomains (cold queries, to exclude cache):
```powershell
# The first line doubles as the warm-up: the first call in a session loads a module and costs extra time
Measure-Command { Resolve-DnsName "www.baidu.com" -Server <DNS> -DnsOnly -QuickTimeout -ErrorAction SilentlyContinue }
Measure-Command { Resolve-DnsName ("rand" + (Get-Random) + ".baidu.com") -Server <DNS> -DnsOnly -QuickTimeout -ErrorAction SilentlyContinue }
# Repeat for each <DNS>
```
On mainland-China links, `1.1.1.1` and `8.8.8.8` may be slow or interfered with; there they serve as controls only, not candidates.

- **With a TUN present, "comparing DNS servers" measures nothing**: the tunnel hijacks all UDP/53, so whichever server you name, it answers. Signature: querying `1.1.1.1` and `8.8.8.8` for the same domain returns the same `198.18.x` address. For a real comparison, test with the TUN off; with it on, you can only assess the cold-query latency of the tunnel's own DNS.
- Check for Fake-IP hijacking of the LAN, manually hardcoded dead DNS servers, and proxy splitting slowing things down.
- A `198.18.x` answer is a fake IP, not poisoning; `face:b00c` / `157.240.x` are. State in the conclusion which DNS server was asked.
- **DNS is not an optimization item**: DNS is compared read-only. With a TUN-mode VPN installed, pointing the physical adapter's DNS at the tunnel gateway is a required part of fake-IP routing; switching to a public DNS makes every domain that goes through the tunnel time out (verified with an A/B/A test). Before changing DNS, confirm there is no such dependency and let the user decide.

## 3. Throughput and bufferbloat detection

Windows has no networkQuality; use the "idle vs loaded" comparison method:
1. Ping the gateway/public network at idle, record avg/max;
2. Saturate the bandwidth (e.g. speedtest or a large file download) while pinging, record avg/max;
3. Latency inflating several-fold under load → bufferbloat (oversized router buffers); enable SQM/QoS on the router.

With a proxy/TUN active, additionally run a direct-connection test on the physical NIC to distinguish a proxy-node bottleneck from a genuine broadband bottleneck. Direct connection: add a temporary /32 route to the speed-test host and pin that IP with curl's `--resolve <domain>:443:<IP>`.

## 4. Module conclusion output

List the real bottlenecks in descending order of impact. **Do not blindly blame Wi-Fi.**
State separately what to change on the PC side and on the router side; when IPv6/static IP is involved, warn in advance about the impact on NAS/media services.
Hand back to the core layer's closing flow; make minimal changes after user confirmation, then retest with the same method.
