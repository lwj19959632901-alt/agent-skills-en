# Wireless RF Deep-Dive Module (load on demand)

Load only when the triage gate places the bottleneck on the "device ↔ gateway" wireless segment. All commands are read-only.

## 1. Close read of RF state

Extract from `netsh wlan show interfaces`:
- Band (2.4/5 GHz), channel, signal strength, receive/transmit rate (negotiated rate);
- Radio type (802.11ax/ac/n).

`netsh wlan` does not report channel width (20/40/80/160 MHz): neither `show interfaces` nor `show networks mode=bssid` lists it. When you need the width, check the router admin panel or infer it from the negotiated rate (a 2x2 NIC negotiating 1201 Mbps means 80 MHz).

From `netsh wlan show networks mode=bssid`, extract for every neighbor: channel, signal strength.

## 2. High-frequency tail sampling (catch periodic spikes)

Wireless stutter often shows up as ~0.5 s periodic frequency-hopping/backoff spikes; a 1 s interval average smooths them away.
Ping the gateway 40 times at ~100 ms intervals and compute avg / max / stddev and the number of lost packets:

```powershell
$gw = "<gateway IP>"
$ping = [System.Net.NetworkInformation.Ping]::new()
$rtt = [System.Collections.Generic.List[double]]::new()
$lost = 0
foreach ($i in 1..40) {
  $p = $ping.Send($gw, 1000)
  if ($p.Status -eq [System.Net.NetworkInformation.IPStatus]::Success) { $rtt.Add($p.RoundtripTime) } else { $lost++ }
  Start-Sleep -Milliseconds 100
}
if ($rtt.Count -gt 0) {
  $m = $rtt | Measure-Object -Average -Maximum
  $std = [math]::Sqrt((($rtt | ForEach-Object { ($_-$m.Average)*($_-$m.Average) }) | Measure-Object -Average).Average)
  "sent=40 ok=$($rtt.Count) loss=$lost avg=$([math]::Round($m.Average,2)) max=$($m.Maximum) stddev=$([math]::Round($std,2))"
} else {
  "sent=40 ok=0 loss=$lost (no reply)"
}
```

This uses the .NET `Ping` class instead of `Test-Connection`, because the object `Test-Connection` returns changes with the PowerShell version: 5.1 names the timing property `ResponseTime`, PS7 has no such property and yields null, and under PS7 a timeout comes back as `Latency = 0`. Either case silently skews the statistics (tested on PS 7.6, 2026-12-19).

Interpretation: max far above avg with high stddev → periodic spikes present; proceed to Step 3 to find the mechanism. `loss` non-zero or no replies at all → this is packet loss, not "slowness"; hand over to an outage-rescue skill.

## 3. Spectrum congestion and channel matching

- **Channel collisions**: does the current channel overlap with strong-signal neighbors?
- **The 160 MHz trap**: a neighbor running 160 MHz consumes all channels 36–64 in the lower 5 GHz band; if the local NIC tops out at 80 MHz, enabling 160 MHz yields zero speed gain while raising the noise floor and co-channel interference.
- **DFS radar channels**: DFS channels such as 52–64 force a frequency hop on radar detection, causing spikes.
- **The auto-channel trap**: many routers in "auto mode" pick only 36–64 to accommodate 160 MHz, excluding the clean 149–165 upper band.

## 4. System-level RF/bus mechanisms (Windows)

- **NIC power saving**: Device Manager → NIC → Power Management; "Allow the computer to turn off this device to save power" causes wake-up latency. PCIe ASPM deep sleep behaves the same way.
- **Wi-Fi Direct virtual adapters**: an active Microsoft Wi-Fi Direct Virtual Adapter in `Get-NetAdapter` occupies RF time.
- **Bluetooth coexistence**: 2.4 GHz shares spectrum with Bluetooth and interferes.

## 5. Module conclusion output

List: must-change items (e.g. move to a clean 149–165 channel, disable NIC power saving) / optional items / do-not-touch items (a stable 2.4 GHz IoT network).
Hand back to the core layer's closing flow; make minimal changes after user confirmation.
