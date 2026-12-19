/* Apply a hint to this one process before replacing it with the requested
 * program. No daemon, root privileges, sysfs writes or persistent profile. */
#define _GNU_SOURCE
#include <errno.h>
#include <linux/sched.h>
#include <linux/sched/types.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int hint(int boost)
{
    struct sched_attr current = { .size = sizeof(current) };
    if (syscall(SYS_sched_getattr, 0, &current, sizeof(current), 0))
        return -1;
    /* Never relax an existing restriction. Leave RT/deadline tasks alone. */
    if (current.sched_policy != SCHED_NORMAL && current.sched_policy != SCHED_BATCH)
        return 0;
    struct sched_attr apply = { .size = sizeof(apply), .sched_flags = SCHED_FLAG_KEEP_ALL };
    if (boost) {
        if (current.sched_util_min >= 128 || current.sched_util_max < 128)
            return 0;
        apply.sched_flags |= SCHED_FLAG_UTIL_CLAMP_MIN;
        apply.sched_util_min = 128;
    } else {
        if (current.sched_util_max <= 768 || current.sched_util_min > 768)
            return 0;
        apply.sched_flags |= SCHED_FLAG_UTIL_CLAMP_MAX;
        apply.sched_util_max = 768;
    }
    return syscall(SYS_sched_setattr, 0, &apply, 0);
}

int main(int argc, char **argv)
{
    if (argc < 4 || (strcmp(argv[1], "boost") && strcmp(argv[1], "efficient")) ||
        strcmp(argv[2], "--") || getuid() != geteuid() || getgid() != getegid() || !geteuid())
        return 2;
    if (hint(!strcmp(argv[1], "boost")) < 0)
        fprintf(stderr, "pulse: running without scheduler hint (%s)\n", strerror(errno));
    execvp(argv[3], argv + 3);
    int err = errno;
    fprintf(stderr, "pulse: cannot start %s (%s)\n", argv[3], strerror(err));
    return err == ENOENT ? 127 : 126;
}
