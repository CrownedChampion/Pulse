// SPDX-License-Identifier: GPL-2.0-only
#include <linux/init.h>
#include <linux/module.h>

static int __init pulse_smoke_init(void)
{
	return 0;
}

static void __exit pulse_smoke_exit(void)
{
}

module_init(pulse_smoke_init);
module_exit(pulse_smoke_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Pulse external module toolchain smoke test");
