# Pulse R3 build and guest validation

This report covers the amd64 release candidate from Debian Linux 6.12.122-1.
The reference is the Pulse R2 package in the Velora R18 archive.

## Source and packages

* Verified the Debian 13 security signature on the December 17, 2026 snapshot
  and the SHA-256 chain through the Packages and Sources indexes for all six
  pinned build inputs. Verified the six historical recovery source checksums.
* Recreated the configuration from the Debian reference. All 6,697 enabled
  R2 options kept their values. R3 added 18. The R3 image contains all
  4,232 R2 loadable module names and all 191 built-in names.
* The 12 new loadable modules are asus_rog_ryujin, ath10k_sdio, btmtksdio,
  dptf_power, gigabyte_waterforce, lenovo_ec_sensors, lenovo_wmi_camera,
  mt76_sdio, mt7921s, nzxt_kraken2, nzxt_kraken3 and nzxt_smart2.
* Built the kernel, headers and platform package. The headers compiled a
  separate test module with the matching release. The private module key
  was excluded from the packages and repository. Recovery sources are
  provided separately from the kernel build. No new recovery binary is bundled.
* The SHA-256 digest of the unwrapped R3 kernel is
  `80a2fab69af205d28d4205b31b96242f9be53c54180d1c0be372d69669052410`.

## Offline tests

| Test | Result |
| --- | --- |
| R2 and R3 core boots | Both booted in QEMU. The power-efficient workqueue parameter changed from N to Y. R3 also listed TEO. |
| Per-task scheduler hints | The guest verified bounds 128–1024 and 0–768 under a regular user. |
| Power and process policy | Nine tests passed, including AC detection, missing counters and single launch on failure. |
| UEFI Secure Boot | A disposable OVMF guest accepted the test-signed boot image with the ext4 root and VirtIO storage. |
| NVMe | Btrfs root boot passed under emulation. |
| Isolation | Both guests rejected the unsigned module with signature enforcement. Landlock ABI 6 and seccomp allow and deny checks passed. |

## Limits

These tests exercised virtual hardware. They do not establish a frame-rate
or battery improvement, physical device support, suspend stability, or trust
by a retail firmware key. The kernel uses a local build certificate for
its modules. The public OVMF test key was confined to test images. The
Velora beta has separate integration tests for its boot dispatcher, encrypted
setup kit, update catalog and NVIDIA open kernel modules. See the accompanying
Velora release QA report for that scope.
