/* Run only inside the throwaway boot test. */
#define _GNU_SOURCE
#include <linux/sched.h>
#include <linux/sched/types.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc == 2) {
        struct sched_attr got = { .size = sizeof(got) };
        if (getuid() != 1000 || geteuid() != 1000 ||
            syscall(SYS_sched_getattr, 0, &got, sizeof(got), 0))
            return 1;
        printf("PULSE_CLAMP %s %u %u\n", argv[1], got.sched_util_min, got.sched_util_max);
        if (!strcmp(argv[1], "efficient"))
            return !(got.sched_util_max == 768 && got.sched_util_min == 0);
        return !(got.sched_util_max == 1024 && got.sched_util_min == 128);
    }
    const char *modes[] = { "boost", "efficient" };
    for (unsigned int i = 0; i < 2; i++) {
        pid_t child = fork();
        int status;
        if (child < 0)
            return 1;
        if (!child) {
            if (setgid(1000) || setuid(1000))
                _exit(1);
            execl("/bin/pulse-exec", "pulse-exec", modes[i], "--",
                  "/bin/clamp-probe", modes[i], (char *)NULL);
            _exit(1);
        }
        if (waitpid(child, &status, 0) != child || !WIFEXITED(status) || WEXITSTATUS(status))
            return 1;
    }
    puts("PULSE_CLAMP_PASS");
    return 0;
}
