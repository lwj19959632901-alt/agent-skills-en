---
name: wifi-latency-triage
description: Layered diagnosis for slow, jittery, or ping-spiking Windows home networks. Trigger words — laggy network, ping spikes, high latency, slow Wi-Fi, network optimization, bufferbloat, proxy slowdown, slow DNS; 中文触发词：网好卡、跳ping、延迟高、网络优化。Use when the network is connected but laggy, latency is high, speed tests fall short, or a proxy/TUN/DNS/router bottleneck is suspected. Read-only collection and topology first, then the wireless-RF or full-path branch, minimal changes confirmed by the user, same-method retest. Complements outage first aid — use it when you can get online but the experience is poor.
agent_created: true
---

# Wi-Fi Latency Triage (layered diagnosis for slow/jittery Windows networks)

## Overview

Layered diagnosis for Windows home networks that are "online but slow/jittery": the core layer always loads, while the wireless-RF deep dive and full-path modules load on demand to avoid a bloated all-in-one checklist. All commands prioritize read-only collection; any modification requires user confirmation.

## Boundary with outage first aid

- Complete outage / cannot connect / no Internet → use an outage-rescue skill (such as windows-network-rescue).
- Connected but slow, laggy, periodic ping spikes, speed tests falling short → use this skill.

## Core Principles (always active)

1. **Inspect before changing**: during diagnosis, collect read-only data only. Never modify the NIC, MTU, TCP parameters, DNS, proxy, or router configuration without authorization.
2. **Strict sequential execution**: run all latency/throughput tests one at a time. No parallelism, to avoid cross-interference distorting the data.
3. **Isolate the wireless last hop**: separate "device ↔ gateway" wireless quality from "broadband egress / VPN / proxy TUN / DNS". Never substitute public speed tests or public ping for judging wireless quality.
4. **Watch the tail, not the average**: sample at high frequency and short intervals to capture max and stddev. Ignore signal bars and 1-second averages.
5. **Minimal changes**: touch nothing unrelated. If 2.4 GHz carries many IoT devices with no serious problems, do not change its channel.
6. **Same-method retest**: after changes, rerun with the exact same commands and parameters and produce a before/after comparison table.

## Step 0: Collect topology first (mandatory, do not skip)

Confirm with the user or infer from read-only commands:
- How the ONT → router → device chain is connected (wired/wireless, how many router layers);
- Router model, subscribed broadband speed;
- Whether a proxy/TUN is enabled (sing-box/Clash/Surge etc.) or mesh networking tools (Tailscale etc.);
- Whether the ONT is accessible for changes.

If topology is missing, do not assume — ask first, then diagnose.

## Step 1: Minimal common collection (read-only, run sequentially)

```powershell
# Wireless state: band/channel/signal/negotiated rate
netsh wlan show interfaces
# Nearby spectrum: neighbor channels/signal
netsh wlan show networks mode=bssid
# Interface MTU and packet errors
netsh interface ipv4 show subinterfaces
Get-NetAdapterStatistics
# Gateway and routes
ipconfig
route print
# Proxy/TUN detection
netsh winhttp show proxy
Get-NetAdapter   # look for TUN/virtual adapters
# DNS configuration
Get-DnsClientServerAddress
```

High-frequency small-packet stress test: ping the gateway 40 times at ~100 ms intervals, compute avg/max/stddev (full script in `references/wireless-rf.md` Section 2).
Loaded large packets (verify 1500 MTU without fragmentation): `ping -f -l 1472 -n 10 <gateway IP>`

`netsh wlan` does not report channel width. When you need it, check the router admin panel or infer it from the negotiated rate (see `references/wireless-rf.md` Section 1).

A TUN-mode VPN changes what every public-network test means. When `Get-NetAdapter` shows a tunnel adapter that holds the default route, read Section 0 of `references/full-path.md` before running any full-path test.

## Triage gate: locate the bottleneck segment

- Large max/stddev on gateway ping, poor signal/negotiated rate, channel collisions → **wireless segment**, load `references/wireless-rf.md`.
- Clean gateway ping but slow public network / slow DNS / speed tests falling short / suspected proxy → **full path**, load `references/full-path.md`.
- Unsure → first add the gateway-vs-public comparison from the full-path module, then pick a branch.

Load only the module that matches. Do not read both.

## Closing layer (shared, always active)

### Minimal modification
- Explain four things first: what to change / why / which metric it should improve / what stays untouched.
- Distinguish must-change / optional / do-not-touch items (e.g. a stable 2.4 GHz IoT network).
- When logging into the router admin panel or changing local configuration, **get user confirmation before acting**; after changes, wait for reconnection to stabilize.
- **Outage warning**: before changing IPv6/static IP/channel/proxy, warn about a possible brief outage and losing contact with the AI. Provide manual steps precise to menu paths and parameter values, plus a rollback method, so the user can operate offline.
- Before changing IPv6/static IP, warn about the impact on LAN NAS/media services.
- **DNS is not an optimization item**: DNS is compared read-only. With a TUN-mode VPN installed, pointing the physical adapter's DNS at the tunnel gateway is a required part of fake-IP routing; switching to a public DNS makes every domain that goes through the tunnel time out. Before changing DNS, confirm there is no such dependency and let the user decide.

### Same-method retest and comparison report
- Rerun all tests with the exact same commands and parameters as Step 1.
- Output a "before vs after optimization" comparison table: signal/noise floor (SNR), channel width, small-packet avg/max/stddev, large-packet avg/max, packet error delta, DNS response, public latency.
- Recommend another spot check during peak hours for long-run stability.

## Reference modules (load on demand)

- `references/wireless-rf.md`: wireless RF deep dive (0.1 s tail sampling, 160 MHz/DFS, channel matching, NIC power-saving mechanisms).
- `references/full-path.md`: full path (recognizing TUN local answers, route hops/double NAT, binding to the physical NIC to bypass TUN, cold-query DNS, bufferbloat).
