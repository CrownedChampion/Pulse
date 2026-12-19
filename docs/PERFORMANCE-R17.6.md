# Measure startup and energy on Pulse R17.6

Use the same physical machine and base VeloraOS userspace for the Linux comparison. Change the kernel, platform package, and tuning settings according to the condition below. Record the exact image, kernel release, package version, active boot entry, firmware, drivers, CPU microcode, and filesystem for each run.

| Condition | What it measures |
|---|---|
| Previous Pulse R17.5 kernel and platform package | Previous-release behavior |
| Pulse R17.6 with default settings | Change from the previous release |
| Pulse R17.6 with the opt-in tuning enabled | Effect of the tuning on the same release |
| Stock signed Debian fallback on the matching 6.12 source base | Kernel comparison under the same VeloraOS userspace |

If a test changes several packages or settings at once, describe the result as a comparison of the complete configurations. Test the opt-in mode independently before attributing a result to it. Capture AC and battery as separate conditions.

## Enable the tuning

Install the new `pulse-platform` package on a working R17.5 deployment. Run the selected game or application through Pulse Terminal:

    profile --performance gaming /path/to/game

From a regular shell use `pulsectl run --performance gaming -- /path/to/game`. Performance mode adds 30 to the profile's CPU weight and 15 to its I/O weight. Gaming goes from 150 to 180 CPU weight and 110 to 125 I/O weight. These are relative shares for the workload during contention. I/O weights depend on active controller and device support. On known AC power the launcher uses a temporary performance hold when power-profiles-daemon offers it. On battery or without the service, the workload uses the adjusted weights alone.

The optional boot helper creates a separately named initramfs for a one-shot test. On an ext4 root, use the following only after confirming that Btrfs is unnecessary before switch-root. Reverse the filesystem choice on a Btrfs root after checking early ext4 mounts. A bare force-load entry for the other filesystem is deferred while its driver stays available in the image.

```bash
release=6.12.118-pulse-v1-amd64
sudo ./scripts/build-fast-initramfs --kernel "$release" --root-fstype ext4 \
  --output "/boot/initrd.img-$release-fast" --defer-other-filesystem
```

Point a new one-shot boot entry at that image and keep the regular entry selectable. Verify the root controller, filesystem and encryption dependencies on the target. Rebuild and sign the UKI through Velora's normal release pipeline if it uses UKIs. The guide `VELORA-R17.5.md` covers signing and rollback.

For an independent LZ4 trial, install Debian's `lz4` package, add
`--compression lz4`, and choose a different candidate filename. Check image
size and repeat the cold boots on the target device. Disk read time and
decompression time can lead to different results on different laptops.

## Startup and device readiness

1. Use a complete shutdown between cold-boot trials. Keep firmware settings, storage, encryption, peripherals, display, and network conditions fixed. Report first boot after installation separately from recurring boots.
2. Use an external timer or synchronized video from power-on. Record time to login, time to a desktop that responds to a predetermined input, and time until the test workload becomes usable. Mark required storage and network readiness separately. Use OS timestamps for phase diagnosis and record the event each one represents.
3. For cold application starts, use the same app version, input data, and readiness event. Run warm launches in a separate set. Include a responsiveness trial under a repeatable background load.
4. Run at least 20 cold boots per condition. Alternate or randomize the order within matched blocks. Give hardware time to return to the same temperature range and record throttling, timeouts, and failed boots.

The QEMU smoke harness records synthetic userspace and virtual storage checkpoints. Report those as VM regression results. Keep physical power-on, device readiness, and desktop timings in their own test series.

## Energy and sustained performance

Use a calibrated external power meter or data logger with enough resolution to capture the workload. For AC measurements, keep the adapter, charge state, and display brightness consistent. Prevent battery charging during AC runs where the laptop supports it. For battery comparisons, use the same pack and a narrow charge and temperature range. Record which component or supply the instrument measures.

Measure joules over the documented start and finish events. If the meter reports watt-hours, multiply by 3,600. For sampled power, integrate watts over the actual sample intervals. Record the sampling rate and measurement uncertainty. Disclose onboard counter domains, such as CPU package energy, and report those separately from whole-system energy.

- Compare joules to reach the same startup milestone and joules to complete the same fixed workload. Record completion time alongside energy.
- Use a fixed-duration window for idle and suspend tests. Record average watts, elapsed time, and resume success. If the source provides only battery percentage, report the change in percentage points and the observation time.
- Include sustained throughput and a responsiveness workload. For gaming, replay the same scene and graphics settings and record frame times, FPS, temperatures, clocks, and joules. Report any performance loss or heat increase alongside an energy gain.

The included `tests/performance-workload.c` provides a fixed-work CPU
comparison. Build it with the same compiler version and optimization level
where the OS allows. Run it with 100000000 iterations and compare results only
when the checksum matches. It records elapsed time and process CPU time.
Measure energy with a power instrument over the same interval.

## Windows and macOS

Run comparable native workloads on the same supported hardware where possible. Record OS build, driver versions, power plan, encryption, boot mode, display settings, and workload versions for each system. Use comparable cold-shutdown settings, including full shutdown on Windows when measuring cold boots.

When one OS requires different hardware, name both configurations and report the absolute results as system-level observations. Use the shared workload and measurement boundaries for those observations. If a workload, device, or energy boundary has no equivalent, mark that comparison unmeasured. Apply the same rule when only VM data or Linux data is available.

## Publish the evidence

Keep every trial in the raw data. Include configuration, workload, trial number, start and finish events, elapsed seconds, joules and measurement domain, power source, temperature, and pass or failure. Report sample count, median, p95, spread, and failure count. Include per-trial values for small samples and show the boot and energy results together so readers can evaluate the trade-off.

Make release claims about the measured workloads and tested configurations. State any open hardware, OS, energy, or desktop checks explicitly.
