/* Fixed-work CPU timing benchmark for Pulse, Linux, macOS and Windows. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <windows.h>
#else
#include <time.h>
#endif

static int timers(double *wall, double *cpu)
{
#ifdef _WIN32
	LARGE_INTEGER tick, frequency;
	FILETIME created, exited, system, user;

	if (!QueryPerformanceCounter(&tick) || !QueryPerformanceFrequency(&frequency) ||
	    !GetProcessTimes(GetCurrentProcess(), &created, &exited, &system, &user))
		return -1;
	*wall = (double)tick.QuadPart / (double)frequency.QuadPart;
	*cpu = ((double)(((uint64_t)system.dwHighDateTime << 32) | system.dwLowDateTime) +
		(double)(((uint64_t)user.dwHighDateTime << 32) | user.dwLowDateTime)) / 10000000.0;
#else
	struct timespec elapsed, process;

	if (clock_gettime(CLOCK_MONOTONIC, &elapsed) ||
	    clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &process))
		return -1;
	*wall = elapsed.tv_sec + elapsed.tv_nsec / 1000000000.0;
	*cpu = process.tv_sec + process.tv_nsec / 1000000000.0;
#endif
	return 0;
}

int main(int argc, char **argv)
{
	uint64_t state = UINT64_C(0x4f6a17c2b8d5e301);
	uint64_t steps, count;
	double wall_start, cpu_start, wall_end, cpu_end;
	char *end;

	if (argc != 2) {
		fprintf(stderr, "Usage: %s ITERATIONS (1 to 1000000000)\n", argv[0]);
		return 2;
	}
	errno = 0;
	steps = strtoull(argv[1], &end, 10);
	if (errno || end == argv[1] || *end || !steps || steps > 1000000000)
		return 2;
	if (timers(&wall_start, &cpu_start))
		return 1;
	for (count = 0; count < steps; count++) {
		state ^= state >> 12;
		state ^= state << 25;
		state ^= state >> 27;
		state *= UINT64_C(2685821657736338717);
	}
	if (timers(&wall_end, &cpu_end))
		return 1;
	printf("PULSE_WORKLOAD %" PRIu64 " %016" PRIx64 " %.6f %.6f\n",
	       steps, state, wall_end - wall_start, cpu_end - cpu_start);
	return 0;
}
